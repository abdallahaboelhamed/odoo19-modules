import random
from datetime import datetime, timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError

DEMO_PREFIX = 'demo_'


class TruckiDemo(models.AbstractModel):
    _name = 'trucki.demo'
    _description = 'Trucki demo data loader'

    # ------------------------------------------------------------ helpers
    @api.model
    def _reg(self, rec):
        """Remember a record as demo data so it can be removed later."""
        IMD = self.env['ir.model.data'].sudo()
        for r in rec:
            IMD.create({'module': 'trucki', 'name': '%s%s_%s' % (DEMO_PREFIX, r._name.replace('.', '_'), r.id),
                        'model': r._name, 'res_id': r.id, 'noupdate': True})
        return rec

    @api.model
    def _demo_ids(self):
        return self.env['ir.model.data'].sudo().search(
            [('module', '=', 'trucki'), ('name', '=like', DEMO_PREFIX + '%')], order='id desc')

    @api.model
    def _notify(self, msg, kind='success'):
        return {'type': 'ir.actions.client', 'tag': 'display_notification',
                'params': {'title': 'Trucki', 'message': msg, 'type': kind, 'sticky': False,
                           'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'}}}

    # ------------------------------------------------------------ remove
    @api.model
    def remove(self):
        removed = failed = 0
        for imd in self._demo_ids():
            rec = self.env[imd.model].sudo().browse(imd.res_id).exists()
            try:
                with self.env.cr.savepoint():
                    if rec:
                        if rec._name == 'fleet.vehicle':
                            # odometer logs are created by fuel/trip updates and restrict deletion
                            self.env['fleet.vehicle.odometer'].sudo().search([('vehicle_id', 'in', rec.ids)]).unlink()
                        rec.unlink()
                    imd.unlink()
                    removed += 1
            except Exception:  # still referenced by user-created data
                failed += 1
        self.env['ir.config_parameter'].sudo().set_param('trucki.demo_loaded', '')
        msg = _('Removed %s demo records.', removed)
        if failed:
            msg += ' ' + _('%s could not be removed (used by your own data).', failed)
        return self._notify(msg, 'warning' if failed else 'success')

    # ------------------------------------------------------------ load
    @api.model
    def load(self):
        if self.env['ir.config_parameter'].sudo().get_param('trucki.demo_loaded'):
            raise UserError(_('Demo data is already loaded. Use "Remove Demo Data" first to reload.'))
        self = self.with_context(tracking_disable=True, mail_notrack=True, mail_create_nolog=True,
                                 mail_create_nosubscribe=True).sudo()
        rnd = random.Random(42)
        env = self.env
        today = fields.Date.context_today(self)
        reg = self._reg

        # --- customers
        customers = reg(env['res.partner'].create([{'name': n, 'is_company': True} for n in (
            'Yamama Cement', 'Saudi Ceramics Co.', 'Al Rajhi Steel', 'Safari Sugar Refinery',
            'Najd Building Materials', 'Gulf Petrochem')]))
        subcontractor = reg(env['res.partner'].create({'name': 'Al Amal Transport (Subcontractor)', 'is_company': True}))

        # --- routes
        route_def = [
            ('Riyadh → Jeddah', 'Riyadh', 'Jeddah', 'central', 'western', 950, 11, 120),
            ('Riyadh → Dammam', 'Riyadh', 'Dammam', 'central', 'eastern', 400, 5, 60),
            ('Dammam → Jubail', 'Dammam', 'Jubail', 'eastern', 'eastern', 95, 1.5, 20),
            ('Jeddah → Makkah', 'Jeddah', 'Makkah', 'western', 'western', 80, 1.5, 0),
            ('Riyadh → Qassim', 'Riyadh', 'Buraidah', 'central', 'central', 330, 4, 40),
            ('Jubail → Riyadh', 'Jubail', 'Riyadh', 'eastern', 'central', 470, 6, 70),
            ('Yanbu → Jeddah', 'Yanbu', 'Jeddah', 'western', 'western', 330, 4, 40),
            ('Riyadh → Abha', 'Riyadh', 'Abha', 'central', 'southern', 880, 10, 110),
        ]
        routes = reg(env['trucki.route'].create([{
            'route_name': n, 'origin': o, 'destination': d, 'origin_region': ro, 'destination_region': rd,
            'distance_km': km, 'estimated_hours': h, 'return_distance_km': km, 'return_estimated_hours': h,
            'toll_charges': toll, 'road_type': 'highway'} for n, o, d, ro, rd, km, h, toll in route_def]))
        reg(env['trucki.discharge.customer'].create([
            {'discharge_customer_name': 'Jeddah Ready-Mix Plant', 'route_id': routes[0].id, 'distance_km': 950, 'contact_name': 'Faisal', 'contact_number': '0555000111'},
            {'discharge_customer_name': 'Dammam Port Yard', 'route_id': routes[1].id, 'distance_km': 400, 'contact_name': 'Khalid', 'contact_number': '0555000222'},
            {'discharge_customer_name': 'Jubail Industrial Warehouse', 'route_id': routes[2].id, 'distance_km': 95},
            {'discharge_customer_name': 'Qassim Distribution Center', 'route_id': routes[4].id, 'distance_km': 330},
        ]))

        # --- fleet
        brands = {n: reg(env['fleet.vehicle.model.brand'].create({'name': n})) for n in ('Volvo Trucks', 'Mercedes-Benz Trucks', 'Scania')}
        models_ = [reg(env['fleet.vehicle.model'].create({'name': m, 'brand_id': brands[b].id}))
                   for b, m in (('Volvo Trucks', 'FH16'), ('Mercedes-Benz Trucks', 'Actros 2645'), ('Scania', 'R450'))]
        plates = ['ABC 1234', 'DKL 5521', 'RYD 7788', 'JED 3090', 'QSM 4410', 'SHR 6602']
        trucks = reg(env['fleet.vehicle'].create([{
            'model_id': models_[i % 3].id, 'license_plate': p, 'is_head_vehicle': True, 'vehicle_class': 'head',
            'axle_config': '6x4', 'max_load_tons': 32, 'tare_weight': 9, 'next_service_km': 120000 + i * 3000,
        } for i, p in enumerate(plates)]))
        trailers = reg(env['trucki.trailer'].create([{
            'license_plate': 'TRL %d' % (7000 + i), 'trailer_type': ('bulker', 'flatbed', 'tanker', 'bulker', 'curtain_side', 'bulker', 'lowbed')[i],
            'max_load_tons': 32, 'tare_weight': 7.5, 'tire_count': 12, 'make': 'Schmitz',
            'istimara_expiry': today + timedelta(days=rnd.choice((15, 90, 200))),
        } for i in range(7)]))   # last one stays free
        for t, tr in zip(trucks, trailers):
            reg(env['trucki.head.trailer.attach'].create({'action': 'attach', 'truck_head_id': t.id, 'trailer_id': tr.id}))
        for a in env['trucki.head.trailer.attach'].search([('state', '=', 'draft')]):
            a.action_confirm()
        names = ['Ahmed Al-Qahtani', 'Mohammed Al-Harbi', 'Saleh Al-Otaibi', 'Omar Al-Ghamdi', 'Khalid Al-Zahrani', 'Yusuf Al-Shehri', 'Hassan Al-Dosari']
        drivers = reg(env['trucki.driver'].create([{
            'name': n, 'mobile': '05%08d' % rnd.randint(10000000, 99999999), 'license_no': 'L-%06d' % rnd.randint(1, 999999),
            'license_expiry': today + timedelta(days=(-12 if i == 6 else rnd.choice((20, 150, 400)))),
            'iqama_expiry': today + timedelta(days=rnd.choice((60, 300))),
            'primary_vehicle_id': trucks[i].id if i < 6 else False} for i, n in enumerate(names)]))

        # --- commercial
        def contract(partner, rows, **kw):
            c = env['trucki.contract'].create(dict(
                partner_id=partner.id, start_date=today - timedelta(days=300), end_date=today + timedelta(days=400),
                contract_type='annual', invoicing_cycle='monthly', demurrage_free_hours=4, demurrage_rate_per_hour=60,
                route_ids=[(0, 0, {'route_id': routes[i].id, 'rate_basis': b, 'rate': r}) for i, b, r in rows], **kw))
            c.action_activate()
            return reg(c)
        contracts = [
            contract(customers[0], [(0, 'per_ton', 135), (1, 'per_ton', 82), (4, 'per_ton', 70)], weighbridge_required=True, payable_weight_basis='min_both', weight_tolerance_percent=0.5),
            contract(customers[1], [(1, 'per_trip', 4200), (2, 'per_trip', 1500)], weighbridge_required=False),
            contract(customers[2], [(5, 'per_ton', 88), (2, 'per_ton', 28)], weighbridge_required=True, payable_weight_basis='loading', weight_tolerance_percent=0.3),
            contract(customers[3], [(6, 'per_ton', 62), (3, 'per_trip', 900)], weighbridge_required=True, payable_weight_basis='discharge'),
        ]
        reg(env['trucki.price.list'].create({
            'price_list_name': 'Standard Spot Rates', 'partner_id': customers[4].id,
            'effective_from': today - timedelta(days=90), 'effective_to': today + timedelta(days=270),
            'line_ids': [(0, 0, {'route_id': routes[0].id, 'rate_basis': 'per_ton', 'rate': 150}),
                         (0, 0, {'route_id': routes[7].id, 'rate_basis': 'per_trip', 'rate': 11500})]}))

        # --- trips (history)
        odo = {t.id: 40000 + rnd.randint(0, 60000) for t in trucks}
        fuel_price = 2.18
        weighbridge_cache = []
        claim_candidates = []
        completed = []
        cdefs = [(contracts[0], customers[0], (0, 1, 4)), (contracts[1], customers[1], (1, 2)),
                 (contracts[2], customers[2], (5, 2)), (contracts[3], customers[3], (6, 3))]

        def dt(d, hours):
            return datetime.combine(d, datetime.min.time()) + timedelta(hours=hours)

        n_hist = 56
        for n in range(n_hist):
            days_ago = int(180 - n * (175 / n_hist)) + rnd.randint(0, 2)
            d = today - timedelta(days=max(days_ago, 4))
            contr, cust, route_idx = rnd.choice(cdefs)
            route = routes[rnd.choice(route_idx)]
            truck = trucks[n % len(trucks)]
            drv = drivers[n % 6]
            res = contr.get_rate(route)
            tons = round(rnd.uniform(27.5, 32.0), 2)
            trip = env['trucki.trip'].create({
                'partner_id': cust.id, 'route_id': route.id, 'truck_id': truck.id, 'driver_id': drv.id,
                'trip_date': d, 'contract_id': contr.id, 'pricing_method': 'contract',
                'rate_basis': res['rate_basis'], 'rate': res['rate'], 'weighbridge_required': contr.weighbridge_required,
                'payable_weight_basis': contr.payable_weight_basis, 'demurrage_rate_per_hour': contr.demurrage_rate_per_hour,
                'origin_weight_tons': 0 if contr.weighbridge_required else tons, 'toll_cost': route.toll_charges,
                'cargo_description': rnd.choice(('Bulk cement', 'Steel coils', 'Ceramic tiles', 'Raw sugar', 'Building materials')),
                'driver_allowance': rnd.choice((0, 150, 250)),
            })
            reg(trip)
            trip.action_dispatch()
            wait_o, wait_d = rnd.choice((0.5, 1, 2, 3, 6)), rnd.choice((0.5, 1, 2, 4))
            hours = route.distance_km / 62.0
            trip.write({
                'dispatch_time': dt(d, 4), 'arrival_at_origin': dt(d, 6), 'loading_start': dt(d, 6 + wait_o),
                'loading_end': dt(d, 7 + wait_o), 'arrival_at_destination': dt(d, 7 + wait_o + hours),
                'unloading_start': dt(d, 7 + wait_o + hours + wait_d), 'unloading_end': dt(d, 8.5 + wait_o + hours + wait_d),
                'completion_time': dt(d, 9 + wait_o + hours + wait_d),
                'odometer_start': odo[truck.id], 'odometer_end': odo[truck.id] + route.distance_km * 2,
                'pod_received': True, 'pod_date': d + timedelta(days=1), 'receiver_name': 'Warehouse supervisor',
                'loading_number': 'LD-%05d' % (1000 + n), 'unloading_number': 'UL-%05d' % (2000 + n),
            })
            odo[truck.id] += route.distance_km * 2
            trip.action_loading(); trip.action_in_transit(); trip.action_unloading(); trip.action_delivered()
            if contr.weighbridge_required:
                load_net = tons
                disch_net = round(tons - rnd.choice((0, 0, 0.05, 0.12, 0.45)), 2)
                for kind, net in (('loading', load_net), ('discharge', disch_net)):
                    wb = reg(env['trucki.weighbridge.log'].create({
                        'trip_id': trip.id, 'log_type': kind, 'tare_weight': 17.5, 'gross_weight': 17.5 + net,
                        'ticket_number': 'WB%06d' % rnd.randint(1, 999999), 'weighbridge_name': 'Riyadh Scale 2' if kind == 'loading' else 'Customer Scale'}))
                    wb.action_confirm()
                if load_net - disch_net > 0.3:
                    claim_candidates.append((trip, load_net, load_net - disch_net, contr))
            liters = round(route.distance_km * 2 * rnd.uniform(0.34, 0.42), 1)
            reg(env['trucki.fuel.log'].create({
                'vehicle_id': truck.id, 'driver_id': drv.id, 'trip_id': trip.id, 'fueling_date': d,
                'liters': liters, 'price_per_liter': fuel_price, 'odometer_reading': odo[truck.id],
                'station_name': rnd.choice(('Petromin', 'Aldrees', 'Sasco')), 'fuel_card_number': 'FC-%04d' % (1000 + n % 6)})).action_confirm()
            if rnd.random() < 0.5:
                reg(env['trucki.trip.expense'].create({
                    'trip_id': trip.id, 'expense_type': rnd.choice(('meal', 'parking', 'toll', 'permit', 'cleaning')),
                    'expense_date': d, 'amount': rnd.choice((35, 60, 120, 200))})).action_confirm()
            if rnd.random() < 0.3:
                adv = reg(env['trucki.driver.advance'].create({
                    'driver_id': drv.id, 'trip_id': trip.id, 'advance_date': d, 'advance_amount': rnd.choice((500, 800, 1200)),
                    'purpose': 'Trip expenses'}))
                adv.action_pay()
                if days_ago > 30:
                    adv.write({'settled_amount': adv.advance_amount * 0.9, 'returned_amount': adv.advance_amount * 0.1, 'settlement_date': d + timedelta(days=3)})
            trip.action_complete()
            age = (today - d).days
            trip.billing_status = 'paid' if age > 75 else ('invoiced' if age > 35 else ('prepared' if age > 20 else 'unbilled'))
            completed.append(trip)

        # --- claims
        for trip, load_net, loss, contr in claim_candidates[:3]:
            claim = reg(env['trucki.cargo.claim'].create({
                'trip_id': trip.id, 'loading_net_weight': load_net, 'discharge_net_weight': load_net - loss,
                'loss_quantity_tons': round(loss, 3), 'tolerance_percent': contr.weight_tolerance_percent,
                'penalty_rate_per_ton': 650, 'claim_type': 'shortage', 'root_cause': 'Spillage during unloading',
                'driver_responsibility': 'partial', 'driver_deduction_amount': 100}))
            claim.action_investigate()

        # --- live trips (one per truck, different stages)
        stages = ['dispatched', 'loading', 'in_transit', 'unloading', 'delivered']
        for i, stage in enumerate(stages):
            contr, cust, route_idx = cdefs[i % 4]
            route = routes[route_idx[0]]
            truck = trucks[i]
            res = contr.get_rate(route)
            trip = reg(env['trucki.trip'].create({
                'partner_id': cust.id, 'route_id': route.id, 'truck_id': truck.id, 'driver_id': drivers[i].id,
                'trip_date': today, 'contract_id': contr.id, 'pricing_method': 'contract', 'rate_basis': res['rate_basis'],
                'rate': res['rate'], 'weighbridge_required': False, 'origin_weight_tons': 30, 'toll_cost': route.toll_charges,
                'odometer_start': odo[truck.id], 'cargo_description': 'Mixed cargo'}))
            trip.action_dispatch()
            step = {'loading': ['loading'], 'in_transit': ['loading', 'in_transit'], 'unloading': ['loading', 'in_transit', 'unloading'],
                    'delivered': ['loading', 'in_transit', 'unloading', 'delivered']}.get(stage, [])
            for s in step:
                getattr(trip, 'action_' + s)()
        # drafts
        for i in range(2):
            reg(env['trucki.trip'].create({'partner_id': customers[4].id, 'route_id': routes[7].id, 'trip_date': today + timedelta(days=i + 1),
                                           'pricing_method': 'free', 'rate_basis': 'per_trip', 'rate': 11000}))
        reg(env['trucki.trip.order'].create({
            'partner_id': customers[4].id, 'route_id': routes[0].id, 'number_of_trips': 6, 'pricing_method': 'free',
            'rate_basis': 'per_ton', 'agreed_rate': 150, 'required_date': today + timedelta(days=5),
            'cargo_description': 'Gypsum boards - 6 loads'})).action_confirm()
        subtrip = reg(env['trucki.trip'].create({
            'partner_id': customers[0].id, 'route_id': routes[1].id, 'trip_date': today - timedelta(days=2), 'is_subcontracted': True,
            'subcontractor_id': subcontractor.id, 'subcontractor_rate': 2600, 'pricing_method': 'free', 'rate_basis': 'per_ton',
            'rate': 85, 'origin_weight_tons': 29}))

        # --- documents
        doc_rows = [('insurance', 'vehicle', trucks[0], -5), ('istimara', 'vehicle', trucks[1], 12), ('fahas', 'vehicle', trucks[2], 25),
                    ('insurance', 'vehicle', trucks[3], 180), ('operating_card', 'vehicle', trucks[4], 9), ('istimara', 'vehicle', trucks[5], 300),
                    ('insurance', 'trailer', trailers[0], 40), ('driver_license', 'driver', drivers[6], -12), ('iqama', 'driver', drivers[2], 20),
                    ('medical', 'driver', drivers[1], 110)]
        for dtype, rtype, rec, offs in doc_rows:
            reg(env['trucki.document.tracker'].create({
                'document_type': dtype, 'reference_type': rtype, '%s_id' % rtype: rec.id,
                'document_number': 'DOC-%s' % rnd.randint(10000, 99999), 'issue_date': today + timedelta(days=offs - 365),
                'expiry_date': today + timedelta(days=offs)}))

        # --- tires
        tires = reg(env['trucki.tire'].create([{
            'serial_number': 'TR-%05d' % (500 + i), 'brand': rnd.choice(('Michelin', 'Bridgestone', 'Goodyear')), 'size': '315/80R22.5',
            'purchase_cost': 1350, 'purchase_date': today - timedelta(days=200), 'expected_life_km': 90000} for i in range(10)]))
        positions = ['Steer-L', 'Steer-R', 'Drive-L1', 'Drive-R1', 'Drive-L2', 'Drive-R2']
        for tire, pos in zip(tires[:6], positions):
            reg(env['trucki.tire.log'].create({'tire_id': tire.id, 'action': 'install', 'vehicle_id': trucks[0].id, 'position': pos,
                                               'odometer_at_action': odo[trucks[0].id] - 30000, 'reason': 'new'}))
        reg(env['trucki.tire.log'].create({'tire_id': tires[6].id, 'action': 'install', 'vehicle_id': trucks[1].id, 'position': 'Steer-L',
                                           'odometer_at_action': odo[trucks[1].id] - 52000, 'reason': 'new'}))
        reg(env['trucki.tire.log'].create({'tire_id': tires[6].id, 'action': 'remove', 'vehicle_id': trucks[1].id,
                                           'odometer_at_action': odo[trucks[1].id], 'reason': 'wear'}))

        # --- breakdowns
        reg(env['trucki.breakdown.report'].create({
            'vehicle_id': trucks[5].id, 'breakdown_datetime': datetime.now() - timedelta(days=3), 'location': 'Km 120, Riyadh–Dammam road',
            'severity': 'major', 'towing_required': True, 'description': 'Turbo failure, truck towed to workshop.', 'contact_phone': '0555123123'}))
        reg(env['trucki.breakdown.report'].create({
            'vehicle_id': trucks[2].id, 'breakdown_datetime': datetime.now() - timedelta(days=20), 'severity': 'minor',
            'description': 'Flat tire repaired on site.', 'location': 'Qassim'})).action_resolve()

        # refresh computed bits depending on the date
        env['trucki.document.tracker'].cron_check_document_expiry()
        env['ir.config_parameter'].sudo().set_param('trucki.demo_loaded', '1')
        return self._notify(_('Demo data loaded: %(t)s trips, %(tr)s trucks, %(c)s contracts and more. Open Trucki → Dashboard.',
                              t=env['trucki.trip'].search_count([]), tr=len(trucks), c=len(contracts)))
