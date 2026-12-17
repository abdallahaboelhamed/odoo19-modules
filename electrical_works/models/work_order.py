from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import local_date

SOURCES = [('platform', 'Platform'), ('excel', 'Excel')]
PRIORITIES = [('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High'), ('CRITICAL', 'Critical')]
STATES = [('new', 'New'), ('assigned', 'Assigned'), ('in_progress', 'In Progress'), ('executed', 'Executed'),
          ('approved', 'Approved'), ('rejected', 'Rejected'), ('cancelled', 'Cancelled')]
OPEN_STATES = ('new', 'assigned', 'in_progress')
CLOSED_STATES = ('executed', 'approved', 'rejected', 'cancelled')
FAULTS = [('lamp', 'Lamp'), ('luminaire', 'Luminaire'), ('driver', 'Driver'), ('cable', 'Cable'),
          ('breaker', 'Breaker'), ('panel', 'Distribution Panel'), ('damage', 'Physical Damage'),
          ('theft', 'Theft'), ('other', 'Other')]
PHOTO_FIELDS = ('before_photo', 'before_photo_2', 'before_photo_3',
                'after_photo', 'after_photo_2', 'after_photo_3')


class PhotoMixin(models.AbstractModel):
    _name = 'ew.photo.mixin'
    _description = 'Before and after photos'

    before_photo = fields.Image(string='Before Photo 1', max_width=1920, max_height=1920, copy=False)
    before_photo_2 = fields.Image(string='Before Photo 2', max_width=1920, max_height=1920, copy=False)
    before_photo_3 = fields.Image(string='Before Photo 3', max_width=1920, max_height=1920, copy=False)
    after_photo = fields.Image(string='After Photo 1', max_width=1920, max_height=1920, copy=False)
    after_photo_2 = fields.Image(string='After Photo 2', max_width=1920, max_height=1920, copy=False)
    after_photo_3 = fields.Image(string='After Photo 3', max_width=1920, max_height=1920, copy=False)


