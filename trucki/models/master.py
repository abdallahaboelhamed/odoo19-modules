from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError

TRAILER_TYPES = [
    ('bulker', 'Bulker'), ('tanker', 'Tanker'), ('flatbed', 'Flatbed'),
    ('lowbed', 'Lowbed'), ('reefer', 'Reefer'), ('container', 'Container'),
    ('flip_bed', 'Flip Bed'), ('curtain_side', 'Curtain Side'), ('hopper', 'Hopper'),
]
RATE_BASIS = [('per_trip', 'Per Trip'), ('per_ton', 'Per Ton'), ('per_km', 'Per KM'), ('per_cbm', 'Per CBM')]
PRICING_METHODS = [('free', 'Free'), ('contract', 'Contract'), ('price_list', 'Price List')]
REGIONS = [('central', 'Central'), ('western', 'Western'), ('eastern', 'Eastern'),
           ('southern', 'Southern'), ('northern', 'Northern')]
TIRE_POSITIONS = [(p, p) for p in (
    'Steer-L', 'Steer-R', 'Drive-L1', 'Drive-L2', 'Drive-R1', 'Drive-R2', 'Drive-L3', 'Drive-L4',
    'Drive-R3', 'Drive-R4', 'Trailer-L1', 'Trailer-L2', 'Trailer-R1', 'Trailer-R2', 'Trailer-L3',
    'Trailer-L4', 'Trailer-R3', 'Trailer-R4', 'Trailer-L5', 'Trailer-L6', 'Trailer-R5', 'Trailer-R6', 'Spare')]


