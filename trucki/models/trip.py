from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

from .master import RATE_BASIS, PRICING_METHODS, TRAILER_TYPES

TRIP_STATES = [
    ('draft', 'Draft'), ('pending_pricing', 'Pending Pricing'), ('dispatched', 'Dispatched'),
    ('loading', 'Loading'), ('in_transit', 'In Transit'), ('unloading', 'Unloading'),
    ('delivered', 'Delivered'), ('completed', 'Completed'), ('cancelled', 'Cancelled'),
]
TRANSITIONS = {
    'dispatched': ['loading', 'cancelled'],
    'loading': ['in_transit'],
    'in_transit': ['unloading', 'delivered'],
    'unloading': ['delivered'],
    'delivered': ['completed'],
}
# state -> timeline field stamped on entry
STAGE_FIELD = {'loading': 'loading_start', 'in_transit': 'loading_end', 'unloading': 'unloading_start',
               'delivered': 'unloading_end', 'completed': 'completion_time'}


class TruckiTripOrder(models.Model):
    _name = 'trucki.trip.order'
    _description = 'Trip Order'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'trucki.trip.order'
    _order = 'order_date desc, id desc'

    partner_id = fields.Many2one('res.partner', string='Customer', required=True, tracking=True)
    order_date = fields.Date(default=fields.Date.context_today, required=True)
    required_date = fields.Date()
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed'), ('dispatched', 'Dispatched'),
                              ('completed', 'Completed'), ('cancelled', 'Cancelled')],
                             default='draft', tracking=True, copy=False)
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company, required=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    route_id = fields.Many2one('trucki.route', required=True)
    distance_km = fields.Float(related='route_id.distance_km')
    trailer_type_required = fields.Selection(TRAILER_TYPES)
    number_of_trips = fields.Integer(default=1)
    is_round_trip = fields.Boolean()
    return_partner_id = fields.Many2one('res.partner', string='Return Customer')
    return_route_id = fields.Many2one('trucki.route')
    return_pricing_method = fields.Selection(PRICING_METHODS, default='free')
    return_rate_basis = fields.Selection(RATE_BASIS)
    return_agreed_rate = fields.Monetary(currency_field='currency_id')
    cargo_description = fields.Text()
    estimated_weight_tons = fields.Float()
    is_hazmat = fields.Boolean()
    requires_escort = fields.Boolean()
    temperature_required = fields.Float()
    pricing_method = fields.Selection(PRICING_METHODS, default='free')
    contract_id = fields.Many2one('trucki.contract')
    price_list_id = fields.Many2one('trucki.price.list')
    rate_basis = fields.Selection(RATE_BASIS)
    agreed_rate = fields.Monetary(currency_field='currency_id')
    special_instructions = fields.Text()
    trip_ids = fields.One2many('trucki.trip', 'trip_order_id')
    trip_count = fields.Integer(compute='_compute_trip_count')

    @api.depends('trip_ids')
    def _compute_trip_count(self):
        for o in self:
            o.trip_count = len(o.trip_ids)

    @api.onchange('partner_id')
    def _onchange_partner(self):
        if self.partner_id:
            c = self.env['trucki.contract'].get_active_contract(self.partner_id, self.order_date)
            if c:
                self.contract_id = c
                self.pricing_method = 'contract'

    @api.onchange('contract_id', 'price_list_id', 'route_id', 'pricing_method', 'trailer_type_required')
    def _onchange_rate(self):
        src = self.contract_id if self.pricing_method == 'contract' else (
            self.price_list_id if self.pricing_method == 'price_list' else False)
        if src and self.route_id:
            res = src.get_rate(self.route_id, self.trailer_type_required)
            if res['found']:
                self.rate_basis, self.agreed_rate = res['rate_basis'], res['rate']

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_create_trip(self):
        self.ensure_one()
        trip = self.env['trucki.trip'].create(self._prepare_trip_vals())
        return {'type': 'ir.actions.act_window', 'res_model': 'trucki.trip', 'res_id': trip.id, 'view_mode': 'form'}

    def _prepare_trip_vals(self):
        self.ensure_one()
        return {
            'trip_order_id': self.id, 'partner_id': self.partner_id.id, 'route_id': self.route_id.id,
            'company_id': self.company_id.id, 'cargo_description': self.cargo_description,
            'is_hazmat': self.is_hazmat, 'pricing_method': self.pricing_method,
            'contract_id': self.contract_id.id, 'price_list_id': self.price_list_id.id,
            'rate_basis': self.rate_basis, 'rate': self.agreed_rate,
        }

    def action_view_trips(self):
        return {'type': 'ir.actions.act_window', 'name': _('Trips'), 'res_model': 'trucki.trip',
                'view_mode': 'list,form', 'domain': [('trip_order_id', '=', self.id)]}


