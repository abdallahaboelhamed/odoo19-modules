"""Bring a day of platform tasks in from the file the supervisor exports.

The file is somebody else's format, so columns are detected rather than fixed,
and every row that could not be used is written to the log."""
import base64
import csv
import io
import re
from datetime import date, datetime, timedelta

from odoo import _, fields, models
from odoo.exceptions import UserError

from .common import user_tz

CANDIDATES = {
    'col_task_no': ['task no', 'task number', 'order no', 'request no', 'ticket', 'رقم المهمة', 'رقم الطلب',
                    'رقم البلاغ', 'رقم الأمر', 'رقم الملاحظة'],
    # "الملاحظة" is what the inspection file calls the kind of work, so it is matched last
    'col_task_type': ['task type', 'work type', 'service', 'job type', 'نوع المهمة', 'نوع العمل', 'الخدمة',
                      'نوع الطلب', 'الملاحظة'],
    'col_received': ['received', 'created', 'request date', 'date', 'تاريخ الاستلام', 'تاريخ الطلب',
                     'التاريخ', 'تاريخ الفحص'],
    'col_account': ['account', 'username', 'user name', 'user', 'الحساب', 'المستخدم', 'اسم المستخدم'],
    'col_district': ['district', 'area', 'neighbourhood', 'الحي', 'المنطقة'],
    'col_description': ['description', 'remarks', 'notes', 'detail', 'الوصف', 'ملاحظات الفحص', 'ملاحظات',
                        'البيان', 'التفاصيل'],
    'col_station': ['station', 'المحطة'],
    'col_feeder': ['feeder', 'المغذي', 'الخط'],
    'col_category': ['category', 'تصنيف الملاحظات', 'التصنيف'],
    'col_classification': ['classification', 'التصنيف الرئيسي'],
    'col_priority': ['priority', 'الأولوية'],
    'col_isolation': ['isolation', 'نقطة العزل'],
    'col_latitude': ['latitude', 'خط العرض'],
    'col_longitude': ['longitude', 'خط الطول'],
    'col_team': ['team', 'crew', 'الفرقة', 'الفريق'],
    'col_assigned': ['assigned', 'تاريخ الاسناد', 'تاريخ الإسناد'],
    'col_closed': ['closed', 'closure date', 'تاريخ الاغلاق', 'تاريخ الإغلاق'],
    'col_qty': ['meters', 'quantity', 'qty', 'عدد الأمتار', 'الكمية', 'الأمتار'],
    'col_materials': ['materials', 'المواد'],
    'col_notice': ['notice', 'رقم الاشعار', 'رقم الإشعار'],
}


def cell(value):
    if value is None or value is False:
        return ''
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def normalise(value):
    return re.sub(r'\s+', ' ', cell(value)).strip().lower()


def read_rows(env, content, filename):
    if (filename or '').lower().endswith(('.xlsx', '.xlsm')) or content[:2] == b'PK':
        from openpyxl import load_workbook
        try:
            book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception as exc:
            raise UserError(env._('The file could not be read as an Excel workbook.')) from exc
        return [list(row) for row in book.active.iter_rows(values_only=True)]
    return list(csv.reader(io.StringIO(content.decode('utf-8-sig', errors='replace'))))


def parse_date(value, swap=False):
    """The files are day/month/year."""
    if not value:
        return False
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        value = datetime(1899, 12, 30) + timedelta(days=int(value))  # Excel serial
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        if swap and value.day <= 12:
            value = value.replace(month=value.day, day=value.month)
        return value
    text = cell(value)
    match = re.match(r'^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$', text)
    try:
        if match:
            return date(int(match.group(3)), int(match.group(2)), int(match.group(1)))
        return date.fromisoformat(text[:10])
    except ValueError:
        return False