class SequencedMixin(models.AbstractModel):
    _name = 'trucki.sequenced.mixin'
    _description = 'Trucki auto-numbered document'
    _sequence_code = None

    name = fields.Char(string='Reference', default='New', copy=False, readonly=True, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New' and self._sequence_code:
                vals['name'] = self.env['ir.sequence'].next_by_code(self._sequence_code) or 'New'
        return super().create(vals_list)


class TruckiDriver(models.Model):
    _name = 'trucki.driver'
    _description = 'Driver'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Full Name', required=True, tracking=True)
    active = fields.Boolean(default=True)
    partner_id = fields.Many2one('res.partner', string='Contact')
    mobile = fields.Char()
    license_no = fields.Char(string='License Number')
    license_expiry = fields.Date()
    iqama_no = fields.Char(string='Iqama / ID Number')
    iqama_expiry = fields.Date()
    availability_status = fields.Selection(
        [('available', 'Available'), ('on_trip', 'On Trip'), ('on_leave', 'On Leave'), ('suspended', 'Suspended')],
        default='available', tracking=True)
    primary_vehicle_id = fields.Many2one('fleet.vehicle', string='Primary Vehicle')
    is_logistic = fields.Boolean(string='Logistic Driver')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    trip_count = fields.Integer(compute='_compute_trip_count')
    documentation_status = fields.Selection(
        [('valid', 'Valid'), ('expiring', 'Expiring Soon'), ('expired', 'Expired')],
        compute='_compute_documentation_status', store=True)
    notes = fields.Text()

    @api.depends('license_expiry', 'iqama_expiry')
    def _compute_documentation_status(self):
        today = fields.Date.context_today(self)
        days = int(self.env['ir.config_parameter'].sudo().get_param('trucki.document_expiry_alert_days', 30))
        for d in self:
            dates = [x for x in (d.license_expiry, d.iqama_expiry) if x]
            if not dates:
                d.documentation_status = 'valid'
                continue
            first = min(dates)
            delta = (first - today).days
            d.documentation_status = 'expired' if delta <= 0 else ('expiring' if delta <= days else 'valid')

    def _compute_trip_count(self):
        data = self.env['trucki.trip']._read_group([('driver_id', 'in', self.ids)], ['driver_id'], ['__count'])
        counts = {d.id: c for d, c in data}
        for d in self:
            d.trip_count = counts.get(d.id, 0)

    def action_view_trips(self):
        return {'type': 'ir.actions.act_window', 'name': _('Trips'), 'res_model': 'trucki.trip',
                'view_mode': 'list,form', 'domain': [('driver_id', '=', self.id)]}


class TruckiRoute(models.Model):
    _name = 'trucki.route'
    _description = 'Route'
    _inherit = ['trucki.sequenced.mixin']
    _sequence_code = 'trucki.route'
    _rec_name = 'route_name'
    _order = 'route_name'

    route_name = fields.Char(required=True)
    active = fields.Boolean(string='Active', default=True)
    origin = fields.Char(required=True)
    origin_region = fields.Selection(REGIONS)
    destination = fields.Char(required=True)
    destination_region = fields.Selection(REGIONS)
    distance_km = fields.Float(string='Distance (KM)', required=True)
    estimated_hours = fields.Float()
    return_distance_km = fields.Float(string='Return Distance (KM)')
    return_estimated_hours = fields.Float()
    road_type = fields.Selection(
        [('highway', 'Highway'), ('mixed', 'Mixed'), ('urban', 'Urban'), ('desert', 'Desert Track')],
        default='highway')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    toll_charges = fields.Monetary(currency_field='currency_id')
    hazmat_restricted = fields.Boolean()
    weight_limit_tons = fields.Float()
    seasonal_restriction = fields.Char()
    origin_location_url = fields.Char(string='Origin Map URL')
    origin_address = fields.Char()
    notes = fields.Text()

    @api.depends('route_name', 'origin', 'destination')
    def _compute_display_name(self):
        for r in self:
            r.display_name = r.route_name or r.name

    @api.constrains('distance_km')
    def _check_distance(self):
        for r in self:
            if r.distance_km < 0:
                raise ValidationError(_('Distance cannot be negative.'))


class TruckiDischargeCustomer(models.Model):
    _name = 'trucki.discharge.customer'
    _description = 'Discharge Customer (delivery point)'
    _inherit = ['trucki.sequenced.mixin']
    _sequence_code = 'trucki.discharge.customer'
    _rec_name = 'discharge_customer_name'

    discharge_customer_name = fields.Char(required=True)
    route_id = fields.Many2one('trucki.route', string='Route')
    distance_km = fields.Float()
    contact_name = fields.Char()
    contact_number = fields.Char()
    location_url = fields.Char(string='Map URL')
    latitude = fields.Float(digits=(10, 6))
    longitude = fields.Float(digits=(10, 6))
    address = fields.Text()

    @api.onchange('route_id')
    def _onchange_route(self):
        if self.route_id:
            self.distance_km = self.route_id.distance_km


class TruckiTrailer(models.Model):
    _name = 'trucki.trailer'
    _description = 'Trailer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'license_plate'
    _order = 'license_plate'

    license_plate = fields.Char(required=True, tracking=True)
    active = fields.Boolean(default=True)
    make = fields.Char()
    model_name = fields.Char(string='Model')
    trailer_type = fields.Selection(TRAILER_TYPES)
    status = fields.Selection(
        [('free', 'Free'), ('attached', 'Attached'), ('in_maintenance', 'In Maintenance'),
         ('in_inspection', 'In Inspection'), ('suspended', 'Suspended'), ('out_of_service', 'Out of Service')],
        default='free', tracking=True)
    year_of_manufacture = fields.Integer()
    image = fields.Image()
    current_truck_head_id = fields.Many2one('fleet.vehicle', string='Current Truck Head', readonly=True, copy=False)
    attached_since = fields.Datetime(readonly=True, copy=False)
    max_load_tons = fields.Float()
    tare_weight = fields.Float()
    gvw = fields.Float(string='GVW (tons)', compute='_compute_gvw', store=True)
    max_volume_cbm = fields.Float()
    tire_count = fields.Integer()
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    ownership_type = fields.Selection(
        [('owned', 'Company Owned'), ('financial_lease', 'Financial Lease'),
         ('operating_lease', 'Operating Lease'), ('subcontracted', 'Subcontracted')], default='owned')
    subcontractor_id = fields.Many2one('res.partner', string='Subcontractor')
    istimara_no = fields.Char(string='Istimara No')
    istimara_expiry = fields.Date()
    fahas_expiry = fields.Date()
    operating_card_no = fields.Char()
    operating_card_expiry = fields.Date()
    hazmat_certified = fields.Boolean()
    insurance_company = fields.Char()
    policy_no = fields.Char()
    insurance_start_date = fields.Date()
    insurance_end_date = fields.Date()
    next_service_date = fields.Date()
    current_km = fields.Float()
    total_trips = fields.Integer(compute='_compute_stats')
    total_km = fields.Float(compute='_compute_stats')
    total_revenue = fields.Monetary(compute='_compute_stats', currency_field='currency_id')
    notes = fields.Text()

    _license_plate_unique = models.Constraint('unique(license_plate)', 'This trailer plate already exists.')

    @api.depends('tare_weight', 'max_load_tons')
    def _compute_gvw(self):
        for t in self:
            t.gvw = t.tare_weight + t.max_load_tons

    def _compute_stats(self):
        data = self.env['trucki.trip']._read_group(
            [('trailer_id', 'in', self.ids), ('state', '=', 'completed')], ['trailer_id'],
            ['__count', 'actual_distance_km:sum', 'total_revenue:sum'])
        res = {t.id: (c, km, rev) for t, c, km, rev in data}
        for t in self:
            t.total_trips, t.total_km, t.total_revenue = res.get(t.id, (0, 0.0, 0.0))


class TruckiHeadTrailerAttach(models.Model):
    _name = 'trucki.head.trailer.attach'
    _description = 'Head / Trailer Attach Transaction'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread']
    _sequence_code = 'trucki.head.trailer.attach'
    _order = 'transaction_datetime desc, id desc'

    action = fields.Selection([('attach', 'Attach'), ('detach', 'Detach'), ('swap', 'Swap')],
                              required=True, default='attach')
    state = fields.Selection([('draft', 'Draft'), ('done', 'Done'), ('cancel', 'Cancelled')],
                             default='draft', tracking=True, copy=False)
    transaction_datetime = fields.Datetime(default=fields.Datetime.now, required=True)
    location = fields.Char()
    remarks = fields.Text()
    truck_head_id = fields.Many2one('fleet.vehicle', string='Truck Head', required=True,
                                    domain=[('is_head_vehicle', '=', True)])
    trailer_id = fields.Many2one('trucki.trailer', required=True)
    trailer_type = fields.Selection(related='trailer_id.trailer_type')
    previous_trailer_id = fields.Many2one('trucki.trailer', readonly=True, copy=False)
    previous_truck_head_id = fields.Many2one('fleet.vehicle', readonly=True, copy=False)
    truck_head_odometer = fields.Float()

    def _capture_previous(self):
        for r in self:
            r.previous_trailer_id = r.truck_head_id.current_trailer_id
            r.previous_truck_head_id = r.trailer_id.current_truck_head_id

    def _validate_availability(self):
        for r in self:
            if not r.truck_head_id.is_head_vehicle:
                raise UserError(_('%s is not flagged as a Head Vehicle.', r.truck_head_id.display_name))
            head_current = r.truck_head_id.current_trailer_id
            st = r.trailer_id.status
            if r.action == 'attach':
                if st != 'free':
                    raise UserError(_('Trailer %s is not Free. Detach it first or pick a free trailer.', r.trailer_id.license_plate))
                if head_current:
                    raise UserError(_('Truck head %(h)s already has trailer %(t)s attached. Use Swap or detach first.',
                                      h=r.truck_head_id.display_name, t=head_current.license_plate))
            elif r.action == 'detach':
                if st != 'attached':
                    raise UserError(_('Trailer %s is not currently attached.', r.trailer_id.license_plate))
                if r.trailer_id.current_truck_head_id != r.truck_head_id:
                    raise UserError(_('Trailer %(t)s is attached to %(h)s, not to this truck head.',
                                      t=r.trailer_id.license_plate, h=r.trailer_id.current_truck_head_id.display_name))
            elif r.action == 'swap':
                if st != 'free':
                    raise UserError(_('New trailer %s is not Free.', r.trailer_id.license_plate))
                if not head_current:
                    raise UserError(_('Truck head %s has no trailer to swap. Use Attach instead.', r.truck_head_id.display_name))

    @staticmethod
    def _do_attach(head, trailer, ts):
        trailer.write({'current_truck_head_id': head.id, 'attached_since': ts, 'status': 'attached'})
        head.current_trailer_id = trailer.id

    @staticmethod
    def _do_detach(head, trailer):
        trailer.write({'current_truck_head_id': False, 'attached_since': False, 'status': 'free'})
        head.current_trailer_id = False

    def action_confirm(self):
        for r in self.filtered(lambda x: x.state == 'draft'):
            r._validate_availability()
            r._capture_previous()
            if r.action == 'attach':
                self._do_attach(r.truck_head_id, r.trailer_id, r.transaction_datetime)
            elif r.action == 'detach':
                self._do_detach(r.truck_head_id, r.trailer_id)
            else:
                self._do_detach(r.truck_head_id, r.previous_trailer_id)
                self._do_attach(r.truck_head_id, r.trailer_id, r.transaction_datetime)
            r.state = 'done'

    def action_cancel(self):
        for r in self.filtered(lambda x: x.state == 'done'):
            if r.action == 'attach':
                self._do_detach(r.truck_head_id, r.trailer_id)
            elif r.action == 'detach':
                self._do_attach(r.truck_head_id, r.trailer_id, fields.Datetime.now())
            else:
                self._do_detach(r.truck_head_id, r.trailer_id)
                if r.previous_trailer_id:
                    self._do_attach(r.truck_head_id, r.previous_trailer_id, fields.Datetime.now())
            r.state = 'cancel'

    def action_draft(self):
        self.filtered(lambda x: x.state == 'cancel').write({'state': 'draft'})


class TruckiPriceList(models.Model):
    _name = 'trucki.price.list'
    _description = 'Transport Price List'
    _inherit = ['mail.thread']
    _rec_name = 'price_list_name'

    price_list_name = fields.Char(required=True)
    partner_id = fields.Many2one('res.partner', string='Customer')
    effective_from = fields.Date()
    effective_to = fields.Date()
    currency_id = fields.Many2one('res.currency', default=lambda s: s.env.company.currency_id)
    line_ids = fields.One2many('trucki.price.list.line', 'price_list_id', string='Routes', copy=True)
    notes = fields.Text()
    active = fields.Boolean(default=True)

    def get_rate(self, route, trailer_type=None):
        self.ensure_one()
        return _find_rate(self.line_ids, route, trailer_type, self.env)


class TruckiPriceListLine(models.Model):
    _name = 'trucki.price.list.line'
    _description = 'Price List Route'

    price_list_id = fields.Many2one('trucki.price.list', required=True, ondelete='cascade')
    route_id = fields.Many2one('trucki.route', required=True)
    trailer_type = fields.Selection(TRAILER_TYPES)
    rate_basis = fields.Selection(RATE_BASIS, required=True, default='per_trip')
    currency_id = fields.Many2one(related='price_list_id.currency_id')
    rate = fields.Monetary(currency_field='currency_id')
    minimum_charge = fields.Monetary(currency_field='currency_id')
    minimum_tons = fields.Float()


class TruckiContract(models.Model):
    _name = 'trucki.contract'
    _description = 'Customer Contract'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'trucki.contract'
    _order = 'start_date desc, id desc'

    company_id = fields.Many2one('res.company', default=lambda s: s.env.company, required=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    partner_id = fields.Many2one('res.partner', string='Customer', required=True, tracking=True)
    contract_type = fields.Selection(
        [('annual', 'Annual'), ('bi_annual', 'Bi-Annual'), ('quarterly', 'Quarterly'),
         ('monthly', 'Monthly'), ('project', 'Project-Based')])
    state = fields.Selection([('draft', 'Draft'), ('active', 'Active'), ('expired', 'Expired'),
                              ('terminated', 'Terminated')], default='draft', tracking=True, copy=False)
    start_date = fields.Date(required=True, tracking=True)
    end_date = fields.Date(required=True, tracking=True)
    invoicing_cycle = fields.Selection(
        [('weekly', 'Weekly'), ('bi_weekly', 'Bi-Weekly'), ('monthly', 'Monthly'), ('per_trip', 'Per Trip')],
        default='monthly')
    payment_term_id = fields.Many2one('account.payment.term')
    minimum_monthly_trips = fields.Integer()
    minimum_monthly_revenue = fields.Monetary(currency_field='currency_id')
    route_ids = fields.One2many('trucki.contract.route', 'contract_id', string='Contract Routes', copy=True)
    # Bonus / fuel economics (used by driver compensation in later phases)
    bonus_rate_per_1000km = fields.Monetary(currency_field='currency_id')
    bonus_distance_basis = fields.Selection([('one_way', 'One Way'), ('round_trip', 'Round Trip')])
    fuel_price_per_liter = fields.Monetary(currency_field='currency_id')
    fuel_efficiency_lp100km = fields.Float()
    # Weighbridge
    weighbridge_required = fields.Boolean()
    payable_weight_basis = fields.Selection(
        [('loading', 'Loading Weight'), ('discharge', 'Discharge Weight'),
         ('min_both', 'Minimum of Both'), ('avg_both', 'Average of Both')])
    weight_tolerance_percent = fields.Float()
    demurrage_free_hours = fields.Float()
    demurrage_rate_per_hour = fields.Monetary(currency_field='currency_id')
    fuel_surcharge_enabled = fields.Boolean()
    fuel_surcharge_base_price = fields.Monetary(currency_field='currency_id')
    auto_renewal = fields.Boolean()
    terms = fields.Html()
    trip_count = fields.Integer(compute='_compute_trip_count')

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for c in self:
            if c.start_date and c.end_date and c.end_date < c.start_date:
                raise ValidationError(_('End date must be after start date.'))

    @api.constrains('route_ids')
    def _check_route_unique(self):
        route_only = self.env['ir.config_parameter'].sudo().get_param('trucki.price_by_route_only') == 'True'
        if not route_only:
            return
        for c in self:
            routes = c.route_ids.route_id.ids
            if len(routes) != len(set(routes)):
                raise ValidationError(_('With "Price Contracts By Route Only" enabled, each route may appear only once per contract.'))

    def _compute_trip_count(self):
        data = self.env['trucki.trip']._read_group([('contract_id', 'in', self.ids)], ['contract_id'], ['__count'])
        counts = {c.id: n for c, n in data}
        for c in self:
            c.trip_count = counts.get(c.id, 0)

    def action_activate(self):
        self.write({'state': 'active'})

    def action_terminate(self):
        self.write({'state': 'terminated'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_view_trips(self):
        return {'type': 'ir.actions.act_window', 'name': _('Trips'), 'res_model': 'trucki.trip',
                'view_mode': 'list,form', 'domain': [('contract_id', '=', self.id)]}

    @api.model
    def get_active_contract(self, partner, date=None):
        date = date or fields.Date.context_today(self)
        return self.search([('partner_id', '=', partner.id), ('state', '=', 'active'),
                            ('start_date', '<=', date), ('end_date', '>=', date)], limit=1)

    def get_rate(self, route, trailer_type=None):
        self.ensure_one()
        return _find_rate(self.route_ids, route, trailer_type, self.env)

    @api.model
    def cron_expire_contracts(self):
        today = fields.Date.context_today(self)
        self.search([('state', '=', 'active'), ('end_date', '<', today)]).write({'state': 'expired'})


class TruckiContractRoute(models.Model):
    _name = 'trucki.contract.route'
    _description = 'Contract Route'

    contract_id = fields.Many2one('trucki.contract', required=True, ondelete='cascade')
    currency_id = fields.Many2one(related='contract_id.currency_id')
    route_id = fields.Many2one('trucki.route', required=True)
    trailer_type = fields.Selection(TRAILER_TYPES)
    rate_basis = fields.Selection(RATE_BASIS, required=True, default='per_trip')
    rate = fields.Monetary(currency_field='currency_id')
    minimum_charge = fields.Monetary(currency_field='currency_id')
    minimum_tons = fields.Float()
    distance_km = fields.Float(related='route_id.distance_km')


def _find_rate(lines, route, trailer_type, env):
    """Shared rate lookup for contracts and price lists.

    Route-only mode (setting): match on route only. Otherwise exact
    (route, trailer_type), falling back to a line with no trailer type ("Any")."""
    empty = {'found': False, 'rate_basis': False, 'rate': 0.0, 'minimum_charge': 0.0, 'minimum_tons': 0.0}
    if not route:
        return empty
    route_only = env['ir.config_parameter'].sudo().get_param('trucki.price_by_route_only') == 'True'
    cands = lines.filtered(lambda l: l.route_id == route)
    if not route_only:
        exact = cands.filtered(lambda l: trailer_type and l.trailer_type == trailer_type)
        cands = exact or cands.filtered(lambda l: not l.trailer_type)
    line = cands[:1]
    if not line:
        return empty
    return {'found': True, 'rate_basis': line.rate_basis, 'rate': line.rate,
            'minimum_charge': line.minimum_charge, 'minimum_tons': line.minimum_tons}
