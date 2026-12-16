from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

from .master import TIRE_POSITIONS


class TruckiTripExpense(models.Model):
    _name = 'trucki.trip.expense'
    _description = 'Trip Expense'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread']
    _sequence_code = 'trucki.trip.expense'
    _order = 'expense_date desc, id desc'

    trip_id = fields.Many2one('trucki.trip', required=True, ondelete='restrict', index=True)
    currency_id = fields.Many2one(related='trip_id.currency_id')
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed'), ('cancelled', 'Cancelled')],
                             default='draft', tracking=True, copy=False)
    expense_type = fields.Selection(
        [('toll', 'Toll'), ('meal', 'Meal'), ('fuel', 'Fuel'), ('repair', 'Repair'), ('permit', 'Permit'),
         ('parking', 'Parking'), ('fine', 'Fine'), ('cleaning', 'Cleaning'), ('other', 'Other')], required=True)
    expense_date = fields.Date(default=fields.Date.context_today, required=True)
    amount = fields.Monetary(currency_field='currency_id', required=True)
    paid_by = fields.Selection([('advance', 'Driver Cash Advance'), ('card', 'Company Card'),
                                ('personal', 'Driver Personal')], default='advance', required=True)
    receipt_ids = fields.Many2many('ir.attachment', string='Receipts')
    remarks = fields.Char()

    def action_confirm(self): self.write({'state': 'confirmed'})
    def action_cancel(self): self.write({'state': 'cancelled'})
    def action_draft(self): self.write({'state': 'draft'})


class TruckiFuelLog(models.Model):
    _name = 'trucki.fuel.log'
    _description = 'Fuel Log'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread']
    _sequence_code = 'trucki.fuel.log'
    _order = 'fueling_date desc, id desc'

    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', required=True, index=True)
    driver_id = fields.Many2one('trucki.driver')
    trip_id = fields.Many2one('trucki.trip', index=True)
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed'), ('cancelled', 'Cancelled')],
                             default='draft', tracking=True, copy=False)
    fueling_date = fields.Date(default=fields.Date.context_today, required=True)
    fuel_type = fields.Selection([('diesel', 'Diesel'), ('petrol', 'Petrol'), ('gas', 'Natural Gas')], default='diesel')
    station_name = fields.Char()
    payment_method = fields.Selection([('card', 'Fuel Card'), ('cash', 'Cash'), ('account', 'Company Account')],
                                      default='card')
    fuel_card_number = fields.Char()
    liters = fields.Float(required=True)
    price_per_liter = fields.Monetary(currency_field='currency_id', required=True)
    total_cost = fields.Monetary(compute='_compute_total', store=True, currency_field='currency_id')
    odometer_reading = fields.Float()
    km_since_last_fill = fields.Float(compute='_compute_consumption', store=True)
    km_per_liter = fields.Float(string='Efficiency (km/L)', compute='_compute_consumption', store=True)
    receipt_ids = fields.Many2many('ir.attachment', string='Receipts')
    remarks = fields.Char()

    @api.depends('liters', 'price_per_liter')
    def _compute_total(self):
        for r in self:
            r.total_cost = r.liters * r.price_per_liter

    @api.depends('vehicle_id', 'odometer_reading', 'liters', 'fueling_date')
    def _compute_consumption(self):
        for r in self:
            r.km_since_last_fill = r.km_per_liter = 0.0
            if not r.vehicle_id or not r.odometer_reading:
                continue
            prev = self.search([('vehicle_id', '=', r.vehicle_id.id), ('state', '=', 'confirmed'),
                                ('fueling_date', '<=', r.fueling_date), ('id', '!=', r._origin.id or 0),
                                ('odometer_reading', '<', r.odometer_reading)],
                               order='fueling_date desc, id desc', limit=1)
            if prev:
                r.km_since_last_fill = r.odometer_reading - prev.odometer_reading
                if r.km_since_last_fill > 0 and r.liters > 0:
                    r.km_per_liter = r.km_since_last_fill / r.liters

    @api.onchange('vehicle_id')
    def _onchange_vehicle(self):
        if not self.price_per_liter:
            self.price_per_liter = float(self.env['ir.config_parameter'].sudo().get_param(
                'trucki.default_fuel_price_per_liter', 0.0) or 0.0)

    @api.onchange('trip_id')
    def _onchange_trip(self):
        if self.trip_id:
            self.vehicle_id = self.trip_id.truck_id
            self.driver_id = self.trip_id.driver_id

    def action_confirm(self):
        for r in self:
            if r.vehicle_id and r.odometer_reading > r.vehicle_id.odometer:
                r.vehicle_id.odometer = r.odometer_reading
        self.write({'state': 'confirmed'})

    def action_cancel(self): self.write({'state': 'cancelled'})
    def action_draft(self): self.write({'state': 'draft'})