class TaskImport(models.Model):
    _name = 'ew.task.import'
    _description = 'Task Import'
    _inherit = ['ew.sequenced.mixin']
    _sequence_code = 'ew.task.import'
    _order = 'id desc'

    import_file = fields.Binary(string='Platform File (xlsx / csv)', required=True, attachment=True)
    import_filename = fields.Char()
    import_date = fields.Date(default=fields.Date.context_today, readonly=True)
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    contract_id = fields.Many2one('ew.contract', string='Contract')
    platform_account_id = fields.Many2one('ew.platform.account', string='Platform Account')
    default_source = fields.Selection([('platform', 'Platform'), ('excel', 'Excel')], string='Source',
                                      default='platform')
    swap_excel_dates = fields.Boolean(string='Excel read dates as month/day', default=True)
    col_task_no = fields.Char(string='Task No Column')
    col_task_type = fields.Char(string='Task Type Column')
    col_received = fields.Char(string='Received Date Column')
    col_account = fields.Char(string='Account Column')
    col_district = fields.Char(string='District Column')
    col_description = fields.Char(string='Description Column')
    col_station = fields.Char(string='Station Column')
    col_feeder = fields.Char(string='Feeder Column')
    col_category = fields.Char(string='Category Column')
    col_classification = fields.Char(string='Classification Column')
    col_priority = fields.Char(string='Priority Column')
    col_isolation = fields.Char(string='Isolation Point Column')
    col_latitude = fields.Char(string='Latitude Column')
    col_longitude = fields.Char(string='Longitude Column')
    col_team = fields.Char(string='Team Column')
    col_assigned = fields.Char(string='Assigned Date Column')
    col_closed = fields.Char(string='Closed Date Column')
    col_qty = fields.Char(string='Quantity (Meters) Column')
    col_materials = fields.Char(string='Materials Column')
    col_notice = fields.Char(string='Notice No Column')
    state = fields.Selection([('draft', 'Draft'), ('imported', 'Imported'), ('failed', 'Failed')],
                             string='Status', default='draft', readonly=True, copy=False)
    total_rows = fields.Integer(string='Rows in File', readonly=True, copy=False)
    created_count = fields.Integer(string='Created', readonly=True, copy=False)
    updated_count = fields.Integer(string='Updated', readonly=True, copy=False)
    skipped_count = fields.Integer(string='Skipped', readonly=True, copy=False)
    log = fields.Text(readonly=True, copy=False)

    def _resolve_columns(self, headers):
        mapping = {}
        for field, candidates in CANDIDATES.items():
            chosen = cell(self[field])
            if chosen:
                wanted = normalise(chosen)
                mapping[field] = headers.index(wanted) if wanted in headers else None
                continue
            mapping[field] = None
            # an exact header match beats a partial one
            for exact in (True, False):
                for idx, header in enumerate(headers):
                    if not header or idx in mapping.values():
                        continue
                    if any(normalise(c) == header if exact else normalise(c) in header for c in candidates):
                        mapping[field] = idx
                        break
                if mapping[field] is not None:
                    break
        return mapping

    def _resolve_task_type(self, value, unmapped=None):
        """Task types are never created from a task file: the observation is looked
        up, then matched by name; an unknown one is registered, empty, and waits."""
        raw = ' '.join(cell(value).split())
        TaskType = self.env['ew.task.type']
        if not raw:
            return TaskType
        Observation = self.env['ew.observation']
        observation = Observation.search([('name', '=', raw)], limit=1)
        if observation.task_type_id:
            return observation.task_type_id
        direct = TaskType.search([('name', '=ilike', raw.replace('\\', '\\\\').replace('%', r'\%').replace('_', r'\_'))],
                                 limit=1)
        if direct:
            return direct
        if not observation:
            Observation.create({'name': raw})
        if unmapped is not None:
            unmapped[raw] = unmapped.get(raw, 0) + 1
        return TaskType

    def _match_team(self, value):
        name = normalise(value)
        if not name:
            return self.env['ew.team']
        teams = self.env['ew.team'].search([])
        return teams.filtered(lambda t: name in (normalise(t.name), normalise(t.leader_id.name)))[:1]

    def _match_account(self, value):
        code = cell(value)
        Account = self.env['ew.platform.account']
        found = Account
        if code:
            found = Account.search([('name', '=', code)], limit=1) or Account.search([('username', '=', code)], limit=1)
        return found or self.platform_account_id

    def _top_up(self, record, value):
        """Re-importing must not duplicate or overwrite: only empty fields are filled."""
        vals = {}
        for field, key in (('district', 'col_district'), ('description', 'col_description'),
                           ('materials', 'col_materials'), ('notice_no', 'col_notice')):
            incoming = cell(value(key))
            if incoming and not record[field]:
                vals[field] = incoming
        if record._name == 'ew.task.intake' and not record.task_type_id:
            resolved = self._resolve_task_type(value('col_task_type'))
            if resolved:
                vals['task_type_id'] = resolved.id
        if vals:
            record.write(vals)
        return bool(vals)

    def _received(self, value):
        if isinstance(value, datetime):
            local = value
        else:
            day = parse_date(value)
            if not day:
                return False
            local = datetime.combine(day, datetime.min.time()) + timedelta(hours=12)
        return user_tz(self.env).localize(local).astimezone(__import__('pytz').utc).replace(tzinfo=None)

    def action_import(self):
        self.ensure_one()
        self.check_access('write')
        rows = read_rows(self.env, base64.b64decode(self.import_file), self.import_filename)
        if not rows:
            raise UserError(_('The file has no rows.'))
        head = ' '.join(normalise(c) for r in rows[:6] for c in r)
        if 'unit price' in head and ('short description' in head or 'uom' in head):
            raise UserError(_('This file is a price schedule, not a list of work. Upload it in Contract Rate Import instead.'))
        headers = [normalise(h) for h in rows[0]]
        mapping = self._resolve_columns(headers)
        if mapping.get('col_task_no') is None:
            raise UserError(_("Could not find the task number column. Set 'Task No Column' to the exact header "
                              'in your file. Headers seen: %s', ', '.join(cell(h) for h in rows[0])))
        Intake = self.env['ew.task.intake']
        Order = self.env['ew.work.order']
        created = updated = skipped = 0
        log, unmapped = [], {}
        for line_no, row in enumerate(rows[1:], start=2):
            def value(key, row=row):
                i = mapping.get(key)
                return row[i] if i is not None and i < len(row) else None

            task_no = cell(value('col_task_no'))
            if not task_no:
                skipped += 1
                continue
            try:
                with self.env.cr.savepoint():
                    existing = Order.search([('platform_task_no', '=', task_no)], limit=1) or Intake.search(
                        [('platform_task_no', '=', task_no), ('state', '!=', 'cancelled')], limit=1)
                    if existing:
                        updated += int(self._top_up(existing, value))
                        continue
                    task_type = self._resolve_task_type(value('col_task_type'), unmapped)
                    team = self._match_team(value('col_team'))
                    if cell(value('col_team')) and not team:
                        log.append(_("Row %(row)s: team '%(team)s' not found - task %(no)s created without a team.",
                                     row=line_no, team=cell(value('col_team')), no=task_no))
                    assigned = parse_date(value('col_assigned'), self.swap_excel_dates)
                    closed = parse_date(value('col_closed'), self.swap_excel_dates)
                    if assigned and closed and closed < assigned:
                        log.append(_('Row %(row)s: task %(no)s closes (%(closed)s) before it was assigned '
                                     '(%(assigned)s) - check the file.', row=line_no, no=task_no, closed=closed,
                                     assigned=assigned))
                    priority = cell(value('col_priority')).upper()
                    feeder = self.env['ew.feeder']._find_or_create(cell(value('col_feeder')))
                    Intake.create({
                        'platform_task_no': task_no,
                        'source': self.default_source,
                        'task_type_id': task_type.id,
                        'contract_id': self.contract_id.id,
                        'company_id': self.company_id.id or self.env.company.id,
                        'platform_account_id': self._match_account(value('col_account')).id,
                        'district': cell(value('col_district')) or False,
                        'description': cell(value('col_description')) or False,
                        'received_date': self._received(value('col_received') or assigned) or fields.Datetime.now(),
                        'team_id': team.id,
                        'assigned_date': assigned,
                        'completed_at': self._received(closed) if closed else False,
                        'qty': _float(value('col_qty')) or 1,
                        'materials': cell(value('col_materials')) or False,
                        'notice_no': cell(value('col_notice')) or False,
                        'station': cell(value('col_station')) or False,
                        'feeder_id': feeder.id,
                        'work_category': cell(value('col_category')) or False,
                        'main_classification': cell(value('col_classification')) or False,
                        'isolation_point': cell(value('col_isolation')) or False,
                        'latitude': cell(value('col_latitude')) or False,
                        'longitude': cell(value('col_longitude')) or False,
                        'priority': priority if priority in ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') else False,
                    })
                    created += 1
            except Exception as exc:
                skipped += 1
                log.append(_('Row %(row)s: task %(no)s failed - %(error)s', row=line_no, no=task_no, error=exc))
        if unmapped:
            log.insert(0, _('%s observation(s) have no contract task yet - fill them in Platform Observations, '
                            'then run this import again to complete those tasks:', len(unmapped)))
            log[1:1] = ['  - %s (%s)' % item for item in unmapped.items()]
        self.write({
            'total_rows': len(rows) - 1, 'created_count': created, 'updated_count': updated,
            'skipped_count': skipped, 'import_date': fields.Date.context_today(self),
            'state': 'imported' if created or updated else 'failed',
            'log': '\n'.join(log) or _('No problems.')})
        return True


def _float(value):
    try:
        return float(cell(value).replace(',', '') or 0)
    except ValueError:
        return 0.0
