"""Hired labour and equipment: agreed rates, requests, day sheets, supplier reconciliation."""
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

RESOURCE_TYPES = [('labour', 'Labour'), ('equipment', 'Equipment')]
UOMS = [('day', 'Day'), ('hour', 'Hour'), ('month', 'Month')]


class HireAgreement(models.Model):
    _name = 'ew.hire.agreement'
    _description = 'Hire Rate Agreement'
    _inherit = ['ew.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'ew.hire.agreement'
    _order = 'start_date desc, id desc'

    supplier_id = fields.Many2one('res.partner', string='Supplier', required=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    start_date = fields.Date(required=True, default=fields.Date.context_today)
    end_date = fields.Date()
    state = fields.Selection([('draft', 'Draft'), ('active', 'Active'), ('expired', 'Expired'),
                              ('cancelled', 'Cancelled')], string='Status', default='draft', tracking=True, copy=False)
    contract_type = fields.Selection([('ajeer', 'Ajeer'), ('subcontract', 'Subcontract'), ('other', 'Other')])
    ajeer_contract_no = fields.Char(string='Ajeer / Contract No')
    ajeer_expiry = fields.Date(string='Cover Expiry Date')
    license_expiry = fields.Date(string='Supplier License Expiry')
    contract_attachment = fields.Binary(attachment=True)
    contract_attachment_name = fields.Char()
    rate_ids = fields.One2many('ew.hire.rate', 'agreement_id', string='Rates', copy=True)
    terms = fields.Html()
    cover_warning = fields.Char(compute='_compute_cover_warning')

    @api.depends('name', 'supplier_id')
    def _compute_display_name(self):
        for r in self:
            r.display_name = '%s - %s' % (r.name, r.supplier_id.name) if r.supplier_id else r.name

    @api.depends('state', 'ajeer_contract_no', 'contract_type', 'ajeer_expiry')
    def _compute_cover_warning(self):
        """Hiring other firms' workers uncovered is a fine on us, not on them."""
        for r in self:
            warning = False
            if r.state == 'active':
                if r.ajeer_expiry and r.ajeer_expiry < fields.Date.context_today(r):
                    warning = _('The legal cover on this agreement expired on %s.', r.ajeer_expiry)
                elif not r.ajeer_contract_no and not r.contract_type:
                    warning = _('This agreement has no Ajeer / subcontract reference. Hiring labour without legal '
                                'cover exposes your own establishment to penalties.')
            r.cover_warning = warning

    @api.constrains('start_date', 'end_date')
    def _check_period(self):
        for r in self:
            if r.end_date and r.end_date < r.start_date:
                raise ValidationError(_('End Date cannot be before Start Date.'))

    def action_activate(self):
        self.write({'state': 'active'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def _get_rate(self, description, uom, on_date, resource_type):
        """The agreed rate for a trade or machine on a given date."""
        self.ensure_one()
        wanted = (description or '').strip().lower()
        return self.rate_ids.filtered(
            lambda r: r.description.strip().lower() == wanted and r.uom == uom and r.resource_type == resource_type
            and r.valid_from <= on_date and (not r.valid_to or r.valid_to >= on_date)
        ).sorted('valid_from', reverse=True)[:1]

    @api.model
    def _cron_expire(self):
        self.search([('state', '=', 'active'), ('end_date', '<', fields.Date.context_today(self))]).write(
            {'state': 'expired'})


class HireRate(models.Model):
    _name = 'ew.hire.rate'
    _description = 'Hire Rate Item'

    agreement_id = fields.Many2one('ew.hire.agreement', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='agreement_id.company_id', store=True)
    currency_id = fields.Many2one(related='agreement_id.currency_id')
    resource_type = fields.Selection(RESOURCE_TYPES, string='Type', required=True, default='labour')
    description = fields.Char(string='Trade / Equipment', required=True)
    uom = fields.Selection(UOMS, string='Per', required=True, default='day')
    rate = fields.Monetary(required=True)
    min_hours = fields.Float(string='Min Hours Billed')
    overtime_rate = fields.Monetary(string='Overtime / Hour')
    operator_included = fields.Boolean()
    fuel_by = fields.Selection([('us', 'Us'), ('supplier', 'Supplier')])
    transport_charge = fields.Monetary(string='Transport (Lowbed)')
    valid_from = fields.Date(required=True, default=fields.Date.context_today)
    valid_to = fields.Date()

    @api.constrains('resource_type', 'description', 'uom', 'valid_from', 'valid_to')
    def _check_overlap(self):
        for row in self:
            if row.valid_to and row.valid_to < row.valid_from:
                raise ValidationError(_('Valid To is before Valid From (%s).', row.description))
            key = (row.resource_type, row.description.strip().lower(), row.uom)
            for other in row.agreement_id.rate_ids - row:
                if (other.resource_type, other.description.strip().lower(), other.uom) != key:
                    continue
                if row.valid_to and other.valid_from > row.valid_to:
                    continue
                if other.valid_to and other.valid_to < row.valid_from:
                    continue
                raise ValidationError(_('Two rates price %s over the same period.', row.description))


class HireRequest(models.Model):
    _name = 'ew.hire.request'
    _description = 'Hire Request'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'ew.hire.request'
    _order = 'request_date desc, id desc'
    _protected_fields = ('state', 'approved_by_id', 'approved_on', 'rejection_reason', 'estimated_cost',
                         'approval_required_from')

    request_date = fields.Date(required=True, default=fields.Date.context_today)
    supplier_id = fields.Many2one('res.partner', string='Supplier', required=True)
    agreement_id = fields.Many2one('ew.hire.agreement', string='Rate Agreement', required=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    needed_from = fields.Date(required=True)
    needed_to = fields.Date()
    requested_by_id = fields.Many2one('hr.employee', string='Requested By',
                                      default=lambda s: s.env.user.employee_id)
    reason = fields.Text(string='Why is this needed?', required=True)
    line_ids = fields.One2many('ew.hire.request.line', 'request_id', string='Resources', copy=True)
    estimated_cost = fields.Monetary(compute='_compute_estimate', store=True)
    approval_required_from = fields.Selection(
        [('manager', 'Electrical Works Manager'), ('executive', 'Electrical Works Executive')],
        compute='_compute_estimate', store=True)
    state = fields.Selection([('draft', 'Draft'), ('pending', 'Pending Approval'), ('approved', 'Approved'),
                              ('rejected', 'Rejected'), ('cancelled', 'Cancelled')], string='Status',
                             default='draft', tracking=True, copy=False)
    approved_by_id = fields.Many2one('res.users', string='Approved By', readonly=True, copy=False)
    approved_on = fields.Datetime(readonly=True, copy=False)
    rejection_reason = fields.Text(readonly=True, copy=False)

    @api.depends('line_ids.amount')
    def _compute_estimate(self):
        limit = self.env['ew.settings']._get().hire_approval_limit
        for r in self:
            r.estimated_cost = sum(r.line_ids.mapped('amount'))
            r.approval_required_from = 'executive' if limit and r.estimated_cost > limit else 'manager'

    @api.constrains('agreement_id', 'supplier_id', 'needed_from', 'needed_to', 'line_ids')
    def _check_agreement(self):
        """No hire without an agreed price."""
        for r in self:
            agreement = r.agreement_id.sudo()
            if agreement.supplier_id != r.supplier_id:
                raise ValidationError(_('Agreement %s belongs to another supplier.', agreement.name))
            if agreement.state != 'active':
                raise ValidationError(_('Agreement %s is not Active.', agreement.name))
            if agreement.end_date and agreement.end_date < r.needed_from:
                raise ValidationError(_('Agreement %s ends before the dates you need.', agreement.name))
            if r.needed_to and r.needed_to < r.needed_from:
                raise ValidationError(_('Needed To cannot be before Needed From.'))
            # hired *people* on lapsed cover are a fine on our establishment
            if any(l.resource_type == 'labour' for l in r.line_ids):
                for expiry, what in ((agreement.ajeer_expiry, _('Ajeer / subcontract cover')),
                                     (agreement.license_expiry, _('supplier licence'))):
                    if expiry and expiry < r.needed_from:
                        raise ValidationError(_('The %(what)s on agreement %(ref)s lapses on %(date)s, before the '
                                                'labour is needed.', what=what, ref=agreement.name, date=expiry))

    def write(self, vals):
        locked = {'supplier_id', 'agreement_id', 'needed_from', 'needed_to', 'line_ids', 'reason', 'company_id'}
        if not self.env.su and locked & set(vals) and any(r.state not in ('draft', 'rejected') for r in self):
            raise UserError(_('A request that was sent for approval can no longer be changed.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_approved(self):
        if any(r.state == 'approved' for r in self):
            raise UserError(_('An approved request cannot be deleted. Cancel it instead.'))

    def _reprice(self):
        """Recompute the estimate and the approval route from quantities and rates."""
        limit = self.env['ew.settings']._get().hire_approval_limit
        for r in self.sudo():
            for line in r.line_ids:
                line.amount = line.qty * line.expected_units * line.rate
            cost = sum(r.line_ids.mapped('amount'))
            r.write({'estimated_cost': cost,
                     'approval_required_from': 'executive' if limit and cost > limit else 'manager'})

    def action_submit(self):
        self.check_access('write')
        for r in self:
            if r.state not in ('draft', 'rejected'):
                raise UserError(_('Only a draft request can be sent for approval.'))
            if not r.line_ids:
                raise UserError(_('Add at least one resource before asking for approval.'))
            r._check_agreement()
            r._reprice()
            r.sudo().write({'state': 'pending', 'rejection_reason': False})

    def _check_approver(self):
        self.check_access('read')
        for r in self:
            if r.state != 'pending':
                raise UserError(_('Only a request pending approval can be approved or rejected.'))
            user = self.env.user
            group = 'electrical_works.group_%s' % r.approval_required_from
            if not (user.has_group(group) or user.has_group('base.group_system')):
                label = dict(r._fields['approval_required_from']._description_selection(r.env))
                raise UserError(_('This request costs %(cost)s and needs the %(role)s role to approve.',
                                  cost=r.currency_id.format(r.estimated_cost), role=label[r.approval_required_from]))

    def action_approve(self):
        self._check_approver()
        self.sudo().write({'state': 'approved', 'approved_by_id': self.env.uid, 'approved_on': fields.Datetime.now()})

    def action_reject_wizard(self):
        self._check_approver()
        return {'type': 'ir.actions.act_window', 'name': _('Reject'), 'res_model': 'ew.reason.wizard',
                'view_mode': 'form', 'target': 'new',
                'context': {'default_res_model': self._name, 'default_res_ids': str(self.ids)}}

    def _reject(self, reason):
        if not reason:
            raise UserError(_('Give a reason for rejecting this request.'))
        self._check_approver()
        self.sudo().write({'state': 'rejected', 'rejection_reason': reason})

    def action_cancel(self):
        self.check_access('write')
        if any(r.state == 'approved' for r in self) and not self.env.user.has_group('electrical_works.group_manager'):
            raise UserError(_('Only a manager can cancel an approved request.'))
        self.sudo().write({'state': 'cancelled'})


class HireRequestLine(models.Model):
    _name = 'ew.hire.request.line'
    _description = 'Hire Request Item'

    request_id = fields.Many2one('ew.hire.request', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='request_id.company_id', store=True)
    currency_id = fields.Many2one(related='request_id.currency_id')
    resource_type = fields.Selection(RESOURCE_TYPES, string='Type', required=True, default='labour')
    description = fields.Char(string='Trade / Equipment', required=True)
    uom = fields.Selection(UOMS, string='Per', required=True, default='day')
    qty = fields.Float(string='Qty', required=True, default=1.0)
    expected_units = fields.Float(string='Expected Days / Hours', default=1.0)
    rate = fields.Monetary()
    amount = fields.Monetary(string='Estimated', compute='_compute_amount', store=True)

    @api.depends('qty', 'expected_units', 'rate')
    def _compute_amount(self):
        for l in self:
            l.amount = l.qty * l.expected_units * l.rate

    def _fill_rate(self):
        for l in self.filtered(lambda l: not l.rate):
            request = l.request_id
            found = request.agreement_id.sudo()._get_rate(l.description, l.uom, request.needed_from, l.resource_type)
            if not found:
                raise ValidationError(_('%(item)s is not priced in agreement %(ref)s for %(date)s.',
                                        item=l.description, ref=request.agreement_id.name, date=request.needed_from))
            l.sudo().rate = found.rate

    def _check_open(self):
        if not self.env.su and any(l.request_id.state not in ('draft', 'rejected') for l in self):
            raise UserError(_('A request that was sent for approval can no longer be changed.'))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._check_open()
        lines._fill_rate()
        return lines

    def write(self, vals):
        self._check_open()
        res = super().write(vals)
        if {'rate', 'description', 'uom', 'resource_type'} & set(vals):
            self._fill_rate()
        return res

    def unlink(self):
        self._check_open()
        return super().unlink()


class HireDaySheet(models.Model):
    _name = 'ew.hire.day.sheet'
    _description = 'Hire Day Sheet'
    _inherit = ['ew.sequenced.mixin', 'mail.thread']
    _sequence_code = 'ew.hire.day.sheet'
    _order = 'sheet_date desc, id desc'

    sheet_date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    supplier_id = fields.Many2one('res.partner', string='Supplier', required=True)
    agreement_id = fields.Many2one('ew.hire.agreement', string='Rate Agreement')
    request_id = fields.Many2one('ew.hire.request', string='Hire Request')
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    supervisor_id = fields.Many2one('hr.employee', string='Our Supervisor', required=True,
                                    default=lambda s: s.env.user.employee_id)
    state = fields.Selection([('draft', 'Draft'), ('pending', 'Pending Client Approval'), ('approved', 'Approved'),
                              ('disputed', 'Disputed'), ('cancelled', 'Cancelled')], string='Status',
                             default='draft', tracking=True, copy=False)
    line_ids = fields.One2many('ew.hire.day.sheet.line', 'sheet_id', string='Resources', copy=True)
    task_ids = fields.One2many('ew.hire.day.sheet.task', 'sheet_id', string='Tasks')
    client_rep_name = fields.Char(string='Client Representative')
    client_approved = fields.Boolean(string='Confirmed by Client', copy=False, tracking=True)
    approval_attachment = fields.Binary(string='Signed Sheet', attachment=True, copy=False)
    approval_attachment_name = fields.Char()
    total_amount = fields.Monetary(compute='_compute_totals', store=True)
    unallocated_amount = fields.Monetary(string='Unallocated Cost', compute='_compute_totals', store=True)

    @api.depends('line_ids.amount', 'task_ids')
    def _compute_totals(self):
        for r in self:
            total = r.currency_id.round(sum(r.line_ids.mapped('amount')))
            r.total_amount = total
            r.unallocated_amount = 0.0 if r.task_ids else total

    @api.constrains('state', 'client_approved')
    def _check_confirmation(self):
        if not self.env['ew.settings']._get().require_client_approval_on_day_sheet:
            return
        for r in self:
            if r.state == 'approved' and not r.client_approved:
                raise ValidationError(_("Tick 'Confirmed by Client' before approving this sheet - an unconfirmed sheet "
                                        'is what you will be asked to prove when the supplier invoice arrives.'))

    def action_send(self):
        self.write({'state': 'pending'})

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_dispute(self):
        self.write({'state': 'disputed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_draft(self):
        self.write({'state': 'draft'})


class HireDaySheetLine(models.Model):
    _name = 'ew.hire.day.sheet.line'
    _description = 'Hire Day Sheet Resource'

    sheet_id = fields.Many2one('ew.hire.day.sheet', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='sheet_id.company_id', store=True)
    currency_id = fields.Many2one(related='sheet_id.currency_id')
    resource_type = fields.Selection(RESOURCE_TYPES, string='Type', required=True, default='labour')
    description = fields.Char(string='Trade / Equipment', required=True)
    person_name = fields.Char(string='Name / Plate')
    id_number = fields.Char(string='ID / Serial')
    uom = fields.Selection(UOMS, string='Per', required=True, default='day')
    qty = fields.Float(string='Qty', default=1.0)
    hours = fields.Float(string='Hours Worked')
    rate = fields.Monetary()
    overtime_hours = fields.Float(string='OT Hours')
    overtime_rate = fields.Monetary(string='OT Rate')
    downtime_hours = fields.Float()
    amount = fields.Monetary(compute='_compute_amount', store=True)
    remarks = fields.Char()

    def _agreed(self):
        sheet = self.sheet_id
        if not sheet.agreement_id:
            return self.env['ew.hire.rate']
        return sheet.agreement_id.sudo()._get_rate(self.description, self.uom, sheet.sheet_date, self.resource_type)

    @api.depends('uom', 'qty', 'hours', 'downtime_hours', 'rate', 'overtime_hours', 'overtime_rate',
                 'description', 'resource_type', 'sheet_id.agreement_id', 'sheet_id.sheet_date')
    def _compute_amount(self):
        for l in self:
            if l.uom == 'hour':
                billable = max(l.hours - l.downtime_hours, 0.0)
                # suppliers bill a floor regardless of the hours actually worked
                billable = max(billable, l._agreed().min_hours)
                base = billable * l.rate
            else:
                base = (l.qty or 1.0) * l.rate
            l.amount = base + l.overtime_hours * l.overtime_rate

    def _fill_rates(self):
        for l in self:
            agreed = l._agreed()
            vals = {}
            if not l.rate and agreed:
                vals['rate'] = agreed.rate
            if not l.overtime_rate and agreed.overtime_rate:
                vals['overtime_rate'] = agreed.overtime_rate
            if vals:
                super(HireDaySheetLine, l).write(vals)
            if not l.rate:
                raise ValidationError(_('No rate for %s.', l.description))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._fill_rates()
        return lines

    def write(self, vals):
        res = super().write(vals)
        if {'rate', 'description', 'uom', 'resource_type'} & set(vals):
            self._fill_rates()
        return res


class HireDaySheetTask(models.Model):
    _name = 'ew.hire.day.sheet.task'
    _description = 'Hire Day Sheet Task'

    sheet_id = fields.Many2one('ew.hire.day.sheet', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='sheet_id.company_id', store=True)
    currency_id = fields.Many2one(related='sheet_id.currency_id')
    work_order_id = fields.Many2one('ew.work.order', string='Work Order', required=True, index=True)
    task_type_id = fields.Many2one(related='work_order_id.task_type_id', string='Task')
    hours = fields.Float(string='Hours Spent')
    allocated_amount = fields.Monetary(string='Allocated Cost', compute='_compute_allocation', store=True)

    @api.depends('hours', 'sheet_id.total_amount', 'sheet_id.task_ids.hours')
    def _compute_allocation(self):
        """Spread the day's hired cost over its tasks: by hours when every task
        records them, otherwise equally. The last task takes the rounding."""
        for task in self:
            sheet = task.sheet_id
            tasks = list(sheet.task_ids)
            basis = [t.hours for t in tasks]
            if not all(h > 0 for h in basis):
                basis = [1.0] * len(tasks)
            total, allocated, share = sheet.total_amount, 0.0, 0.0
            for i, other in enumerate(tasks):
                share = total - allocated if i == len(tasks) - 1 else sheet.currency_id.round(total * basis[i] / sum(basis))
                if other == task:
                    break
                allocated += share
            task.allocated_amount = share

    def write(self, vals):
        if not self.env.su and 'allocated_amount' in vals:
            raise UserError(_('The allocated cost is computed by the system.'))
        return super().write(vals)


class HireReconciliation(models.Model):
    _name = 'ew.hire.reconciliation'
    _description = 'Hire Invoice Reconciliation'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'mail.thread']
    _sequence_code = 'ew.hire.reconciliation'
    _order = 'to_date desc, id desc'
    _protected_fields = ('bill_id', 'cancelled')

    supplier_id = fields.Many2one('res.partner', string='Supplier', required=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    from_date = fields.Date(required=True)
    to_date = fields.Date(required=True)
    invoice_no = fields.Char(string='Supplier Invoice No')
    invoice_date = fields.Date(string='Supplier Invoice Date')
    invoice_amount = fields.Monetary(string='Supplier Invoice Amount')
    line_ids = fields.One2many('ew.hire.reconciliation.line', 'reconciliation_id', string='Lines')
    our_amount = fields.Monetary(string='Our Sheets Total', compute='_compute_totals', store=True)
    matched_amount = fields.Monetary(string='Matched (payable)', compute='_compute_totals', store=True)
    difference = fields.Monetary(compute='_compute_totals', store=True)
    bill_id = fields.Many2one('account.move', string='Vendor Bill', readonly=True, copy=False)
    bill_name = fields.Char(string='Bill', compute='_compute_bill_name', compute_sudo=True)
    cancelled = fields.Boolean(copy=False)
    state = fields.Selection([('draft', 'Draft'), ('matched', 'Matched'), ('disputed', 'Disputed'),
                              ('invoiced', 'Invoiced'), ('cancelled', 'Cancelled')], string='Status',
                             compute='_compute_state', store=True, tracking=True)
    notes = fields.Text()

    @api.depends('line_ids.our_amount', 'line_ids.invoiced_amount', 'invoice_amount')
    def _compute_totals(self):
        for r in self:
            r.our_amount = sum(r.line_ids.mapped('our_amount'))
            # we pay what both sides agree on; anything billed on top stays unpaid
            r.matched_amount = sum(min(l.our_amount, l.invoiced_amount) for l in r.line_ids)
            r.difference = r.invoice_amount - r.our_amount

    @api.depends('cancelled', 'bill_id', 'line_ids', 'difference')
    def _compute_state(self):
        for r in self:
            if r.cancelled:
                r.state = 'cancelled'
            elif r.bill_id:
                r.state = 'invoiced'
            elif r.line_ids:
                r.state = 'matched' if abs(r.difference) < 0.01 else 'disputed'
            else:
                r.state = 'draft'

    @api.depends('bill_id.name')
    def _compute_bill_name(self):
        for r in self:
            name = r.bill_id.name
            r.bill_name = (name if name and name != '/' else _('Draft Bill')) if r.bill_id else False

    @api.constrains('from_date', 'to_date')
    def _check_dates(self):
        for r in self:
            if r.to_date < r.from_date:
                raise ValidationError(_('To Date cannot be before From Date.'))

    def action_load_sheets(self):
        """Pull our own evidence for the period before looking at their invoice."""
        self.ensure_one()
        self.check_access('write')
        if self.state in ('invoiced', 'cancelled'):
            raise UserError(_('This reconciliation can no longer be changed.'))
        sheets = self.env['ew.hire.day.sheet'].search([
            ('supplier_id', '=', self.supplier_id.id), ('company_id', '=', self.company_id.id),
            ('sheet_date', '>=', self.from_date), ('sheet_date', '<=', self.to_date),
            ('state', 'in', ('approved', 'pending'))], order='sheet_date')
        self.env['ew.hire.reconciliation.line'].create([{
            'reconciliation_id': self.id, 'sheet_id': s.id, 'our_amount': s.total_amount,
            'remarks': False if s.client_approved else _('Sheet not confirmed by the client'),
        } for s in sheets - self.line_ids.sheet_id])

    def action_create_bill(self):
        self.ensure_one()
        self.check_access('write')
        record = self.sudo()
        if record.cancelled:
            raise UserError(_('This reconciliation is cancelled.'))
        if record.bill_id and record.bill_id.state != 'cancel':
            raise UserError(_('A vendor bill already exists for this reconciliation.'))
        if record.matched_amount <= 0:
            raise UserError(_('Nothing is matched yet, so there is nothing to pay.'))
        settings = self.env['ew.settings']._get()
        vals = {'name': _('Hired labour and equipment %(start)s to %(end)s (reconciliation %(ref)s)',
                          start=record.from_date, end=record.to_date, ref=record.name),
                'quantity': 1, 'price_unit': record.matched_amount}
        if settings.analytic_account_id:
            vals['analytic_distribution'] = {str(settings.analytic_account_id.id): 100}
        line = {}
        if settings.purchase_tax_ids.filtered(lambda t: t.company_id == record.company_id):
            line['tax_ids'] = [fields.Command.set(
                settings.purchase_tax_ids.filtered(lambda t: t.company_id == record.company_id).ids)]
        bill = self.env['account.move'].sudo().with_company(record.company_id).create({
            'move_type': 'in_invoice', 'partner_id': record.supplier_id.id, 'company_id': record.company_id.id,
            'invoice_date': record.invoice_date or fields.Date.context_today(self), 'ref': record.invoice_no,
            'invoice_origin': record.name, 'invoice_line_ids': [fields.Command.create(dict(vals, **line))]})
        record.write({'bill_id': bill.id})
        return True

    def action_cancel(self):
        self.check_access('write')
        if any(r.sudo().bill_id and r.sudo().bill_id.state != 'cancel' for r in self):
            raise UserError(_('Cancel or delete the vendor bill first.'))
        self.sudo().write({'cancelled': True, 'bill_id': False})


class HireReconciliationLine(models.Model):
    _name = 'ew.hire.reconciliation.line'
    _description = 'Hire Reconciliation Line'

    reconciliation_id = fields.Many2one('ew.hire.reconciliation', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='reconciliation_id.company_id', store=True)
    currency_id = fields.Many2one(related='reconciliation_id.currency_id')
    sheet_id = fields.Many2one('ew.hire.day.sheet', string='Day Sheet')
    sheet_date = fields.Date(related='sheet_id.sheet_date', string='Date')
    our_amount = fields.Monetary(string='Our Sheet')
    invoiced_amount = fields.Monetary(string='Supplier Invoice')
    difference = fields.Monetary(compute='_compute_difference', store=True)
    remarks = fields.Char()

    @api.depends('our_amount', 'invoiced_amount')
    def _compute_difference(self):
        for l in self:
            l.difference = l.invoiced_amount - l.our_amount