class TruckiWeighbridgeLog(models.Model):
    _name = 'trucki.weighbridge.log'
    _description = 'Weighbridge Log'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread']
    _sequence_code = 'trucki.weighbridge.log'
    _order = 'weighbridge_datetime desc, id desc'

    log_type = fields.Selection([('loading', 'Loading'), ('discharge', 'Discharge')], required=True)
    trip_id = fields.Many2one('trucki.trip', required=True, index=True, ondelete='restrict')
    partner_id = fields.Many2one(related='trip_id.partner_id', store=True)
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed'), ('cancelled', 'Cancelled')],
                             default='draft', tracking=True, copy=False)
    weighbridge_datetime = fields.Datetime(default=fields.Datetime.now)
    weighbridge_name = fields.Char()
    ticket_number = fields.Char()
    gross_weight = fields.Float(digits=(12, 3))
    tare_weight = fields.Float(digits=(12, 3))
    net_weight = fields.Float(digits=(12, 3), compute='_compute_net', store=True)
    ticket_ids = fields.Many2many('ir.attachment', string='Ticket')
    remarks = fields.Char()

    @api.depends('gross_weight', 'tare_weight')
    def _compute_net(self):
        for r in self:
            r.net_weight = r.gross_weight - r.tare_weight

    def _check_weights(self):
        for r in self:
            if r.gross_weight <= 0 or r.tare_weight <= 0:
                raise ValidationError(_('Gross and tare weights must be greater than zero.'))
            if r.gross_weight <= r.tare_weight:
                raise ValidationError(_('Gross weight must be greater than tare weight.'))

    def action_confirm(self):
        self._check_weights()
        for r in self:
            dup = self.search([('id', '!=', r.id), ('trip_id', '=', r.trip_id.id), ('log_type', '=', r.log_type),
                               ('state', '=', 'confirmed')], limit=1)
            if dup:
                raise UserError(_('A %(type)s weighbridge log already exists for trip %(trip)s: %(log)s',
                                  type=r.log_type, trip=r.trip_id.name, log=dup.name))
        self.write({'state': 'confirmed'})

    def action_cancel(self): self.write({'state': 'cancelled'})
    def action_draft(self): self.write({'state': 'draft'})


class TruckiDriverAdvance(models.Model):
    _name = 'trucki.driver.advance'
    _description = 'Driver Advance'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread']
    _sequence_code = 'trucki.driver.advance'
    _order = 'advance_date desc, id desc'

    driver_id = fields.Many2one('trucki.driver', required=True, tracking=True)
    trip_id = fields.Many2one('trucki.trip')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    state = fields.Selection([('draft', 'Draft'), ('paid', 'Paid'), ('cancelled', 'Cancelled')],
                             default='draft', tracking=True, copy=False)
    settlement_status = fields.Selection(
        [('unsettled', 'Unsettled'), ('partial', 'Partially Settled'), ('settled', 'Settled')],
        compute='_compute_outstanding', store=True)
    advance_date = fields.Date(default=fields.Date.context_today, required=True)
    advance_amount = fields.Monetary(currency_field='currency_id', required=True)
    purpose = fields.Char()
    settled_amount = fields.Monetary(currency_field='currency_id')
    returned_amount = fields.Monetary(currency_field='currency_id')
    outstanding = fields.Monetary(compute='_compute_outstanding', store=True, currency_field='currency_id')
    settlement_date = fields.Date()
    move_id = fields.Many2one('account.move', string='Journal Entry', copy=False, readonly=True)

    @api.depends('advance_amount', 'settled_amount', 'returned_amount')
    def _compute_outstanding(self):
        for r in self:
            r.outstanding = r.advance_amount - r.settled_amount - r.returned_amount
            if r.outstanding <= 0 and r.advance_amount:
                r.settlement_status = 'settled'
            elif r.settled_amount or r.returned_amount:
                r.settlement_status = 'partial'
            else:
                r.settlement_status = 'unsettled'

    @api.constrains('advance_amount', 'settled_amount', 'returned_amount')
    def _check_amounts(self):
        for r in self:
            if r.advance_amount <= 0:
                raise ValidationError(_('Advance amount must be positive.'))
            if r.settled_amount + r.returned_amount > r.advance_amount:
                raise ValidationError(_('Settled + returned amounts cannot exceed the advance.'))

    @api.onchange('trip_id')
    def _onchange_trip(self):
        if self.trip_id and self.trip_id.driver_id:
            self.driver_id = self.trip_id.driver_id

    def action_pay(self): self.write({'state': 'paid'})
    def action_cancel(self): self.write({'state': 'cancelled'})
    def action_draft(self): self.write({'state': 'draft'})


