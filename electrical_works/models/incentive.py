"""Pay technicians for work the client actually accepted."""
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import day_bounds


class Incentive(models.Model):
    _name = 'ew.incentive'
    _description = 'Production Incentive'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'mail.thread']
    _sequence_code = 'ew.incentive'
    _order = 'from_date desc, id desc'
    _protected_fields = ('state',)

    from_date = fields.Date(required=True)
    to_date = fields.Date(required=True)
    payroll_date = fields.Date(required=True, default=fields.Date.context_today)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    contract_id = fields.Many2one('ew.contract', string='Contract')
    per_task_rate = fields.Monetary(string='Rate per Approved Task', required=True)
    min_tasks = fields.Integer(string='Minimum Tasks to Qualify')
    on_time_only = fields.Boolean(string='Count Only Tasks Closed Within SLA', default=True)
    state = fields.Selection([('draft', 'Draft'), ('calculated', 'Calculated'), ('posted', 'Posted'),
                              ('cancelled', 'Cancelled')], string='Status', default='draft', copy=False,
                             tracking=True)
    line_ids = fields.One2many('ew.incentive.line', 'incentive_id', string='Technicians')
    total_tasks = fields.Integer(compute='_compute_totals', store=True)
    total_incentive = fields.Monetary(compute='_compute_totals', store=True)

    @api.depends('line_ids.task_count', 'line_ids.amount')
    def _compute_totals(self):
        for r in self:
            r.total_tasks = sum(r.line_ids.mapped('task_count'))
            r.total_incentive = sum(r.line_ids.mapped('amount'))

    @api.constrains('from_date', 'to_date')
    def _check_dates(self):
        for r in self:
            if r.to_date < r.from_date:
                raise ValidationError(_('To Date cannot be before From Date.'))

    def write(self, vals):
        if not self.env.su and any(r.state == 'posted' for r in self):
            raise UserError(_('This incentive is posted and can no longer be changed.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_posted(self):
        if any(r.state == 'posted' for r in self):
            raise UserError(_('This incentive is posted and can no longer be changed.'))

    def action_calculate(self):
        self.check_access('write')
        for r in self:
            if r.state == 'posted':
                raise UserError(_('This incentive has already been posted to payroll.'))
            start, end = day_bounds(self.env, r.from_date, r.to_date)
            domain = [('state', '=', 'approved'), ('completed_at', '>=', start), ('completed_at', '<=', end),
                      ('company_id', '=', r.company_id.id)]
            if r.contract_id:
                domain.append(('contract_id', '=', r.contract_id.id))
            if r.on_time_only:
                domain.append(('within_sla', '=', True))
            tally = {}
            for order in self.env['ew.work.order'].sudo().search(domain):
                if order.technician_id:
                    row = tally.setdefault(order.technician_id.id, [0, 0.0])
                    row[0] += 1
                    row[1] += order.amount
            r.line_ids.unlink()
            self.env['ew.incentive.line'].create([{
                'incentive_id': r.id, 'employee_id': employee, 'task_count': count, 'revenue': revenue,
                'amount': count * r.per_task_rate if count >= r.min_tasks else 0.0,
            } for employee, (count, revenue) in sorted(tally.items(), key=lambda kv: -kv[1][0])])
            r.sudo().write({'state': 'calculated'})

    def action_post(self):
        """Community edition has no payroll: posting locks the figures handed to payroll."""
        self.check_access('write')
        for r in self:
            if r.state != 'calculated' or not r.line_ids:
                raise UserError(_('Calculate the incentive first.'))
            r.sudo().write({'state': 'posted'})

    def action_cancel(self):
        self.check_access('write')
        self.sudo().write({'state': 'cancelled'})

    def action_draft(self):
        self.check_access('write')
        if any(r.state != 'cancelled' for r in self):
            raise UserError(_('Only a cancelled document can be reset.'))
        self.sudo().write({'state': 'draft'})


class IncentiveLine(models.Model):
    _name = 'ew.incentive.line'
    _description = 'Production Incentive Line'

    incentive_id = fields.Many2one('ew.incentive', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='incentive_id.company_id', store=True)
    currency_id = fields.Many2one(related='incentive_id.currency_id')
    employee_id = fields.Many2one('hr.employee', string='Technician', required=True)
    task_count = fields.Integer(string='Approved Tasks', readonly=True)
    revenue = fields.Monetary(string='Work Value', readonly=True)
    amount = fields.Monetary(string='Incentive Amount')

    def _check_open(self):
        if not self.env.su and any(l.incentive_id.state == 'posted' for l in self):
            raise UserError(_('This incentive is posted and can no longer be changed.'))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._check_open()
        return lines

    def write(self, vals):
        self._check_open()
        return super().write(vals)

    def unlink(self):
        self._check_open()
        return super().unlink()
