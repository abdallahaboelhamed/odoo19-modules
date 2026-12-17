from datetime import datetime, time

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class SequencedMixin(models.AbstractModel):
    _name = 'ew.sequenced.mixin'
    _description = 'Electrical Works numbered document'
    _sequence_code = None

    name = fields.Char(string='Reference', default='New', copy=False, readonly=True, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New' and self._sequence_code:
                vals['name'] = self.env['ir.sequence'].next_by_code(self._sequence_code) or 'New'
        return super().create(vals_list)


class GuardMixin(models.AbstractModel):
    """Fields that only the module's own actions may set (never a direct edit or RPC)."""
    _name = 'ew.guard.mixin'
    _description = 'Electrical Works protected fields'
    _protected_fields = ()

    def _guard(self, vals):
        if self.env.su:
            return
        touched = [f for f in self._protected_fields
                   if f in vals or 'default_%s' % f in self.env.context]
        if touched:
            raise AccessError(_('These fields are set by the system and cannot be edited: %s',
                                ', '.join(self._fields[f]._description_string(self.env) for f in touched)))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._guard(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._guard(vals)
        return super().write(vals)


class EmployeeLinkMixin(models.AbstractModel):
    """Odoo only lets HR users write a many2many to employees. Store it with sudo
    once the normal access rights on the document itself have been checked."""
    _name = 'ew.employee.link.mixin'
    _description = 'Electrical Works employee links'
    _employee_m2m = ()

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(vals) for vals in vals_list]
        links = [{f: vals.pop(f) for f in self._employee_m2m if f in vals} for vals in vals_list]
        records = super().create(vals_list)
        for record, vals in zip(records, links):
            if vals:
                record.check_access('write')
                super(EmployeeLinkMixin, record.sudo()).write(vals)
        return records

    def write(self, vals):
        links = {f: vals[f] for f in self._employee_m2m if f in vals}
        res = super().write({k: v for k, v in vals.items() if k not in links})
        if links:
            self.check_access('write')
            super(EmployeeLinkMixin, self.sudo()).write(links)
        return res


def user_tz(env):
    return pytz.timezone(env.user.tz or env.context.get('tz') or 'Asia/Riyadh')


def local_date(env, value):
    """The calendar day (user's timezone) a stored UTC datetime falls on."""
    if not value:
        return fields.Date.context_today(env['res.users'].with_context(tz=str(user_tz(env))))
    return pytz.utc.localize(value).astimezone(user_tz(env)).date()


def day_bounds(env, from_date, to_date):
    """UTC datetimes covering the local days from_date .. to_date inclusive."""
    tz = user_tz(env)
    return tuple(tz.localize(datetime.combine(d, t)).astimezone(pytz.utc).replace(tzinfo=None)
                 for d, t in ((from_date, time.min), (to_date, time.max)))