class TruckiCargoClaim(models.Model):
    _name = 'trucki.cargo.claim'
    _description = 'Cargo Claim'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'trucki.cargo.claim'
    _order = 'claim_date desc, id desc'

    trip_id = fields.Many2one('trucki.trip', required=True, tracking=True, ondelete='restrict')
    claim_date = fields.Date(default=fields.Date.context_today, required=True)
    claim_type = fields.Selection(
        [('shortage', 'Shortage'), ('damage', 'Damage'), ('contamination', 'Contamination'),
         ('spillage', 'Spillage'), ('theft', 'Theft'), ('other', 'Other')], default='shortage', required=True)
    state = fields.Selection([('draft', 'Draft'), ('investigation', 'Under Investigation'),
                              ('settled', 'Settled'), ('cancelled', 'Cancelled')],
                             default='draft', tracking=True, copy=False)
    company_id = fields.Many2one(related='trip_id.company_id', store=True)
    currency_id = fields.Many2one(related='trip_id.currency_id')
    partner_id = fields.Many2one(related='trip_id.partner_id', store=True)
    discharge_customer_id = fields.Many2one(related='trip_id.discharge_customer_id')
    truck_id = fields.Many2one(related='trip_id.truck_id', store=True)
    driver_id = fields.Many2one(related='trip_id.driver_id', store=True)
    route_id = fields.Many2one(related='trip_id.route_id')
    cargo_description = fields.Text()
    loading_net_weight = fields.Float(digits=(12, 3))
    discharge_net_weight = fields.Float(digits=(12, 3))
    weight_difference = fields.Float(digits=(12, 3), compute='_compute_weight_difference', store=True)
    loss_quantity_tons = fields.Float(digits=(12, 3))
    tolerance_percent = fields.Float()
    allowed_tolerance_tons = fields.Float(digits=(12, 3), compute='_compute_amounts', store=True)
    chargeable_loss_tons = fields.Float(digits=(12, 3), compute='_compute_amounts', store=True)
    penalty_rate_per_ton = fields.Monetary(currency_field='currency_id')
    total_loss_amount = fields.Monetary(compute='_compute_amounts', store=True, currency_field='currency_id')
    root_cause = fields.Text()
    customer_claim_reference = fields.Char()
    driver_responsibility = fields.Selection([('none', 'None'), ('partial', 'Partial'), ('full', 'Full')], default='none')
    driver_deduction_amount = fields.Monetary(currency_field='currency_id')
    notes = fields.Text()

    @api.depends('loading_net_weight', 'discharge_net_weight')
    def _compute_weight_difference(self):
        for c in self:
            c.weight_difference = c.loading_net_weight - c.discharge_net_weight

    @api.depends('loading_net_weight', 'loss_quantity_tons', 'tolerance_percent', 'penalty_rate_per_ton')
    def _compute_amounts(self):
        for c in self:
            c.allowed_tolerance_tons = round(c.loading_net_weight * c.tolerance_percent / 100.0, 3)
            c.chargeable_loss_tons = max(0.0, round(c.loss_quantity_tons - c.allowed_tolerance_tons, 3))
            c.total_loss_amount = round(c.chargeable_loss_tons * c.penalty_rate_per_ton, 2)

    @api.constrains('loss_quantity_tons', 'penalty_rate_per_ton', 'loading_net_weight')
    def _check_bounds(self):
        for c in self:
            if c.loss_quantity_tons <= 0:
                raise ValidationError(_('Loss quantity must be greater than zero.'))
            if c.loading_net_weight and c.loss_quantity_tons > c.loading_net_weight:
                raise ValidationError(_('Loss quantity cannot exceed the loading net weight.'))
            if c.penalty_rate_per_ton < 0:
                raise ValidationError(_('Penalty rate cannot be negative.'))

    @api.onchange('trip_id')
    def _onchange_trip(self):
        t = self.trip_id
        if t:
            self.loading_net_weight = t.loading_net_weight
            self.discharge_net_weight = t.discharge_net_weight
            self.cargo_description = t.cargo_description
            self.loss_quantity_tons = max(0.0, t.loading_net_weight - t.discharge_net_weight)
            if t.contract_id:
                self.tolerance_percent = t.contract_id.weight_tolerance_percent

    def action_investigate(self): self.write({'state': 'investigation'})
    def action_settle(self): self.write({'state': 'settled'})
    def action_cancel(self): self.write({'state': 'cancelled'})
    def action_draft(self): self.write({'state': 'draft'})