class WorkOrder(models.Model):
    _name = 'ew.work.order'
    _description = 'Work Order'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'ew.photo.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'ew.work.order'
    _order = 'received_date desc, id desc'
    _rec_names_search = ['name', 'platform_task_no']
    _protected_fields = ('rate', 'amount', 'rate_source', 'statement_id', 'reversed_statement_id',
                         'due_date', 'within_sla', 'late_hours', 'labour_cost', 'material_cost',
                         'hired_cost', 'total_cost', 'margin')

    platform_task_no = fields.Char(string='Platform Task No', copy=False, index=True, tracking=True)
    source = fields.Selection(SOURCES, default='platform')
    task_type_id = fields.Many2one('ew.task.type', string='Task Type', required=True, tracking=True)
    contract_id = fields.Many2one('ew.contract', string='Contract', tracking=True)
    platform_account_id = fields.Many2one('ew.platform.account', string='Platform Account')
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    region_id = fields.Many2one('ew.region', string='Region')
    city_id = fields.Many2one('ew.city', string='City')
    district = fields.Char()
    street = fields.Char()
    latitude = fields.Char()
    longitude = fields.Char()
    station = fields.Char()
    feeder_id = fields.Many2one('ew.feeder', string='Feeder / Line', index=True)
    work_category = fields.Char(string='Category')
    main_classification = fields.Char()
    priority = fields.Selection(PRIORITIES)
    model_number = fields.Char()
    pole_number = fields.Char()
    isolation_point = fields.Char()
    fault_type = fields.Selection(FAULTS)
    description = fields.Text()
    notice_no = fields.Char()
    materials = fields.Text()

    team_id = fields.Many2one('ew.team', string='Team', tracking=True)
    team_member_ids = fields.Many2many('hr.employee', 'ew_work_order_member_rel', string='Team Members',
                                       readonly=True, copy=False)
    technician_id = fields.Many2one('hr.employee', string='Technician', tracking=True, index=True)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle')
    assigned_date = fields.Date()
    received_date = fields.Datetime(required=True, default=fields.Datetime.now)
    started_at = fields.Datetime(copy=False)
    completed_at = fields.Datetime(copy=False)
    due_date = fields.Datetime(readonly=True, copy=False)
    within_sla = fields.Boolean(string='Within SLA', readonly=True, copy=False)
    late_hours = fields.Float(string='Late by (Hours)', readonly=True, copy=False)
    location_photo = fields.Image(max_width=1920, max_height=1920, copy=False)

    state = fields.Selection(STATES, string='Status', default='new', tracking=True, copy=False, index=True)
    rejection_reason = fields.Text(copy=False)
    original_work_order_id = fields.Many2one('ew.work.order', string='Rework Of', copy=False)
    is_rework = fields.Boolean(compute='_compute_is_rework', store=True)

    qty = fields.Float(string='Quantity', default=1.0)
    rate = fields.Monetary(readonly=True, copy=False)
    amount = fields.Monetary(readonly=True, copy=False)
    rate_source = fields.Char(readonly=True, copy=False)

    material_line_ids = fields.One2many('ew.material.issue.line', 'work_order_id', string='Material Lines')
    hire_line_ids = fields.One2many('ew.hire.day.sheet.task', 'work_order_id', string='Hire Lines')
    labour_cost = fields.Monetary(string='Own Labour Cost', compute='_compute_costs', store=True, compute_sudo=True)
    material_cost = fields.Monetary(compute='_compute_costs', store=True, compute_sudo=True)
    hired_cost = fields.Monetary(string='Hired Labour / Equipment', compute='_compute_costs', store=True,
                                 compute_sudo=True)
    total_cost = fields.Monetary(compute='_compute_costs', store=True, compute_sudo=True)
    margin = fields.Monetary(compute='_compute_costs', store=True, compute_sudo=True)

    statement_id = fields.Many2one('ew.statement', string='Work Statement', readonly=True, copy=False, index=True)
    reversed_statement_id = fields.Many2one('ew.statement', string='Reversed In Statement', readonly=True, copy=False)

    _task_no_uniq = models.Constraint('unique(platform_task_no)', 'A work order for this task number already exists.')

    @api.depends('original_work_order_id')
    def _compute_is_rework(self):
        for r in self:
            r.is_rework = bool(r.original_work_order_id)

    @api.depends('started_at', 'completed_at', 'amount',
                 'material_line_ids.amount', 'material_line_ids.issue_id.state',
                 'hire_line_ids.allocated_amount', 'hire_line_ids.sheet_id.state')
    def _compute_costs(self):
        settings = self.env['ew.settings']._get()
        for r in self:
            labour = 0.0
            if r.started_at and r.completed_at:
                labour = max(0.0, (r.completed_at - r.started_at).total_seconds() / 3600.0) * settings.labour_hour_rate
            r.labour_cost = labour
            r.material_cost = sum(r.material_line_ids.filtered(
                lambda l: l.issue_id.state != 'cancelled').mapped('amount'))
            # a disputed or cancelled sheet has settled nothing yet
            r.hired_cost = sum(r.hire_line_ids.filtered(
                lambda l: l.sheet_id.state in ('draft', 'pending', 'approved')).mapped('allocated_amount'))
            r.total_cost = r.labour_cost + r.material_cost + r.hired_cost + settings.overhead_per_task
            r.margin = r.amount - r.total_cost

    @api.onchange('team_id', 'assigned_date')
    def _onchange_team(self):
        if self.team_id:
            self.technician_id = self.team_id.leader_id
            self.vehicle_id = self.vehicle_id or self.team_id.vehicle_id

    @api.onchange('city_id')
    def _onchange_city(self):
        if self.city_id:
            self.region_id = self.city_id.region_id

    @api.onchange('region_id')
    def _onchange_region(self):
        if self.city_id and self.city_id.region_id != self.region_id:
            self.city_id = False

    # ------------------------------------------------------------ rules
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'platform_task_no' in vals:
                vals['platform_task_no'] = (vals['platform_task_no'] or '').strip() or False
        records = super().create(vals_list)
        for record in records:
            record._apply_rules(team_changed=False)
        return records

    def write(self, vals):
        if 'platform_task_no' in vals:
            vals = dict(vals, platform_task_no=(vals['platform_task_no'] or '').strip() or False)
        previous_team = {r.id: r.team_id for r in self}
        res = super().write(vals)
        # stamping a statement on a task is bookkeeping: it must not re-price it
        if set(vals) - {'statement_id', 'reversed_statement_id'}:
            for record in self:
                record._apply_rules(team_changed=previous_team[record.id] != record.team_id)
        return res

    def _system_write(self, vals):
        """Write values derived by the rules themselves (no re-entry, no guard)."""
        changed = {}
        for key, value in vals.items():
            current = self[key]
            current = current.id if isinstance(current, models.BaseModel) else current
            if current != value:
                changed[key] = value
        if changed:
            super(WorkOrder, self.sudo()).write(changed)

    def _apply_rules(self, team_changed):
        self.ensure_one()
        settings = self.env['ew.settings']._get()
        vals = {}
        contract = (self.contract_id or self.platform_account_id.contract_id or settings.default_contract_id).sudo()
        if not self.contract_id and contract:
            vals['contract_id'] = contract.id
            vals['company_id'] = contract.company_id.id
        self._system_write(vals)
        vals = {}

        if self.city_id:
            if not self.region_id:
                vals['region_id'] = self.city_id.region_id.id
            elif self.city_id.region_id != self.region_id:
                raise ValidationError(_('City %(city)s is in region %(region)s, not %(other)s.',
                                        city=self.city_id.name, region=self.city_id.region_id.name,
                                        other=self.region_id.name))

        received = local_date(self.env, self.received_date)
        # the platform sends work to an account: who held it on that day answers for it
        if not (self.technician_id or self.team_id) and self.platform_account_id and settings.auto_assign_technician:
            assignment = self.env['ew.account.assignment'].sudo().search([
                ('account_id', '=', self.platform_account_id.id), ('from_date', '<=', received),
                '|', ('to_date', '=', False), ('to_date', '>=', received)], order='from_date desc', limit=1)
            if assignment.team_id:
                vals['team_id'] = assignment.team_id.id
                team_changed = True
            elif assignment:
                vals['technician_id'] = assignment.employee_id.id
        self._system_write(vals)
        vals = {}

        # the member list is frozen on the task once it is closed
        if not self.team_id:
            if self.team_member_ids:
                super(WorkOrder, self.sudo()).write({'team_member_ids': [fields.Command.clear()]})
        else:
            team = self.team_id.sudo()
            if team_changed or not self.technician_id:
                vals['technician_id'] = team.leader_id.id
            if team_changed or (not self.team_member_ids and self.state not in CLOSED_STATES):
                members = team._members_on(self.assigned_date)
                super(WorkOrder, self.sudo()).write({'team_member_ids': [fields.Command.set(members.ids)]})

        # price: the client's acceptance (or a statement already issued) fixes it
        row = contract._rate_row(self.task_type_id, received)
        if (self.state == 'approved' or self.sudo().statement_id) and self.rate:
            vals['amount'] = self.currency_id.round(self.qty * self.rate)
        else:
            if row:
                rate = row.rate
                source = _('Contract %(contract)s, rate valid from %(date)s', contract=contract.name, date=row.valid_from)
            elif self.task_type_id.default_rate:
                rate, source = self.task_type_id.default_rate, _('Task type default rate (no contract rate found)')
            else:
                rate, source = 0.0, _('No rate found')
            vals.update(rate=rate, rate_source=source, amount=self.currency_id.round(self.qty * rate))

        hours = row.sla_hours or self.task_type_id.standard_duration_hours
        due = self.received_date + timedelta(hours=hours) if hours else self.due_date
        vals['due_date'] = due

        completed = self.completed_at
        if self.state in ('executed', 'approved') and not completed:
            completed = vals['completed_at'] = fields.Datetime.now()
        if completed and due:
            late = (completed - due).total_seconds() / 3600.0
            vals.update(within_sla=late <= 0, late_hours=round(max(0.0, late), 2))
        else:
            vals.update(within_sla=False, late_hours=0.0)
        self._system_write(vals)

        if self.state == 'rejected' and not (self.rejection_reason or '').strip():
            raise ValidationError(_('A rejected task needs a rejection reason.'))
        if self.sudo().reversed_statement_id and self.state != 'rejected':
            raise ValidationError(_(
                'This task was billed and then taken back in %s. Raise the corrected work as a rework task '
                'instead of re-opening it.', self.sudo().reversed_statement_id.name))
        if (self.state in ('executed', 'approved') and not self.env.context.get('ew_from_import')
                and settings.block_close_without_evidence and not self.after_photo):
            raise ValidationError(_("An 'after' photo is required before closing this task."))
        if self.state in ('assigned', 'in_progress') and not (self.technician_id or self.team_id):
            raise ValidationError(_('Assign a technician or a team before moving the task forward.'))

        account = self.platform_account_id.sudo()
        if account and (not account.last_task_date or account.last_task_date < received):
            account.last_task_date = received

    # ------------------------------------------------------------ actions
    def _move(self, allowed, vals):
        for r in self:
            if r.state not in allowed:
                raise UserError(_('%s: this action is not possible in the current status.', r.name))
        self.write(vals)

    def action_assign(self):
        self._move(('new',), {'state': 'assigned'})

    def action_start(self):
        for r in self:
            r._move(('new', 'assigned'), {'state': 'in_progress', 'started_at': r.started_at or fields.Datetime.now()})

    def action_execute(self):
        self._move(OPEN_STATES, {'state': 'executed'})

    def action_approve(self):
        self._move(('executed',), {'state': 'approved'})

    def action_cancel(self):
        self._move(OPEN_STATES + ('executed',), {'state': 'cancelled'})

    def action_reset(self):
        self._move(('cancelled', 'rejected'), {'state': 'new', 'completed_at': False, 'rejection_reason': False})

    def action_reject_wizard(self):
        return {'type': 'ir.actions.act_window', 'name': _('Reject'), 'res_model': 'ew.reason.wizard',
                'view_mode': 'form', 'target': 'new',
                'context': {'default_res_model': self._name, 'default_res_ids': str(self.ids)}}

    def _reject(self, reason):
        self._move(('executed', 'approved'), {'state': 'rejected', 'rejection_reason': reason})

    def action_rework(self):
        self.ensure_one()
        if self.state != 'rejected':
            raise UserError(_('Only a rejected task can be raised again as rework.'))
        new = self.copy({
            'original_work_order_id': self.id, 'received_date': fields.Datetime.now(),
            'platform_task_no': False, 'state': 'new'})
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': new.id, 'view_mode': 'form'}


class ReasonWizard(models.TransientModel):
    _name = 'ew.reason.wizard'
    _description = 'Rejection Reason'

    res_model = fields.Selection([('ew.work.order', 'Work Order'), ('ew.hire.request', 'Hire Request')], required=True)
    res_ids = fields.Char(required=True)
    reason = fields.Text(string='Rejection Reason', required=True)

    def action_confirm(self):
        ids = [int(i) for i in self.res_ids.strip('[] ').split(',') if i.strip()]
        self.env[self.res_model].browse(ids)._reject(self.reason.strip())
        return {'type': 'ir.actions.act_window_close'}
