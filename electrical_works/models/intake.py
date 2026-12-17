"""A task that has arrived but is not yet work: the supervisor decides who does
it and when, then it becomes a work order."""
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import local_date
from .work_order import PHOTO_FIELDS, PRIORITIES, SOURCES

_logger = logging.getLogger(__name__)

CARRIED = (
    'platform_task_no', 'source', 'task_type_id', 'contract_id', 'platform_account_id', 'company_id',
    'district', 'station', 'feeder_id', 'work_category', 'main_classification', 'priority',
    'isolation_point', 'latitude', 'longitude', 'description', 'received_date', 'team_id',
    'assigned_date', 'notice_no', 'materials', 'completed_at',
) + PHOTO_FIELDS


class TaskIntake(models.Model):
    _name = 'ew.task.intake'
    _description = 'Task Intake'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'ew.photo.mixin', 'mail.thread']
    _sequence_code = 'ew.task.intake'
    _order = 'received_date desc, id desc'
    _rec_names_search = ['name', 'platform_task_no']
    _protected_fields = ('work_order_id',)

    platform_task_no = fields.Char(string='Task No', required=True, index=True, tracking=True, copy=False)
    source = fields.Selection(SOURCES, default='platform')
    task_type_id = fields.Many2one('ew.task.type', string='Task Type', tracking=True)
    feeder_id = fields.Many2one('ew.feeder', string='Feeder / Line')
    contract_id = fields.Many2one('ew.contract', string='Contract')
    platform_account_id = fields.Many2one('ew.platform.account', string='Platform Account')
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    priority = fields.Selection(PRIORITIES)
    state = fields.Selection([('pending', 'Pending'), ('converted', 'Converted'), ('cancelled', 'Cancelled')],
                             string='Status', default='pending', readonly=True, tracking=True, copy=False)
    work_order_id = fields.Many2one('ew.work.order', string='Work Order', readonly=True, copy=False)
    team_id = fields.Many2one('ew.team', string='Team', tracking=True)
    assigned_date = fields.Date()
    notice_no = fields.Char()
    qty = fields.Float(string='Quantity (Meters)', default=1.0)
    completed_at = fields.Datetime(string='Closed At')
    materials = fields.Text()
    district = fields.Char()
    station = fields.Char()
    work_category = fields.Char(string='Category')
    main_classification = fields.Char()
    isolation_point = fields.Char()
    latitude = fields.Char()
    longitude = fields.Char()
    received_date = fields.Datetime(string='Received', default=fields.Datetime.now)
    description = fields.Text()

    def _guard(self, vals):
        super()._guard(vals)
        if not self.env.su and (vals.get('state') == 'converted' or (
                'state' in vals and any(r.state == 'converted' for r in self))):
            raise UserError(_('The status of a converted task cannot be edited.'))

    @api.constrains('platform_task_no', 'state')
    def _check_clash(self):
        for r in self:
            if r.state == 'cancelled':
                continue
            clash = self.sudo().search([('platform_task_no', '=', r.platform_task_no), ('id', '!=', r.id),
                                        ('state', '!=', 'cancelled')], limit=1)
            if clash:
                raise ValidationError(_('Task %(no)s is already waiting as %(ref)s.',
                                        no=r.platform_task_no, ref=clash.name))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['platform_task_no'] = (vals.get('platform_task_no') or '').strip()
        records = super().create(vals_list)
        records._auto_convert()
        return records

    def write(self, vals):
        if vals.get('platform_task_no'):
            vals = dict(vals, platform_task_no=vals['platform_task_no'].strip())
        res = super().write(vals)
        if set(vals) - {'state', 'work_order_id'}:
            self._auto_convert()
        return res

    def _not_ready_reason(self):
        """Why this task cannot become a work order yet, or False when it can."""
        self.ensure_one()
        if self.state == 'converted':
            return _('Already converted to %s.', self.work_order_id.name)
        if self.state == 'cancelled':
            return _('This task was cancelled.')
        if not self.task_type_id:
            return _('Choose the Task Type first (or fill it in Platform Observations and re-run the import).')
        contract = (self.contract_id or self.env['ew.settings']._get().default_contract_id).sudo()
        on_date = self.assigned_date or local_date(self.env, fields.Datetime.now())
        if not contract or not contract._rate_row(self.task_type_id, on_date):
            return _('%(task)s has no price in contract %(contract)s. Add it to the contract rates first.',
                     task=self.task_type_id.name, contract=contract.name or _('(none)'))
        if not (self.team_id and self.assigned_date):
            return _('Enter the Team and the Assigned Date before creating the work order.')
        if self.env['ew.work.order'].sudo().search_count([('platform_task_no', '=', self.platform_task_no)]):
            return _('A work order for task %s already exists.', self.platform_task_no)
        return False

    def _auto_convert(self):
        """With the setting on, a complete task turns into its work order by itself."""
        if not self.env['ew.settings']._get().auto_create_work_orders:
            return
        for record in self:
            if record.state != 'pending' or record._not_ready_reason():
                continue
            try:
                with self.env.cr.savepoint():
                    record._make_work_order()
            except Exception:
                _logger.exception('Automatic work order failed for %s', record.name)

    def _make_work_order(self):
        self.ensure_one()
        reason = self._not_ready_reason()
        if reason:
            raise UserError(reason)
        values = {}
        for key in CARRIED:
            value = self[key]
            if value:
                values[key] = value.id if isinstance(value, models.BaseModel) else value
        values.update(qty=self.qty or 1, received_date=self.received_date or fields.Datetime.now(),
                      state='executed' if self.completed_at else 'assigned')
        # finished work coming from a report has its evidence in the report
        order = self.env['ew.work.order'].with_context(ew_from_import=bool(self.completed_at)).create(values)
        self.sudo().write({'state': 'converted', 'work_order_id': order.id})
        return order

    def action_make_work_order(self):
        self.ensure_one()
        order = self._make_work_order()
        return {'type': 'ir.actions.act_window', 'res_model': 'ew.work.order', 'res_id': order.id,
                'view_mode': 'form'}

    def action_make_work_orders(self):
        """Convert several at once; one bad task must not stop the others."""
        done, failed = 0, []
        for record in self:
            try:
                with self.env.cr.savepoint():
                    record._make_work_order()
                done += 1
            except (UserError, ValidationError) as exc:
                failed.append('%s: %s' % (record.name, exc.args[0]))
        message = _('%s work order(s) created.', done)
        if failed:
            message += '\n' + '\n'.join(failed)
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'title': _('Create Work Orders'), 'message': message, 'type': 'warning' if failed else 'success',
            'sticky': bool(failed), 'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'}}}

    def action_cancel(self):
        if any(r.state != 'pending' for r in self):
            raise UserError(_('Only a pending task can be cancelled.'))
        self.write({'state': 'cancelled'})

    def action_reopen(self):
        if any(r.state != 'cancelled' for r in self):
            raise UserError(_('Only a cancelled task can be reopened.'))
        self.write({'state': 'pending'})


class SetTaskTypeWizard(models.TransientModel):
    _name = 'ew.set.task.type.wizard'
    _description = 'Set Task Type'

    task_type_id = fields.Many2one('ew.task.type', string='Task Type', required=True)

    def action_apply(self):
        records = self.env['ew.task.intake'].browse(self.env.context.get('active_ids', []))
        records.filtered(lambda r: r.state == 'pending').write({'task_type_id': self.task_type_id.id})
        return {'type': 'ir.actions.act_window_close'}