class TruckiBreakdownReport(models.Model):
    _name = 'trucki.breakdown.report'
    _description = 'Breakdown Report'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'trucki.breakdown.report'
    _order = 'breakdown_datetime desc'

    state = fields.Selection([('open', 'Open'), ('acknowledged', 'Acknowledged'), ('converted', 'Converted'),
                              ('resolved', 'Resolved'), ('cancelled', 'Cancelled')], default='open', tracking=True)
    asset_type = fields.Selection([('vehicle', 'Vehicle'), ('trailer', 'Trailer')], required=True, default='vehicle')
    vehicle_id = fields.Many2one('fleet.vehicle')
    trailer_id = fields.Many2one('trucki.trailer')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    breakdown_datetime = fields.Datetime(default=fields.Datetime.now, required=True)
    location = fields.Char()
    severity = fields.Selection([('minor', 'Minor'), ('major', 'Major'), ('critical', 'Critical')], default='minor')
    towing_required = fields.Boolean()
    driver_id = fields.Many2one('trucki.driver', string='Reported by Driver')
    trip_id = fields.Many2one('trucki.trip')
    odometer_reading = fields.Float()
    contact_phone = fields.Char()
    description = fields.Text()
    photo_ids = fields.Many2many('ir.attachment', string='Photos')

    def action_acknowledge(self): self.write({'state': 'acknowledged'})
    def action_resolve(self): self.write({'state': 'resolved'})
    def action_cancel(self): self.write({'state': 'cancelled'})

    def action_log_service(self):
        """Phase-1 bridge to Odoo Fleet: create a service log for the vehicle."""
        self.ensure_one()
        if not self.vehicle_id:
            raise UserError(_('Only vehicle breakdowns can be converted to a Fleet service log.'))
        service_type = self.env['fleet.service.type'].search([], limit=1)
        self.env['fleet.vehicle.log.services'].create({
            'vehicle_id': self.vehicle_id.id, 'service_type_id': service_type.id,
            'description': '%s - %s' % (self.name, self.description or ''),
            'date': fields.Date.context_today(self),
        })
        self.state = 'converted'
        if self.vehicle_id.availability_status != 'suspended':
            self.vehicle_id.availability_status = 'in_maintenance'


