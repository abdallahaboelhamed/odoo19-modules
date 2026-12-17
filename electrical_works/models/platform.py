from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PlatformAccount(models.Model):
    _name = 'ew.platform.account'
    _description = 'Platform Account'
    _inherit = ['mail.thread']
    _order = 'name'
    _rec_names_search = ['name', 'username']

    name = fields.Char(string='Account Code', required=True)
    username = fields.Char(string='Username on Platform')
    contract_id = fields.Many2one('ew.contract', string='Contract')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    region = fields.Char()
    activation_date = fields.Date()
    state = fields.Selection([('active', 'Active'), ('suspended', 'Suspended'), ('withdrawn', 'Withdrawn')],
                             string='Status', default='active', tracking=True)
    assignment_ids = fields.One2many('ew.account.assignment', 'account_id', string='Assignments')
    current_technician_id = fields.Many2one(
        'hr.employee', string='Current Technician', compute='_compute_current', store=True)
    last_task_date = fields.Date(string='Last Task Received', readonly=True, copy=False)
    idle_days = fields.Integer(readonly=True, copy=False)
    notes = fields.Text()

    _name_uniq = models.Constraint('unique(name)', 'This account code already exists.')

    @api.depends('assignment_ids.to_date', 'assignment_ids.from_date', 'assignment_ids.employee_id',
                 'assignment_ids.team_id.leader_id')
    def _compute_current(self):
        for account in self:
            current = account.assignment_ids.filtered(lambda a: not a.to_date).sorted('from_date', reverse=True)[:1]
            account.current_technician_id = current.employee_id or current.team_id.leader_id

    @api.model
    def _cron_refresh_idle_days(self):
        today = fields.Date.context_today(self)
        for account in self.search([('state', '=', 'active')]):
            since = account.last_task_date or account.activation_date
            idle = max(0, (today - since).days) if since else 0
            if idle != account.idle_days:
                account.idle_days = idle


class AccountAssignment(models.Model):
    _name = 'ew.account.assignment'
    _description = 'Platform Account Assignment'
    _inherit = ['ew.sequenced.mixin']
    _sequence_code = 'ew.account.assignment'
    _order = 'from_date desc, id desc'

    account_id = fields.Many2one('ew.platform.account', string='Platform Account', required=True, index=True)
    company_id = fields.Many2one(related='account_id.company_id', store=True)
    employee_id = fields.Many2one('hr.employee', string='Technician')
    team_id = fields.Many2one('ew.team', string='Team')
    from_date = fields.Date(required=True, default=fields.Date.context_today)
    to_date = fields.Date()
    is_active = fields.Boolean(string='Active', compute='_compute_is_active', store=True)
    reason = fields.Text(string='Reason for Change')

    @api.depends('to_date')
    def _compute_is_active(self):
        for r in self:
            r.is_active = not r.to_date

    @api.constrains('account_id', 'employee_id', 'team_id', 'from_date', 'to_date')
    def _check_assignment(self):
        """One account, one technician at a time."""
        for r in self:
            if not (r.employee_id or r.team_id):
                raise ValidationError(_('Pick the technician or the team running this account.'))
            if r.employee_id and r.team_id:
                raise ValidationError(_('Pick either a technician or a team, not both.'))
            if r.to_date and r.to_date < r.from_date:
                raise ValidationError(_('To Date cannot be before From Date.'))
            for other in self.search([('account_id', '=', r.account_id.id), ('id', '!=', r.id)]):
                if r.to_date and other.from_date > r.to_date:
                    continue
                if other.to_date and other.to_date < r.from_date:
                    continue
                raise ValidationError(_(
                    'Account %(account)s is already assigned to %(who)s in this period (%(ref)s).',
                    account=r.account_id.name, who=other.employee_id.name or other.team_id.name, ref=other.name))