class TruckiTrip(models.Model):
    _name = 'trucki.trip'
    _description = 'Trip'
    _inherit = ['trucki.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'trucki.trip'
    _order = 'trip_date desc, id desc'

    # --- header ---
    trip_order_id = fields.Many2one('trucki.trip.order', string='Trip Order', index=True)
    partner_id = fields.Many2one('res.partner', string='Customer', required=True, tracking=True)
    route_id = fields.Many2one('trucki.route', required=True, tracking=True)
    distance_km = fields.Float(related='route_id.distance_km', store=True)
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company, required=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    state = fields.Selection(TRIP_STATES, default='draft', tracking=True, copy=False, index=True)
    trip_date = fields.Date(default=fields.Date.context_today, required=True)
    discharge_customer_id = fields.Many2one('trucki.discharge.customer')
    # --- assets ---
    truck_id = fields.Many2one('fleet.vehicle', string='Truck Head', domain=[('is_head_vehicle', '=', True)], tracking=True)
    trailer_id = fields.Many2one('trucki.trailer', readonly=True, copy=False)
    trailer_type = fields.Selection(related='trailer_id.trailer_type', store=True)
    driver_id = fields.Many2one('trucki.driver', tracking=True)
    driver_mobile = fields.Char(related='driver_id.mobile')
    is_subcontracted = fields.Boolean()
    subcontractor_id = fields.Many2one('res.partner', string='Subcontractor')
    subcontractor_rate = fields.Monetary(currency_field='currency_id')
    # --- cargo ---
    cargo_description = fields.Text()
    is_hazmat = fields.Boolean()
    cargo_volume_cbm = fields.Float(string='Volume (CBM)')
    weighbridge_required = fields.Boolean()
    payable_weight_basis = fields.Selection(
        [('loading', 'Loading Weight'), ('discharge', 'Discharge Weight'),
         ('min_both', 'Minimum of Both'), ('avg_both', 'Average of Both')])
    weighbridge_log_ids = fields.One2many('trucki.weighbridge.log', 'trip_id')
    loading_net_weight = fields.Float(compute='_compute_weights', store=True)
    discharge_net_weight = fields.Float(compute='_compute_weights', store=True)
    weight_difference = fields.Float(compute='_compute_weights', store=True)
    origin_weight_tons = fields.Float(string='Origin Weight (tons)')
    destination_weight_tons = fields.Float(string='Destination Weight (tons)')
    payable_weight = fields.Float(compute='_compute_weights', store=True)
    # --- timeline ---
    dispatch_time = fields.Datetime(readonly=True, copy=False)
    arrival_at_origin = fields.Datetime()
    loading_start = fields.Datetime()
    loading_end = fields.Datetime()
    loading_number = fields.Char()
    arrival_at_destination = fields.Datetime()
    unloading_start = fields.Datetime()
    unloading_end = fields.Datetime()
    unloading_number = fields.Char()
    completion_time = fields.Datetime()
    loading_wait_hours = fields.Float(compute='_compute_times', store=True)
    unloading_wait_hours = fields.Float(compute='_compute_times', store=True)
    total_transit_hours = fields.Float(compute='_compute_times', store=True)
    total_trip_hours = fields.Float(compute='_compute_times', store=True)
    # --- pricing ---
    pricing_method = fields.Selection(PRICING_METHODS, default='free', required=True)
    contract_id = fields.Many2one('trucki.contract', string='Contract')
    price_list_id = fields.Many2one('trucki.price.list', string='Price List')
    rate_basis = fields.Selection(RATE_BASIS)
    rate = fields.Monetary(currency_field='currency_id')
    quantity = fields.Float(compute='_compute_revenue', store=True)
    base_amount = fields.Monetary(compute='_compute_revenue', store=True, currency_field='currency_id')
    demurrage_hours = fields.Float(compute='_compute_demurrage', store=True)
    demurrage_rate_per_hour = fields.Monetary(currency_field='currency_id')
    demurrage_amount = fields.Monetary(compute='_compute_demurrage', store=True, currency_field='currency_id')
    additional_charges = fields.Monetary(currency_field='currency_id')
    additional_charges_description = fields.Char()
    total_revenue = fields.Monetary(compute='_compute_revenue', store=True, currency_field='currency_id')
    # --- costs ---
    fuel_log_ids = fields.One2many('trucki.fuel.log', 'trip_id')
    expense_ids = fields.One2many('trucki.trip.expense', 'trip_id')
    advance_ids = fields.One2many('trucki.driver.advance', 'trip_id')
    claim_ids = fields.One2many('trucki.cargo.claim', 'trip_id')
    fuel_cost = fields.Monetary(compute='_compute_costs', store=True, currency_field='currency_id')
    other_expenses = fields.Monetary(compute='_compute_costs', store=True, currency_field='currency_id')
    toll_cost = fields.Monetary(currency_field='currency_id')
    driver_allowance = fields.Monetary(currency_field='currency_id')
    subcontractor_cost = fields.Monetary(compute='_compute_costs', store=True, currency_field='currency_id')
    total_cost = fields.Monetary(compute='_compute_costs', store=True, currency_field='currency_id')
    trip_margin = fields.Monetary(compute='_compute_costs', store=True, currency_field='currency_id')
    margin_percent = fields.Float(compute='_compute_costs', store=True)
    # --- distance ---
    empty_return_km = fields.Float()
    loaded_return = fields.Boolean()
    odometer_start = fields.Float()
    odometer_end = fields.Float()
    actual_distance_km = fields.Float(compute='_compute_actual_distance', store=True)
    # --- POD / billing ---
    pod_received = fields.Boolean(string='POD Received')
    pod_date = fields.Date()
    pod_attachment_ids = fields.Many2many('ir.attachment', string='POD Attachments')
    receiver_name = fields.Char()
    delivery_notes = fields.Text()
    billing_status = fields.Selection(
        [('unbilled', 'Unbilled'), ('prepared', 'Prepared'), ('invoiced', 'Invoiced'), ('paid', 'Paid')],
        default='unbilled', tracking=True, copy=False)
    invoice_id = fields.Many2one('account.move', string='Invoice', copy=False, domain=[('move_type', '=', 'out_invoice')])
    # claims
    claim_count = fields.Integer(compute='_compute_counts')
    total_claim_amount = fields.Monetary(compute='_compute_counts', currency_field='currency_id')
    fuel_log_count = fields.Integer(compute='_compute_counts')
    expense_count = fields.Integer(compute='_compute_counts')
    weighbridge_count = fields.Integer(compute='_compute_counts')

    # ---------------- computes ----------------
    @api.depends('weighbridge_log_ids.net_weight', 'weighbridge_log_ids.state', 'weighbridge_log_ids.log_type',
                 'weighbridge_required', 'payable_weight_basis', 'origin_weight_tons', 'destination_weight_tons')
    def _compute_weights(self):
        for t in self:
            def latest(kind):
                logs = t.weighbridge_log_ids.filtered(lambda l: l.state == 'confirmed' and l.log_type == kind)
                return logs.sorted('id', reverse=True)[:1].net_weight
            load, disch = latest('loading'), latest('discharge')
            t.loading_net_weight, t.discharge_net_weight = load, disch
            if t.origin_weight_tons and t.destination_weight_tons:
                t.weight_difference = t.origin_weight_tons - t.destination_weight_tons
            else:
                t.weight_difference = (load - disch) if (load and disch) else 0.0
            if t.weighbridge_required:
                basis = t.payable_weight_basis or 'loading'
                if basis == 'discharge':
                    pw = disch
                elif basis == 'min_both':
                    vals = [v for v in (load, disch) if v]
                    pw = min(vals) if vals else 0.0
                elif basis == 'avg_both':
                    pw = (load + disch) / 2.0 if (load and disch) else (load or disch)
                else:
                    pw = load
                t.payable_weight = pw
            else:
                t.payable_weight = t.origin_weight_tons

    @staticmethod
    def _hours(start, end):
        if start and end:
            return round((end - start).total_seconds() / 3600.0, 2)
        return 0.0

    @api.depends('arrival_at_origin', 'loading_start', 'loading_end', 'arrival_at_destination',
                 'unloading_start', 'dispatch_time', 'completion_time')
    def _compute_times(self):
        for t in self:
            t.loading_wait_hours = self._hours(t.arrival_at_origin, t.loading_start)
            t.unloading_wait_hours = self._hours(t.arrival_at_destination, t.unloading_start)
            t.total_transit_hours = self._hours(t.loading_end, t.arrival_at_destination)
            t.total_trip_hours = self._hours(t.dispatch_time, t.completion_time)

    @api.depends('loading_wait_hours', 'unloading_wait_hours', 'demurrage_rate_per_hour', 'contract_id')
    def _compute_demurrage(self):
        icp = self.env['ir.config_parameter'].sudo()
        default_free = float(icp.get_param('trucki.demurrage_free_hours', 4.0) or 4.0)
        default_rate = float(icp.get_param('trucki.demurrage_rate_per_hour', 0.0) or 0.0)
        for t in self:
            free = t.contract_id.demurrage_free_hours or default_free
            wait = t.loading_wait_hours + t.unloading_wait_hours
            t.demurrage_hours = max(0.0, wait - free)
            t.demurrage_amount = t.demurrage_hours * (t.demurrage_rate_per_hour or default_rate)

    @api.depends('odometer_start', 'odometer_end')
    def _compute_actual_distance(self):
        for t in self:
            t.actual_distance_km = (t.odometer_end - t.odometer_start) if (t.odometer_start and t.odometer_end) else 0.0

    @api.depends('rate', 'rate_basis', 'payable_weight', 'origin_weight_tons', 'actual_distance_km', 'distance_km',
                 'cargo_volume_cbm', 'demurrage_amount', 'additional_charges')
    def _compute_revenue(self):
        for t in self:
            basis = t.rate_basis
            if basis == 'per_trip':
                qty = 1.0
            elif basis == 'per_ton':
                qty = t.payable_weight or t.origin_weight_tons
            elif basis == 'per_km':
                qty = t.actual_distance_km or t.distance_km
            elif basis == 'per_cbm':
                qty = t.cargo_volume_cbm
            else:
                qty = 1.0
            t.quantity = qty
            t.base_amount = t.rate * qty
            t.total_revenue = t.base_amount + t.demurrage_amount + t.additional_charges

    @api.depends('fuel_log_ids.total_cost', 'fuel_log_ids.state', 'expense_ids.amount', 'expense_ids.state',
                 'toll_cost', 'driver_allowance', 'is_subcontracted', 'subcontractor_rate', 'total_revenue')
    def _compute_costs(self):
        for t in self:
            t.fuel_cost = sum(t.fuel_log_ids.filtered(lambda l: l.state == 'confirmed').mapped('total_cost'))
            t.other_expenses = sum(t.expense_ids.filtered(lambda e: e.state == 'confirmed').mapped('amount'))
            t.subcontractor_cost = t.subcontractor_rate if t.is_subcontracted else 0.0
            t.total_cost = (t.fuel_cost + t.toll_cost + t.driver_allowance
                            + t.other_expenses + t.subcontractor_cost)
            t.trip_margin = t.total_revenue - t.total_cost
            t.margin_percent = (t.trip_margin / t.total_revenue * 100.0) if t.total_revenue else 0.0

    @api.depends('claim_ids.total_loss_amount', 'claim_ids.state', 'fuel_log_ids', 'expense_ids', 'weighbridge_log_ids')
    def _compute_counts(self):
        for t in self:
            claims = t.claim_ids.filtered(lambda c: c.state != 'cancelled')
            t.claim_count = len(claims)
            t.total_claim_amount = sum(claims.mapped('total_loss_amount'))
            t.fuel_log_count = len(t.fuel_log_ids)
            t.expense_count = len(t.expense_ids)
            t.weighbridge_count = len(t.weighbridge_log_ids)

    # ---------------- onchanges ----------------
    @api.onchange('partner_id')
    def _onchange_partner(self):
        if self.partner_id and not self.contract_id:
            c = self.env['trucki.contract'].get_active_contract(self.partner_id, self.trip_date)
            if c:
                self.contract_id = c
                self.pricing_method = 'contract'

    @api.onchange('contract_id')
    def _onchange_contract(self):
        c = self.contract_id
        if c:
            self.weighbridge_required = c.weighbridge_required
            self.payable_weight_basis = c.payable_weight_basis
            if c.demurrage_rate_per_hour:
                self.demurrage_rate_per_hour = c.demurrage_rate_per_hour

    @api.onchange('truck_id')
    def _onchange_truck(self):
        if self.truck_id:
            self.trailer_id = self.truck_id.current_trailer_id
            if self.truck_id.driver_id:
                drv = self.env['trucki.driver'].search([('partner_id', '=', self.truck_id.driver_id.id)], limit=1)
                if drv and not self.driver_id:
                    self.driver_id = drv

    @api.onchange('driver_id')
    def _onchange_driver(self):
        pass

    @api.onchange('pricing_method', 'contract_id', 'price_list_id', 'route_id', 'trailer_id')
    def _onchange_fetch_rate(self):
        src = self.contract_id if self.pricing_method == 'contract' else (
            self.price_list_id if self.pricing_method == 'price_list' else False)
        if src and self.route_id:
            res = src.get_rate(self.route_id, self.trailer_id.trailer_type)
            if res['found']:
                self.rate_basis, self.rate = res['rate_basis'], res['rate']
            else:
                return {'warning': {'title': _('No rate found'),
                                    'message': _('No rate was found for this route. Enter the rate manually.')}}

    @api.onchange('route_id')
    def _onchange_route(self):
        if self.route_id:
            self.toll_cost = self.route_id.toll_charges or self.toll_cost

    # ---------------- constraints ----------------
    @api.constrains('is_subcontracted', 'subcontractor_id')
    def _check_subcontractor(self):
        for t in self:
            if t.is_subcontracted and not t.subcontractor_id:
                raise ValidationError(_('Select a subcontractor for a subcontracted trip.'))

    @api.constrains('truck_id', 'state')
    def _check_truck_double_booking(self):
        for t in self.filtered(lambda x: x.truck_id and x.state in ('dispatched', 'loading', 'in_transit', 'unloading')):
            other = self.search([('id', '!=', t.id), ('truck_id', '=', t.truck_id.id),
                                 ('state', 'in', ('dispatched', 'loading', 'in_transit', 'unloading'))], limit=1)
            if other:
                raise ValidationError(_('Truck %(truck)s is already on trip %(trip)s.',
                                        truck=t.truck_id.display_name, trip=other.name))

    # ---------------- workflow ----------------
    def _validate_trailer_attached(self):
        for t in self:
            if t.is_subcontracted or self.env.context.get('skip_trailer_validation'):
                continue
            if not t.truck_id:
                raise UserError(_('Select a truck head before dispatching.'))
            if not t.truck_id.current_trailer_id:
                raise UserError(_('Truck head %s has no trailer attached. Create a Head/Trailer Attach transaction first.',
                                  t.truck_id.display_name))
            t.trailer_id = t.truck_id.current_trailer_id

    def action_dispatch(self):
        """Equivalent of ERPNext 'Submit': locks the trip and marks truck/driver busy."""
        for t in self.filtered(lambda x: x.state in ('draft', 'pending_pricing')):
            t._validate_trailer_attached()
            if not t.rate and t.pricing_method != 'free':
                raise UserError(_('No rate set. Fetch a rate from the contract/price list or switch to Free pricing.'))
            t.write({'state': 'dispatched', 'dispatch_time': fields.Datetime.now()})
            if t.truck_id:
                t.truck_id.availability_status = 'dispatched'
            if t.driver_id:
                t.driver_id.availability_status = 'on_trip'
            if t.trip_order_id:
                t.trip_order_id.state = 'dispatched'

    def action_set_pending_pricing(self):
        self.filtered(lambda t: t.state == 'draft').write({'state': 'pending_pricing'})

    def _move_to(self, new_state):
        for t in self:
            if new_state not in TRANSITIONS.get(t.state, []):
                raise UserError(_('Cannot move trip %(name)s from %(old)s to %(new)s.',
                                  name=t.name, old=dict(TRIP_STATES)[t.state], new=dict(TRIP_STATES)[new_state]))
            if new_state == 'completed':
                t._validate_completion()
            vals = {'state': new_state}
            stage = STAGE_FIELD.get(new_state)
            if stage and not t[stage]:
                # in transit inherits loading date; delivered/completed inherit unloading date
                derived = {'in_transit': t.loading_start, 'delivered': t.unloading_start,
                           'completed': t.unloading_start}.get(new_state)
                vals[stage] = derived or fields.Datetime.now()
            t.write(vals)
            if new_state == 'completed':
                t._on_complete()
            elif new_state == 'cancelled':
                t._release_assets()

    def _validate_completion(self):
        self.ensure_one()
        if self.weighbridge_required:
            kinds = set(self.weighbridge_log_ids.filtered(lambda l: l.state == 'confirmed').mapped('log_type'))
            missing = [k.title() for k in ('loading', 'discharge') if k not in kinds]
            if missing:
                raise UserError(_('Cannot complete trip: weighbridge is required. Missing %s log(s).', ' and '.join(missing)))
        elif self.rate_basis == 'per_cbm':
            if not self.cargo_volume_cbm:
                raise UserError(_('Cannot complete trip: enter the volume (CBM).'))
        elif not (self.origin_weight_tons or self.payable_weight):
            raise UserError(_('Cannot complete trip: enter the origin weight (tons).'))

    def _release_assets(self):
        for t in self:
            if t.truck_id:
                t.truck_id.availability_status = 'available'
            if t.driver_id:
                t.driver_id.availability_status = 'available'

    def _on_complete(self):
        for t in self:
            t._release_assets()
            if t.truck_id and t.odometer_end:
                t.truck_id.odometer = max(t.truck_id.odometer, t.odometer_end)
            if t.trip_order_id:
                orders_trips = t.trip_order_id.trip_ids
                if all(x.state in ('completed', 'cancelled') for x in orders_trips) and \
                        len(orders_trips.filtered(lambda x: x.state == 'completed')) >= t.trip_order_id.number_of_trips:
                    t.trip_order_id.state = 'completed'

    def action_loading(self): self._move_to('loading')
    def action_in_transit(self): self._move_to('in_transit')
    def action_unloading(self): self._move_to('unloading')
    def action_delivered(self): self._move_to('delivered')
    def action_complete(self): self._move_to('completed')

    def action_cancel(self):
        for t in self:
            if t.state in ('draft', 'pending_pricing'):
                t.state = 'cancelled'
            else:
                t._move_to('cancelled')

    def action_reset_draft(self):
        self.filtered(lambda t: t.state == 'cancelled').write({'state': 'draft'})

    # ---------------- smart buttons ----------------
    def _act(self, name, model, field='trip_id'):
        return {'type': 'ir.actions.act_window', 'name': name, 'res_model': model, 'view_mode': 'list,form',
                'domain': [(field, '=', self.id)], 'context': {'default_trip_id': self.id}}

    def action_view_fuel(self): return self._act(_('Fuel Logs'), 'trucki.fuel.log')
    def action_view_expenses(self): return self._act(_('Trip Expenses'), 'trucki.trip.expense')
    def action_view_weighbridge(self): return self._act(_('Weighbridge Logs'), 'trucki.weighbridge.log')
    def action_view_claims(self): return self._act(_('Cargo Claims'), 'trucki.cargo.claim')