class TruckiDocumentTracker(models.Model):
    _name = 'trucki.document.tracker'
    _description = 'Document Tracker'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'trucki.document.tracker'
    _order = 'expiry_date'

    document_type = fields.Selection(
        [('istimara', 'Istimara (Registration)'), ('insurance', 'Insurance'), ('fahas', 'Fahas (Inspection)'),
         ('operating_card', 'Operating Card (TGA)'), ('driver_license', 'Driver License'), ('iqama', 'Iqama'),
         ('medical', 'Medical Fitness'), ('hazmat', 'Hazmat Certificate'), ('other', 'Other')], required=True)
    reference_type = fields.Selection([('vehicle', 'Vehicle'), ('trailer', 'Trailer'), ('driver', 'Driver')],
                                      required=True, default='vehicle')
    vehicle_id = fields.Many2one('fleet.vehicle')
    trailer_id = fields.Many2one('trucki.trailer')
    driver_id = fields.Many2one('trucki.driver')
    reference_display = fields.Char(compute='_compute_reference_display', store=True)
    status = fields.Selection([('valid', 'Valid'), ('expiring', 'Expiring Soon'), ('expired', 'Expired')],
                              compute='_compute_status', store=True, tracking=True)
    alert_days_before = fields.Integer(default=30)
    document_number = fields.Char()
    issue_date = fields.Date()
    expiry_date = fields.Date(required=True, tracking=True)
    days_to_expiry = fields.Integer(compute='_compute_status', store=True)
    attachment_ids = fields.Many2many('ir.attachment', string='Attachments')
    renewal_notes = fields.Text()

    @api.depends('reference_type', 'vehicle_id', 'trailer_id', 'driver_id')
    def _compute_reference_display(self):
        for d in self:
            rec = {'vehicle': d.vehicle_id, 'trailer': d.trailer_id, 'driver': d.driver_id}[d.reference_type]
            d.reference_display = rec.display_name if rec else False

    @api.depends('expiry_date', 'alert_days_before')
    def _compute_status(self):
        today = fields.Date.context_today(self)
        for d in self:
            if not d.expiry_date:
                d.status, d.days_to_expiry = 'valid', 0
                continue
            d.days_to_expiry = (d.expiry_date - today).days
            if d.days_to_expiry <= 0:
                d.status = 'expired'
            elif d.days_to_expiry <= (d.alert_days_before or 30):
                d.status = 'expiring'
            else:
                d.status = 'valid'

    @api.model
    def cron_check_document_expiry(self):
        docs = self.search([('status', '!=', 'expired')])
        before = {d.id: d.status for d in docs}
        # days_to_expiry depends on today, so force a recompute
        docs._compute_status()
        for d in docs:
            if d.status != before[d.id] and d.status == 'expired':
                if d.reference_type == 'vehicle' and d.vehicle_id:
                    d.vehicle_id.availability_status = 'suspended'
                d.message_post(body=_('EXPIRED: %(type)s for %(ref)s', type=dict(self._fields['document_type'].selection)[d.document_type], ref=d.reference_display))
                d.activity_schedule('mail.mail_activity_data_todo', summary=_('Renew expired document'),
                                    user_id=(d.vehicle_id.manager_id.id or self.env.ref('base.user_admin').id))

    @api.model
    def cron_check_maintenance_km(self):
        threshold = int(self.env['ir.config_parameter'].sudo().get_param('trucki.pm_alert_km_threshold', 500))
        vehicles = self.env['fleet.vehicle'].search([('is_head_vehicle', '=', True), ('next_service_km', '>', 0),
                                                     ('availability_status', '!=', 'in_maintenance')])
        for v in vehicles:
            remaining = v.next_service_km - v.odometer
            if remaining > threshold:
                continue
            summary = _('Service due')
            if v.activity_ids.filtered(lambda a: a.summary == summary):
                continue
            note = (_('OVERDUE: %(v)s is %(km)s KM past service due!', v=v.display_name, km=abs(remaining))
                    if remaining <= 0 else _('%(v)s is due for service in %(km)s KM', v=v.display_name, km=remaining))
            v.activity_schedule('mail.mail_activity_data_todo', summary=summary, note=note,
                                user_id=v.manager_id.id or self.env.ref('base.user_admin').id)


