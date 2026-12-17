"""Can we legally put this crew, this vehicle and this hired labour on the street?"""
from datetime import timedelta

from markupsafe import Markup, escape

from odoo import _, api, fields, models

RECENT_DAYS = 30


class Readiness(models.TransientModel):
    _name = 'ew.readiness'
    _description = 'Readiness'
    _order = 'days'

    kind = fields.Selection([('technician', 'Technician'), ('vehicle', 'Vehicle'), ('supplier', 'Supplier')])
    label = fields.Char(string='Who / What')
    what = fields.Char(string='Document')
    expiry = fields.Date()
    days = fields.Integer(string='Days Left')
    state = fields.Selection([('missing', 'Missing'), ('expired', 'Expired'), ('expiring', 'Expiring')],
                             string='Status')
    res_model = fields.Char()
    res_id = fields.Integer()

    @api.model
    def _get_items(self):
        env = self.sudo().env
        today = fields.Date.context_today(self)
        limit = today + timedelta(days=env['ew.settings']._get().readiness_window_days or 30)
        since = fields.Datetime.now() - timedelta(days=RECENT_DAYS)
        companies = self.env.companies.ids
        items = []

        def add(kind, record, label, what, expiry):
            days = (expiry - today).days if expiry else 0
            items.append({'kind': kind, 'res_model': record._name, 'res_id': record.id, 'label': label,
                          'what': what, 'expiry': expiry, 'days': days,
                          'state': 'missing' if not expiry else ('expired' if days < 0 else 'expiring')})

        # everyone on a platform account today, or given a task lately
        assigned = env['ew.account.assignment'].search([
            ('from_date', '<=', today), '|', ('to_date', '=', False), ('to_date', '>=', today),
            ('company_id', 'in', [False] + companies)])
        orders = env['ew.work.order'].search([('received_date', '>=', since), ('company_id', 'in', companies)])
        for emp in assigned.employee_id | orders.technician_id:
            iqama = emp.work_permit_expiration_date
            if not iqama or iqama <= limit:
                add('technician', emp, emp.name, _('Iqama'), iqama)
            if emp.ew_license_expiry and emp.ew_license_expiry <= limit:
                add('technician', emp, emp.name, _('Driving Licence'), emp.ew_license_expiry)

        # a blank date on a vehicle is "not tracked", not "lapsed"
        for vehicle in orders.vehicle_id:
            for field, what in (('ew_istimara_expiry', _('Registration (Istimara)')),
                                ('ew_fahas_expiry', _('Periodic Inspection (Fahas)')),
                                ('ew_operating_card_expiry', _('Operating Card')),
                                ('ew_insurance_expiry', _('Insurance'))):
                if vehicle[field] and vehicle[field] <= limit:
                    add('vehicle', vehicle, vehicle.license_plate or vehicle.display_name, what, vehicle[field])

        for agreement in env['ew.hire.agreement'].search([('state', '=', 'active'), ('company_id', 'in', companies)]):
            for day, what in ((agreement.ajeer_expiry, _('Ajeer / Subcontract Cover')),
                              (agreement.license_expiry, _('Supplier Licence')),
                              (agreement.end_date, _('Rate Agreement'))):
                if day and day <= limit:
                    add('supplier', agreement, agreement.display_name, what, day)
        for partner in env['res.partner'].search([('ew_is_hire_supplier', '=', True)]):
            for day, what in ((partner.ew_hire_cover_expiry, _('Ajeer / Subcontract Cover')),
                              (partner.ew_license_expiry, _('Supplier Licence'))):
                if day and day <= limit:
                    add('supplier', partner, partner.name, what, day)
        return sorted(items, key=lambda i: (bool(i['expiry']), i['days']))

    @api.model
    def action_open(self):
        if not self.env.user.has_group('electrical_works.group_base'):
            return False
        self.search([('create_uid', '=', self.env.uid)]).unlink()
        self.create(self._get_items())
        return {'type': 'ir.actions.act_window', 'name': _('Readiness'), 'res_model': self._name,
                'view_mode': 'list', 'domain': [('create_uid', '=', self.env.uid)]}

    @api.model
    def _cron_alert(self):
        if not self.env['ew.settings']._get().send_readiness_alert:
            return
        group = self.env.ref('electrical_works.group_manager')
        managers = self.env['res.users'].search([('all_group_ids', 'in', group.ids), ('share', '=', False)])
        for user in managers.filtered('email'):
            me = self.with_user(user).with_context(lang=user.lang, tz=user.tz)
            items = me.sudo()._get_items()
            if not items:
                continue
            rows = Markup('').join(
                Markup('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>') % (
                    i['label'], i['what'], i['expiry'] or '-',
                    me.env._('missing') if not i['expiry'] else
                    (me.env._('expired %s days ago', -i['days']) if i['days'] < 0
                     else me.env._('%s days left', i['days'])))
                for i in items)
            expired = len([i for i in items if i['state'] != 'expiring'])
            body = Markup('<p>%s</p><table border="1" cellpadding="6" style="border-collapse:collapse">%s</table>') % (
                me.env._('These papers are close to lapsing or have already lapsed:'), rows)
            self.env['mail.mail'].sudo().create({
                'subject': me.env._('Electrical Works readiness: %(expired)s expired, %(expiring)s expiring',
                                    expired=expired, expiring=len(items) - expired),
                'email_to': user.email_formatted, 'body_html': body, 'auto_delete': True})
