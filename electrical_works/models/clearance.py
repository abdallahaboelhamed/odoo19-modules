"""A technician's month on one sheet: tasks, salary, material and tools held.
Every figure is rebuilt from the documents while it is a draft."""
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import day_bounds
from .work_order import OPEN_STATES, STATES


class Clearance(models.Model):
    _name = 'ew.clearance'
    _description = 'Technician Monthly Clearance'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'mail.thread']
    _sequence_code = 'ew.clearance'
    _order = 'from_date desc, id desc'
    _protected_fields = ('state',)

    technician_id = fields.Many2one('hr.employee', string='Technician', required=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    from_date = fields.Date(required=True)
    to_date = fields.Date(required=True)
    state = fields.Selection([('draft', 'Draft'), ('submitted', 'Submitted'), ('cancelled', 'Cancelled')],
                             string='Status', default='draft', copy=False, tracking=True)
    task_ids = fields.One2many('ew.clearance.task', 'clearance_id', string='Tasks', readonly=True)
    tool_ids = fields.One2many('ew.clearance.tool', 'clearance_id', string='Tools', readonly=True)
    total_tasks = fields.Integer(readonly=True, copy=False)
    approved_tasks = fields.Integer(string='Approved', readonly=True, copy=False)
    executed_tasks = fields.Integer(string='Executed - Awaiting Approval', readonly=True, copy=False)
    rejected_tasks = fields.Integer(string='Rejected', readonly=True, copy=False)
    open_tasks = fields.Integer(string='Still Open at Month End', readonly=True, copy=False)
    rework_tasks = fields.Integer(string='Rework', readonly=True, copy=False)
    on_time_tasks = fields.Integer(string='Closed On Time', readonly=True, copy=False)
    on_time_percent = fields.Float(string='On-Time %', readonly=True, copy=False)
    late_hours_total = fields.Float(string='Total Late Hours', readonly=True, copy=False)
    work_value = fields.Monetary(string='Approved Work Value', readonly=True, copy=False)
    fixed_salary = fields.Monetary(readonly=True, copy=False)
    salary_source = fields.Char(readonly=True, copy=False)
    cost_per_task = fields.Monetary(string='Salary per Approved Task', readonly=True, copy=False)
    incentive_amount = fields.Monetary(string='Production Incentive', readonly=True, copy=False)
    material_issued = fields.Monetary(string='Issued', readonly=True, copy=False)
    material_returned = fields.Monetary(string='Returned', readonly=True, copy=False)
    material_on_tasks = fields.Monetary(string='Used on Tasks', readonly=True, copy=False)
    material_with_technician = fields.Monetary(string='Still With the Technician', readonly=True, copy=False)
    tools_value = fields.Monetary(readonly=True, copy=False)
    notes = fields.Text(string='Supervisor Notes')

    @api.constrains('technician_id', 'from_date', 'to_date', 'state')
    def _check_overlap(self):
        for r in self:
            if r.to_date < r.from_date:
                raise ValidationError(_('To Date cannot be before From Date.'))
            if r.state == 'cancelled':
                continue
            clash = self.sudo().search([
                ('id', '!=', r.id), ('technician_id', '=', r.technician_id.id), ('state', '!=', 'cancelled'),
                ('from_date', '<=', r.to_date), ('to_date', '>=', r.from_date)], limit=1)
            if clash:
                raise ValidationError(_('%(name)s already has clearance %(ref)s for this period.',
                                        name=r.technician_id.name, ref=clash.name))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for r in records:
            r._collect()
        return records

    def write(self, vals):
        if not self.env.su and any(r.state != 'draft' for r in self):
            raise UserError(_('Only a draft clearance can be edited.'))
        res = super().write(vals)
        if set(vals) & {'technician_id', 'from_date', 'to_date', 'notes'}:
            for r in self.filtered(lambda r: r.state == 'draft'):
                r._collect()
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_except_submitted(self):
        if any(r.state == 'submitted' for r in self):
            raise UserError(_('Cancel the clearance before deleting it.'))

    def _collect(self):
        self.ensure_one()
        record = self.sudo()
        tech = record.technician_id
        start, end = day_bounds(self.env, self.from_date, self.to_date)
        orders = self.env['ew.work.order'].sudo().search([
            ('company_id', '=', record.company_id.id),
            '|', ('technician_id', '=', tech.id), ('team_member_ids', 'in', tech.ids),
            '|', '&', '&', ('state', 'in', ('executed', 'approved', 'rejected')),
            ('completed_at', '>=', start), ('completed_at', '<=', end),
            '&', ('state', 'in', OPEN_STATES), ('received_date', '<=', end),
        ]).sorted(lambda o: o.completed_at or o.received_date)
        closed = orders.filtered(lambda o: o.state in ('executed', 'approved'))
        approved = orders.filtered(lambda o: o.state == 'approved')
        on_time = closed.filtered('within_sla')

        version = tech.current_version_id
        salary = version.wage if version else 0.0
        issued = returned = on_tasks = with_tech = 0.0
        for line in self.env['ew.material.issue.line'].sudo().search([
                ('issue_id.technician_id', '=', tech.id), ('issue_id.state', '!=', 'cancelled'),
                ('issue_id.issue_date', '>=', self.from_date), ('issue_id.issue_date', '<=', self.to_date),
                ('issue_id.company_id', '=', record.company_id.id)]):
            issued += line.qty * line.rate
            returned += line.returned_qty * line.rate
            if line.work_order_id:
                on_tasks += line.amount
            else:
                with_tech += line.amount
        incentive = sum(self.env['ew.incentive.line'].sudo().search([
            ('employee_id', '=', tech.id), ('incentive_id.state', 'in', ('calculated', 'posted')),
            ('incentive_id.from_date', '<=', self.to_date), ('incentive_id.to_date', '>=', self.from_date),
            ('incentive_id.company_id', '=', record.company_id.id)]).mapped('amount'))
        holdings = self.env['ew.tool.ledger'].sudo()._worker_holdings(tech, upto=self.to_date)

        super(Clearance, record).write({
            'task_ids': [fields.Command.clear()] + [fields.Command.create({
                'work_order_id': o.id, 'received_date': o.received_date, 'completed_at': o.completed_at,
                'task_type_id': o.task_type_id.id, 'district': o.district, 'work_state': o.state,
                'within_sla': o.within_sla, 'late_hours': o.late_hours, 'is_rework': o.is_rework,
                'amount': o.amount}) for o in orders],
            'tool_ids': [fields.Command.clear()] + [fields.Command.create({
                'product_id': h['product'].id, 'qty': h['qty'], 'value': h['value']}) for h in holdings],
            'total_tasks': len(orders), 'approved_tasks': len(approved),
            'executed_tasks': len(orders.filtered(lambda o: o.state == 'executed')),
            'rejected_tasks': len(orders.filtered(lambda o: o.state == 'rejected')),
            'open_tasks': len(orders.filtered(lambda o: o.state in OPEN_STATES)),
            'rework_tasks': len(orders.filtered('is_rework')),
            'on_time_tasks': len(on_time),
            'on_time_percent': round(len(on_time) / len(closed) * 100, 1) if closed else 0.0,
            'late_hours_total': sum(closed.mapped('late_hours')),
            'work_value': sum(approved.mapped('amount')),
            'fixed_salary': salary,
            'salary_source': _('Employee contract wage'),
            'cost_per_task': salary / len(approved) if approved else 0.0,
            'incentive_amount': incentive,
            'material_issued': issued, 'material_returned': returned,
            'material_on_tasks': on_tasks, 'material_with_technician': with_tech,
            'tools_value': sum(h['value'] for h in holdings),
        })

    def action_reload(self):
        self.check_access('write')
        for r in self.filtered(lambda r: r.state == 'draft'):
            r._collect()

    def action_submit(self):
        self.check_access('write')
        for r in self:
            if r.state != 'draft':
                raise UserError(_('Only a draft clearance can be submitted.'))
            r._collect()
            r.sudo().write({'state': 'submitted'})

    def action_cancel(self):
        self.check_access('write')
        self.sudo().write({'state': 'cancelled'})

    def action_draft(self):
        self.check_access('write')
        if any(r.state != 'cancelled' for r in self):
            raise UserError(_('Only a cancelled document can be reset.'))
        self.sudo().write({'state': 'draft'})
        for r in self:
            r._collect()

    @api.model
    def _technicians_for_period(self, start_date, end_date, company):
        """Everyone who worked a task in the period, or was on an account in it."""
        start, end = day_bounds(self.env, start_date, end_date)
        orders = self.env['ew.work.order'].sudo().search([
            ('company_id', '=', company.id),
            '|', '&', ('completed_at', '>=', start), ('completed_at', '<=', end),
            '&', ('state', 'in', OPEN_STATES), ('received_date', '<=', end)])
        assignments = self.env['ew.account.assignment'].sudo().search([
            ('from_date', '<=', end_date), '|', ('to_date', '=', False), ('to_date', '>=', start_date),
            ('company_id', 'in', [False, company.id])])
        return orders.technician_id | orders.team_member_ids | assignments.employee_id


class ClearanceTask(models.Model):
    _name = 'ew.clearance.task'
    _description = 'Clearance Task'

    clearance_id = fields.Many2one('ew.clearance', required=True, ondelete='cascade', index=True)
    currency_id = fields.Many2one(related='clearance_id.currency_id')
    work_order_id = fields.Many2one('ew.work.order', string='Work Order')
    received_date = fields.Datetime(string='Received')
    completed_at = fields.Datetime(string='Completed')
    task_type_id = fields.Many2one('ew.task.type', string='Task Type')
    district = fields.Char()
    work_state = fields.Selection(STATES, string='Status')
    within_sla = fields.Boolean(string='On Time')
    late_hours = fields.Float(string='Late (Hours)')
    is_rework = fields.Boolean(string='Rework')
    amount = fields.Monetary()


class ClearanceTool(models.Model):
    _name = 'ew.clearance.tool'
    _description = 'Clearance Tool'

    clearance_id = fields.Many2one('ew.clearance', required=True, ondelete='cascade', index=True)
    currency_id = fields.Many2one(related='clearance_id.currency_id')
    product_id = fields.Many2one('product.product', string='Tool')
    qty = fields.Float(string='Qty')
    value = fields.Monetary()


class ClearanceBatchWizard(models.TransientModel):
    _name = 'ew.clearance.batch.wizard'
    _inherit = ['ew.employee.link.mixin']
    _description = 'Create Monthly Clearances'
    _employee_m2m = ('technician_ids',)

    month = fields.Date(string='Month', required=True,
                        default=lambda s: fields.Date.context_today(s).replace(day=1))
    technician_ids = fields.Many2many('hr.employee', string='Technicians',
                                      help='Leave empty for everyone who worked in the month.')

    def action_create(self):
        """Draft a clearance for each technician of the month who has none yet."""
        Clearance = self.env['ew.clearance']
        Clearance.check_access('create')
        start = self.month.replace(day=1)
        end = start + relativedelta(months=1, days=-1)
        company = self.env.company
        technicians = self.technician_ids or Clearance._technicians_for_period(start, end, company)
        created = Clearance
        for tech in technicians:
            if Clearance.search_count([('technician_id', '=', tech.id), ('state', '!=', 'cancelled'),
                                       ('from_date', '<=', end), ('to_date', '>=', start)]):
                continue
            created |= Clearance.create({'technician_id': tech.id, 'from_date': start, 'to_date': end,
                                         'company_id': company.id})
        if not created:
            raise UserError(_('Every technician of this month already has a clearance, or nobody worked in it.'))
        return {'type': 'ir.actions.act_window', 'name': _('Monthly Clearances'), 'res_model': 'ew.clearance',
                'view_mode': 'list,form', 'domain': [('id', 'in', created.ids)]}
