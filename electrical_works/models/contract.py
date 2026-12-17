import base64
import re
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .task_import import read_rows

UNIT_CODES = {'EA': 'nos', 'M': 'meter', 'H': 'hour', 'M2': 'm2', 'M3': 'm3', 'KM': 'km', 'ST': 'set',
              'ASM': 'assembly', 'KIT': 'kit', '%': 'percent', 'MON': 'month', 'BTU': 'btu'}
HEADERS = {
    'item': ('item', 'رقم البند'),
    'kind': ('line type', 'نوع البند'),
    'short': ('short description', 'الوصف المختصر', 'الـوصــــف المختصر'),
    'long': ('long description', 'الوصف الكامل', 'الـوصــــف الكامل'),
    'uom': ('uom', 'الوحدة'),
    'rate': ('unit price', 'سعر الوحدة'),
}


def _text(value):
    return ' '.join(str('' if value is None else value).split())


def _number(value):
    try:
        return float(str(value or 0).replace(',', '').strip() or 0)
    except ValueError:
        return 0.0


def english_part(text):
    """The schedule's long description is English first, Arabic after."""
    text = _text(text)
    arabic = re.search(r'[؀-ۿ]', text)
    return (text[:arabic.start()] if arabic else text).strip()[:140]


def task_type_name(short):
    name = _text(short)
    for bad, good in (('<=', '≤'), ('>=', '≥'), ('<', 'أقل من '), ('>', 'أكبر من ')):
        name = name.replace(bad, good)
    return ' '.join(name.split())[:140]


def find_columns(rows):
    """Find the schedule's columns from its header rows, wherever they sit."""
    def clean(v):
        return _text(v).lower().replace('ـ', '')

    for i, row in enumerate(rows[:8]):
        cells = [clean(c) for c in row]
        if 'unit price' not in cells and 'سعر الوحدة' not in cells:
            continue
        cols = {}
        for key, names in HEADERS.items():
            for idx, cell in enumerate(cells):
                if idx not in cols.values() and cell in [clean(n) for n in names]:
                    cols[key] = idx
                    break
        first = i + 1
        # the English caption row sits under the Arabic one: skip both
        if first < len(rows) and 'unit price' in [clean(c) for c in rows[first]]:
            first += 1
        if 'short' in cols and 'rate' in cols:
            return cols, first
    return None, None


