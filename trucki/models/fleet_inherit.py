from odoo import api, fields, models


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    vehicle_class = fields.Selection(
        [('head', 'Truck Head'), ('dyna', 'Dyna'), ('bus', 'Bus'), ('car', 'Car'), ('bike', 'Bike')],
        string='Vehicle Class')
    is_head_vehicle = fields.Boolean(string='Head Vehicle', tracking=True)
    axle_config = fields.Char(string='Axle Configuration')
    current_trailer_id = fields.Many2one('trucki.trailer', string='Current Trailer', readonly=True, copy=False)
    availability_status = fields.Selection(
        [('available', 'Available'), ('dispatched', 'Dispatched'), ('in_maintenance', 'In Maintenance'),
         ('suspended', 'Suspended')], default='available', tracking=True, string='Availability')
    next_service_km = fields.Float(string='Next Service (KM)')
    max_load_tons = fields.Float()
    tare_weight = fields.Float()
    gvw = fields.Float(string='GVW (tons)', compute='_compute_gvw', store=True)
    trip_ids = fields.One2many('trucki.trip', 'truck_id')
    trip_count = fields.Integer(compute='_compute_trip_count')
    fuel_log_count = fields.Integer(compute='_compute_trip_count')

    @api.depends('tare_weight', 'max_load_tons')
    def _compute_gvw(self):
        for v in self:
            v.gvw = v.tare_weight + v.max_load_tons

    def _compute_trip_count(self):
        trips = self.env['trucki.trip']._read_group([('truck_id', 'in', self.ids)], ['truck_id'], ['__count'])
        fuels = self.env['trucki.fuel.log']._read_group([('vehicle_id', 'in', self.ids)], ['vehicle_id'], ['__count'])
        t = {v.id: c for v, c in trips}
        f = {v.id: c for v, c in fuels}
        for v in self:
            v.trip_count = t.get(v.id, 0)
            v.fuel_log_count = f.get(v.id, 0)

    def action_view_trucki_trips(self):
        return {'type': 'ir.actions.act_window', 'name': 'Trips', 'res_model': 'trucki.trip',
                'view_mode': 'list,form', 'domain': [('truck_id', '=', self.id)]}

    def action_view_trucki_fuel(self):
        return {'type': 'ir.actions.act_window', 'name': 'Fuel Logs', 'res_model': 'trucki.fuel.log',
                'view_mode': 'list,form', 'domain': [('vehicle_id', '=', self.id)]}