class TruckiTire(models.Model):
    _name = 'trucki.tire'
    _description = 'Tire'
    _inherit = ['mail.thread']
    _rec_name = 'serial_number'

    serial_number = fields.Char(required=True)
    brand = fields.Char()
    model_name = fields.Char(string='Model')
    size = fields.Char()
    tire_type = fields.Selection([('new', 'New'), ('retread', 'Retread')], default='new')
    retread_count = fields.Integer()
    status = fields.Selection([('in_stock', 'In Stock'), ('installed', 'Installed'),
                               ('retread', 'Sent for Retread'), ('scrapped', 'Scrapped')],
                              default='in_stock', tracking=True)
    purchase_date = fields.Date()
    currency_id = fields.Many2one('res.currency', default=lambda s: s.env.company.currency_id)
    purchase_cost = fields.Monetary(currency_field='currency_id')
    expected_life_km = fields.Float()
    total_km = fields.Float(readonly=True)
    cost_per_km = fields.Monetary(compute='_compute_cost_per_km', store=True, currency_field='currency_id')
    current_vehicle_id = fields.Many2one('fleet.vehicle', readonly=True)
    current_position = fields.Selection(TIRE_POSITIONS, readonly=True)
    km_at_installation = fields.Float(readonly=True)
    log_ids = fields.One2many('trucki.tire.log', 'tire_id')
    notes = fields.Text()

    _serial_unique = models.Constraint('unique(serial_number)', 'Tire serial number must be unique.')

    @api.depends('purchase_cost', 'total_km')
    def _compute_cost_per_km(self):
        for t in self:
            t.cost_per_km = t.purchase_cost / t.total_km if t.total_km else 0.0


class TruckiTireLog(models.Model):
    _name = 'trucki.tire.log'
    _description = 'Tire Assignment Log'
    _inherit = ['trucki.sequenced.mixin']
    _sequence_code = 'trucki.tire.log'
    _order = 'action_date desc, id desc'

    tire_id = fields.Many2one('trucki.tire', required=True, ondelete='cascade')
    action = fields.Selection([('install', 'Install'), ('remove', 'Remove'), ('rotate', 'Rotate'),
                               ('retread', 'Send to Retread'), ('scrap', 'Scrap')], required=True)
    vehicle_id = fields.Many2one('fleet.vehicle')
    position = fields.Selection(TIRE_POSITIONS)
    action_date = fields.Date(default=fields.Date.context_today, required=True)
    odometer_at_action = fields.Float()
    km_on_tire = fields.Float(readonly=True)
    reason = fields.Selection([('new', 'New Install'), ('rotation', 'Rotation'), ('wear', 'Wear'), ('damage', 'Damage'),
                               ('blowout', 'Blowout'), ('retread_return', 'Retread Return'),
                               ('scheduled', 'Scheduled Replacement')])
    remarks = fields.Char()
    applied = fields.Boolean(readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        logs = super().create(vals_list)
        for log in logs:
            log._apply()
        return logs

    def _apply(self):
        self.ensure_one()
        tire = self.tire_id
        if self.action in ('install', 'rotate'):
            if not self.vehicle_id or not self.position:
                raise ValidationError(_('Vehicle and position are required to install or rotate a tire.'))
            if self.action == 'install' and tire.status == 'installed':
                raise ValidationError(_('Tire %s is already installed. Remove it first.', tire.serial_number))
            clash = self.env['trucki.tire'].search([('current_vehicle_id', '=', self.vehicle_id.id),
                                                    ('current_position', '=', self.position),
                                                    ('id', '!=', tire.id)], limit=1)
            if clash:
                raise ValidationError(_('Position %(pos)s on %(veh)s is occupied by tire %(t)s.',
                                        pos=self.position, veh=self.vehicle_id.display_name, t=clash.serial_number))
            vals = {'status': 'installed', 'current_vehicle_id': self.vehicle_id.id, 'current_position': self.position}
            if self.action == 'install':
                vals['km_at_installation'] = self.odometer_at_action
            tire.write(vals)
        else:
            if tire.status == 'installed' and self.odometer_at_action and tire.km_at_installation:
                km = max(0.0, self.odometer_at_action - tire.km_at_installation)
                self.km_on_tire = km
                tire.total_km += km
            status = {'remove': 'in_stock', 'retread': 'retread', 'scrap': 'scrapped'}[self.action]
            vals = {'status': status, 'current_vehicle_id': False, 'current_position': False, 'km_at_installation': 0}
            if self.action == 'retread':
                vals['retread_count'] = tire.retread_count + 1
                vals['tire_type'] = 'retread'
            tire.write(vals)
        self.applied = True
