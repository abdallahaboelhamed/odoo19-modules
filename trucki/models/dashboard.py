from collections import defaultdict
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models

ACTIVE = ('dispatched', 'loading', 'in_transit', 'unloading')


class TruckiDashboard(models.AbstractModel):
    _name = 'trucki.dashboard'
    _description = 'Trucki Dashboard data provider'

    @api.model
    def get_filter_options(self):
        return {
            'trucks': self.env['fleet.vehicle'].search_read([('is_head_vehicle', '=', True)], ['display_name']),
            'drivers': self.env['trucki.driver'].search_read([], ['name']),
            'customers': self.env['res.partner'].search_read(
                [('id', 'in', self.env['trucki.trip'].search([]).partner_id.ids)], ['display_name']),
        }

    @api.model
    def get_data(self, date_from=None, date_to=None, truck_id=False, driver_id=False, partner_id=False):
        today = fields.Date.context_today(self)
        date_to = fields.Date.to_date(date_to) if date_to else today
        date_from = fields.Date.to_date(date_from) if date_from else date_to.replace(day=1)
        Trip = self.env['trucki.trip']
        base = [('state', '!=', 'cancelled'), ('state', '!=', 'draft')]
        if truck_id:
            base.append(('truck_id', '=', truck_id))
        if driver_id:
            base.append(('driver_id', '=', driver_id))
        if partner_id:
            base.append(('partner_id', '=', partner_id))
        period = base + [('trip_date', '>=', date_from), ('trip_date', '<=', date_to)]
        trips = Trip.search(period)

        revenue = sum(trips.mapped('total_revenue'))
        cost = sum(trips.mapped('total_cost'))
        fuel_logs = self.env['trucki.fuel.log'].search([
            ('state', '=', 'confirmed'), ('fueling_date', '>=', date_from), ('fueling_date', '<=', date_to)]
            + ([('vehicle_id', '=', truck_id)] if truck_id else []))
        liters = sum(fuel_logs.mapped('liters'))
        km = sum(trips.mapped('actual_distance_km')) or sum(trips.mapped('distance_km'))
        kpis = {
            'active_trucks': len(trips.truck_id),
            'trips': len(trips),
            'completed': len(trips.filtered(lambda t: t.state == 'completed')),
            'in_progress': Trip.search_count([('state', 'in', ACTIVE)] + ([('truck_id', '=', truck_id)] if truck_id else [])),
            'revenue': revenue,
            'cost': cost,
            'net_profit': revenue - cost,
            'margin_pct': round((revenue - cost) / revenue * 100, 1) if revenue else 0.0,
            'tons': round(sum(trips.mapped('payable_weight')), 1),
            'distance_km': round(km, 0),
            'fuel_liters': round(liters, 0),
            'fuel_cost': sum(fuel_logs.mapped('total_cost')),
            'km_per_liter': round(km / liters, 2) if liters else 0.0,
            'avg_rev_per_trip': round(revenue / len(trips), 2) if trips else 0.0,
        }

        # Invoiceable: completed but unbilled
        unbilled = Trip.search([('state', '=', 'completed'), ('billing_status', '=', 'unbilled')])
        billing = {k: sum(Trip.search([('billing_status', '=', k), ('state', '=', 'completed')]).mapped('total_revenue'))
                   for k in ('unbilled', 'prepared', 'invoiced', 'paid')}

        # 12-month trend
        start = (date_to.replace(day=1) - relativedelta(months=11))
        grp = Trip._read_group(base + [('trip_date', '>=', start), ('trip_date', '<=', date_to)],
                               ['trip_date:month'], ['total_revenue:sum', 'total_cost:sum'])
        by_month = {d.strftime('%Y-%m'): (r, c) for d, r, c in grp}
        months = [(start + relativedelta(months=i)).strftime('%Y-%m') for i in range(12)]
        trend = {'labels': months,
                 'revenue': [by_month.get(m, (0, 0))[0] for m in months],
                 'cost': [by_month.get(m, (0, 0))[1] for m in months]}

        # Per truck
        per_truck = defaultdict(lambda: {'trips': 0, 'revenue': 0.0, 'cost': 0.0, 'km': 0.0, 'tons': 0.0})
        for t in trips:
            k = t.truck_id.id or 0
            row = per_truck[k]
            row['name'] = t.truck_id.display_name or '—'
            row['trips'] += 1
            row['revenue'] += t.total_revenue
            row['cost'] += t.total_cost
            row['km'] += t.actual_distance_km or t.distance_km
            row['tons'] += t.payable_weight
        fuel_by_truck = defaultdict(float)
        for l in fuel_logs:
            fuel_by_truck[l.vehicle_id.id] += l.liters
        rows = []
        for k, r in per_truck.items():
            r['id'] = k
            r['profit'] = r['revenue'] - r['cost']
            r['margin_pct'] = round(r['profit'] / r['revenue'] * 100, 1) if r['revenue'] else 0.0
            r['km_per_liter'] = round(r['km'] / fuel_by_truck[k], 2) if fuel_by_truck.get(k) else 0.0
            rows.append(r)
        rows.sort(key=lambda r: r['profit'], reverse=True)

        # Per customer
        per_cust = defaultdict(lambda: {'trips': 0, 'revenue': 0.0})
        for t in trips:
            c = per_cust[t.partner_id.display_name]
            c['trips'] += 1
            c['revenue'] += t.total_revenue
        customers = sorted(({'name': k, **v} for k, v in per_cust.items()), key=lambda c: -c['revenue'])[:8]

        # Utilization
        Veh = self.env['fleet.vehicle']
        util = [{'status': label, 'count': Veh.search_count([('is_head_vehicle', '=', True), ('availability_status', '=', key)])}
                for key, label in Veh._fields['availability_status'].selection]

        # Risk & compliance
        Doc = self.env['trucki.document.tracker']
        horizon = today + relativedelta(days=30)
        risk = [
            {'key': 'docs_expired', 'label': _('Expired documents'), 'count': Doc.search_count([('expiry_date', '<=', today)]), 'level': 'danger', 'model': 'trucki.document.tracker', 'domain': [('status', '=', 'expired')]},
            {'key': 'docs_expiring', 'label': _('Documents expiring ≤ 30d'), 'count': Doc.search_count([('expiry_date', '>', today), ('expiry_date', '<=', horizon)]), 'level': 'warning', 'model': 'trucki.document.tracker', 'domain': [('status', '=', 'expiring')]},
            {'key': 'contracts', 'label': _('Contracts ending ≤ 30d'), 'count': self.env['trucki.contract'].search_count([('state', '=', 'active'), ('end_date', '<=', horizon)]), 'level': 'warning', 'model': 'trucki.contract', 'domain': [('state', '=', 'active'), ('end_date', '<=', horizon)]},
            {'key': 'drivers_docs', 'label': _('Drivers with expired papers'), 'count': self.env['trucki.driver'].search_count([('documentation_status', '=', 'expired')]), 'level': 'danger', 'model': 'trucki.driver', 'domain': [('documentation_status', '=', 'expired')]},
            {'key': 'unbilled', 'label': _('Completed, not invoiced'), 'count': len(unbilled), 'level': 'info', 'model': 'trucki.trip', 'domain': [('state', '=', 'completed'), ('billing_status', '=', 'unbilled')]},
            {'key': 'claims', 'label': _('Open cargo claims'), 'count': self.env['trucki.cargo.claim'].search_count([('state', 'in', ('draft', 'investigation'))]), 'level': 'warning', 'model': 'trucki.cargo.claim', 'domain': [('state', 'in', ('draft', 'investigation'))]},
            {'key': 'breakdowns', 'label': _('Open breakdowns'), 'count': self.env['trucki.breakdown.report'].search_count([('state', 'in', ('open', 'acknowledged'))]), 'level': 'danger', 'model': 'trucki.breakdown.report', 'domain': [('state', 'in', ('open', 'acknowledged'))]},
            {'key': 'advances', 'label': _('Unsettled driver advances'), 'count': self.env['trucki.driver.advance'].search_count([('state', '=', 'paid'), ('outstanding', '>', 0)]), 'level': 'info', 'model': 'trucki.driver.advance', 'domain': [('state', '=', 'paid'), ('outstanding', '>', 0)]},
        ]
        return {
            'period': {'from': str(date_from), 'to': str(date_to)},
            'currency': self.env.company.currency_id.symbol,
            'kpis': kpis, 'billing': billing, 'trend': trend, 'trucks': rows,
            'customers': customers, 'utilization': util, 'risk': risk,
        }