class Contract(models.Model):
    _name = 'ew.contract'
    _description = 'Operation Contract'
    _inherit = ['ew.sequenced.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'ew.contract'
    _order = 'start_date desc, id desc'
    _rec_names_search = ['name', 'title']

    title = fields.Char(string='Contract Title', required=True, tracking=True)
    partner_id = fields.Many2one('res.partner', string='Customer (Intermediary)', required=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    analytic_account_id = fields.Many2one('account.analytic.account', string='Project (Analytic)')
    owner_entity = fields.Char(string='End Client / Asset Owner')
    customer_contract_no = fields.Char(string='Customer Contract No')
    consultant = fields.Char()
    state = fields.Selection(
        [('draft', 'Draft'), ('active', 'Active'), ('expired', 'Expired'), ('ended', 'Ended'),
         ('cancelled', 'Cancelled')], string='Status', default='draft', tracking=True, copy=False)
    ended_on = fields.Date(copy=False)
    billing_cycle = fields.Selection([('monthly', 'Monthly')], default='monthly')
    start_date = fields.Date(required=True, default=fields.Date.context_today)
    end_date = fields.Date()
    regions = fields.Text(string='Regions / Areas')
    penalty_per_late_task = fields.Monetary(string='Penalty per Late Task')
    partner_share_percent = fields.Float(string='Partner Share %', tracking=True)
    our_share_percent = fields.Float(string='Our Share %', compute='_compute_our_share', store=True)
    rate_ids = fields.One2many('ew.contract.rate', 'contract_id', string='Rates', copy=True)
    notes = fields.Html()
    rates_file = fields.Binary(string='Price Schedule (Excel)', attachment=True, copy=False)
    rates_filename = fields.Char()

    @api.depends('name', 'title')
    def _compute_display_name(self):
        for r in self:
            r.display_name = '%s - %s' % (r.name, r.title) if r.title else r.name

    @api.depends('partner_share_percent')
    def _compute_our_share(self):
        for r in self:
            r.our_share_percent = 100.0 - r.partner_share_percent

    @api.constrains('partner_share_percent', 'start_date', 'end_date')
    def _check_contract(self):
        for r in self:
            if r.partner_share_percent < 0 or r.partner_share_percent >= 100:
                raise ValidationError(_('Partner Share % must be at least 0 and less than 100.'))
            if r.end_date and r.end_date < r.start_date:
                raise ValidationError(_('End Date cannot be before Start Date.'))

    def action_activate(self):
        self.write({'state': 'active'})

    def action_end(self):
        self.write({'state': 'ended', 'ended_on': fields.Date.context_today(self)})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_draft(self):
        self.write({'state': 'draft', 'ended_on': False})

    def action_import_rates(self):
        """The same import as Contract Rate Import, started from the contract itself."""
        self.ensure_one()
        if not self.rates_file:
            raise UserError(_('Attach the price schedule first.'))
        record = self.env['ew.rate.import'].create({
            'contract_id': self.id, 'rates_file': self.rates_file,
            'rates_filename': self.rates_filename})
        record.action_import()
        return {'type': 'ir.actions.act_window', 'res_model': 'ew.rate.import', 'res_id': record.id,
                'view_mode': 'form'}

    def _rate_row(self, task_type, on_date):
        """The rate that was in force on the task's own date, not today's rate."""
        if not (self and task_type):
            return self.env['ew.contract.rate']
        rows = self.rate_ids.filtered(
            lambda r: r.task_type_id == task_type and r.valid_from <= on_date
            and (not r.valid_to or r.valid_to >= on_date))
        return rows.sorted('valid_from', reverse=True)[:1]


class ContractRate(models.Model):
    _name = 'ew.contract.rate'
    _description = 'Contract Rate'
    _order = 'task_type_id, valid_from'

    contract_id = fields.Many2one('ew.contract', required=True, ondelete='cascade', index=True)
    currency_id = fields.Many2one(related='contract_id.currency_id')
    task_type_id = fields.Many2one('ew.task.type', string='Task Type', required=True, ondelete='restrict')
    task_type_en = fields.Char(related='task_type_id.name_en', string='Description (English)')
    rate = fields.Monetary(required=True)
    sla_hours = fields.Float(string='SLA (Hours)')
    valid_from = fields.Date(required=True, default=fields.Date.context_today)
    valid_to = fields.Date()

    @api.constrains('task_type_id', 'valid_from', 'valid_to', 'contract_id')
    def _check_overlap(self):
        """Two live rates for one task type would make pricing a coin toss."""
        for row in self:
            if row.valid_to and row.valid_to < row.valid_from:
                raise ValidationError(_('Valid To is before Valid From (%s).', row.task_type_id.name))
            for other in row.contract_id.rate_ids:
                if other == row or other.task_type_id != row.task_type_id:
                    continue
                if row.valid_to and other.valid_from > row.valid_to:
                    continue
                if other.valid_to and other.valid_to < row.valid_from:
                    continue
                raise ValidationError(_('Two rates price %s over the same period.', row.task_type_id.name))


class RateImport(models.Model):
    """Load a customer's price schedule into a contract. This is the only place
    task types come from: the daily task files never create them."""
    _name = 'ew.rate.import'
    _description = 'Contract Rate Import'
    _inherit = ['ew.sequenced.mixin']
    _sequence_code = 'ew.rate.import'
    _order = 'id desc'

    contract_id = fields.Many2one('ew.contract', string='Contract', required=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    rates_file = fields.Binary(string='Price Schedule (Excel)', required=True, attachment=True)
    rates_filename = fields.Char()
    valid_from = fields.Date(string='Rates Valid From')
    import_date = fields.Date(readonly=True, copy=False)
    state = fields.Selection([('draft', 'Draft'), ('imported', 'Imported'), ('failed', 'Failed')],
                             string='Status', default='draft', readonly=True, copy=False)
    created_types = fields.Integer(string='Task Types Created', readonly=True, copy=False)
    added_rates = fields.Integer(string='Rates Added', readonly=True, copy=False)
    changed_rates = fields.Integer(string='Prices Changed', readonly=True, copy=False)
    skipped = fields.Integer(readonly=True, copy=False)
    log = fields.Text(readonly=True, copy=False)

    def action_import(self):
        self.ensure_one()
        self.check_access('write')
        contract = self.contract_id
        contract.check_access('write')
        start = self.valid_from or contract.start_date
        rows = read_rows(self.env, base64.b64decode(self.rates_file), self.rates_filename)
        cols, first = find_columns(rows)
        if cols is None:
            raise UserError(_('Could not find the price columns. The file needs the headers Item, '
                              'Short Description, Long Description, UOM and Unit Price.'))
        TaskType = self.env['ew.task.type'].with_context(active_test=False)
        types = added = changed = skipped = 0
        log = []
        for line_no, row in enumerate(rows[first:], start=first + 1):
            def get(key):
                i = cols.get(key)
                return row[i] if i is not None and i < len(row) else None

            kind = _text(get('kind'))
            rate = _number(get('rate'))
            # with a line-type column only "Breakdown" lines are priced work;
            # without one, any line that carries a price is
            if (cols.get('kind') is not None and kind != 'Breakdown') or (cols.get('kind') is None and not rate):
                continue
            item_no = _text(get('item'))
            name = task_type_name(get('short'))
            if not name or not rate:
                skipped += 1
                log.append(_("Line %(line)s: '%(name)s' has no price - skipped.", line=line_no, name=name or item_no))
                continue
            task_type = TaskType.search([('name', '=', name)], limit=1)
            # two different items can carry the same short text; keep them apart
            if task_type.item_no and item_no and task_type.item_no != item_no:
                name = ('%s (%s)' % (name, item_no))[:140]
                task_type = TaskType.search([('name', '=', name)], limit=1)
            if not task_type:
                long_text = _text(get('long'))
                task_type = TaskType.create({
                    'name': name, 'unit': UNIT_CODES.get(_text(get('uom')).upper(), 'nos'),
                    'default_rate': rate, 'item_no': item_no, 'full_description': long_text,
                    'name_en': english_part(long_text)})
                types += 1
            live = contract.rate_ids.filtered(
                lambda r: r.task_type_id == task_type and (not r.valid_to or r.valid_to >= start))
            if any(abs(r.rate - rate) < 0.0001 for r in live):
                continue
            for r in live:  # a new price closes the old one the day before
                if r.valid_from >= start:
                    raise UserError(_('%s already has a different price from the same date or later. '
                                      'Choose a later "Rates Valid From".', task_type.name))
                r.valid_to = start - timedelta(days=1)
                changed += 1
            self.env['ew.contract.rate'].create({
                'contract_id': contract.id, 'task_type_id': task_type.id, 'rate': rate, 'valid_from': start})
            added += 1
        self.write({
            'created_types': types, 'added_rates': added, 'changed_rates': changed, 'skipped': skipped,
            'import_date': fields.Date.context_today(self),
            'state': 'imported' if added or types else 'failed',
            'log': '\n'.join(log) or _('No problems.')})
        return True
