# Demo data for electrical_works. Idempotent (finds by name before creating).
# Run: sudo -u odoo19 /opt/odoo19/venv/bin/python /opt/odoo19/odoo/odoo-bin shell -c /etc/odoo19.conf -d <db> < demo_electrical.py
import base64
import io
from datetime import datetime, timedelta

from odoo import Command, fields
from PIL import Image


def log(m):
    print("[demo-elec] " + m)


def goc(model, domain, vals):
    r = env[model].with_context(active_test=False).search(domain, limit=1)
    return r or env[model].create(vals)


FAILED = []


def step(title, fn):
    try:
        with env.cr.savepoint():
            fn()
            env.flush_all()
        log("OK   " + title)
    except Exception as e:
        FAILED.append(title)
        env.invalidate_all()
        log("FAIL %s: %s" % (title, e))


def picture(colour):
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), colour).save(buf, "PNG")
    return base64.b64encode(buf.getvalue())


S = {}
env = env(context=dict(env.context, tz="Asia/Riyadh", tracking_disable=True))
TODAY = fields.Date.context_today(env['res.users'])
NOW = datetime.now().replace(microsecond=0)


def parties():
    S['customer'] = goc('res.partner', [('name', '=', 'شركة المقاول الوسيط (تجريبي)')],
                        {'name': 'شركة المقاول الوسيط (تجريبي)', 'is_company': True})
    S['supplier'] = goc('res.partner', [('name', '=', 'مؤسسة تأجير المعدات (تجريبي)')],
                        {'name': 'مؤسسة تأجير المعدات (تجريبي)', 'is_company': True, 'ew_is_hire_supplier': True,
                         'ew_license_expiry': TODAY + timedelta(days=20)})
    S['tool_supplier'] = goc('res.partner', [('name', '=', 'متجر العدد (تجريبي)')],
                             {'name': 'متجر العدد (تجريبي)', 'is_company': True})


def people():
    for key, name, wage, permit in [('ali', 'علي الزهراني (تجريبي)', 4500, 200), ('omar', 'عمر السبيعي (تجريبي)', 4000, 15),
                                    ('saad', 'سعد الدوسري (تجريبي)', 5000, 300), ('keeper', 'أمين العهدة (تجريبي)', 5500, 300)]:
        emp = env['hr.employee'].search([('name', '=', name)], limit=1)
        if not emp:
            emp = env['hr.employee'].create({'name': name, 'wage': wage,
                                             'work_permit_expiration_date': TODAY + timedelta(days=permit),
                                             'ew_license_expiry': TODAY + timedelta(days=25 if key == 'ali' else permit + 5)})
        S[key] = emp


def vehicle():
    brand = goc('fleet.vehicle.model.brand', [('name', '=', 'Toyota')], {'name': 'Toyota'})
    model = goc('fleet.vehicle.model', [('name', '=', 'Hilux'), ('brand_id', '=', brand.id)],
                {'name': 'Hilux', 'brand_id': brand.id})
    S['vehicle'] = goc('fleet.vehicle', [('license_plate', '=', 'EW-1001')],
                       {'model_id': model.id, 'license_plate': 'EW-1001',
                        'ew_istimara_expiry': TODAY + timedelta(days=10)})


def contract():
    c = env['ew.contract'].search([('title', '=', 'صيانة أعمدة الإنارة - الرياض (تجريبي)')], limit=1)
    types = env['ew.task.type']
    for i in range(1, 5):
        types |= env.ref('electrical_works.task_type_%d' % i)
    S['types'] = types
    if not c:
        start = TODAY - timedelta(days=180)
        c = env['ew.contract'].create({
            'title': 'صيانة أعمدة الإنارة - الرياض (تجريبي)', 'partner_id': S['customer'].id,
            'owner_entity': 'أمانة المنطقة', 'start_date': start, 'partner_share_percent': 20,
            'penalty_per_late_task': 50, 'state': 'active',
            'rate_ids': [Command.create({'task_type_id': t.id, 'rate': rate, 'sla_hours': 48, 'valid_from': start})
                         for t, rate in zip(types, (80, 120, 350, 220))]})
    S['contract'] = c
    env['ew.settings']._get().write({'default_contract_id': c.id, 'enable_penalties': True, 'labour_hour_rate': 30,
                                    'overhead_per_task': 10})


def team_and_account():
    S['team'] = goc('ew.team', [('name', '=', 'فرقة الشمال (تجريبي)')], {
        'name': 'فرقة الشمال (تجريبي)', 'leader_id': S['ali'].id, 'vehicle_id': S['vehicle'].id,
        'member_ids': [Command.create({'employee_id': S['omar'].id, 'from_date': TODAY - timedelta(days=120)}),
                       Command.create({'employee_id': S['ali'].id, 'from_date': TODAY - timedelta(days=120)})]})
    S['account'] = goc('ew.platform.account', [('name', '=', 'DEMO-ACC-01')], {
        'name': 'DEMO-ACC-01', 'username': 'demo.tech', 'contract_id': S['contract'].id,
        'activation_date': TODAY - timedelta(days=150)})
    goc('ew.account.assignment', [('account_id', '=', S['account'].id)], {
        'account_id': S['account'].id, 'team_id': S['team'].id, 'from_date': TODAY - timedelta(days=150)})


def tasks():
    """Six tasks: four approved (one late), one executed, one waiting in the intake."""
    riyadh = env.ref('electrical_works.city_1_1')
    orders = env['ew.work.order']
    plan = [('DEMO-1001', 0, 'حي النرجس', 1, 20), ('DEMO-1002', 1, 'حي النرجس', 2, 30),
            ('DEMO-1003', 2, 'حي الملقا', 1, 90), ('DEMO-1004', 3, 'حي الملقا', 1, 10), ('DEMO-1005', 1, 'حي العليا', 1, 12)]
    for n, (no, t, district, qty, hours) in enumerate(plan):
        order = env['ew.work.order'].search([('platform_task_no', '=', no)], limit=1)
        if not order:
            received = NOW - timedelta(days=20 - n)
            intake = env['ew.task.intake'].search([('platform_task_no', '=', no)], limit=1) or env['ew.task.intake'].create({
                'platform_task_no': no, 'task_type_id': S['types'][t].id, 'contract_id': S['contract'].id,
                'platform_account_id': S['account'].id, 'district': district, 'qty': qty, 'received_date': received,
                'team_id': S['team'].id, 'assigned_date': (received + timedelta(hours=3)).date(),
                'feeder_id': env['ew.feeder']._find_or_create('F-%d' % (101 + n % 2)).id})
            order = intake.work_order_id or intake._make_work_order()
            order.write({'city_id': riyadh.id, 'vehicle_id': S['vehicle'].id, 'started_at': received + timedelta(hours=hours - 3),
                         'completed_at': received + timedelta(hours=hours), 'before_photo': picture('gray'),
                         'after_photo': picture('green'), 'state': 'executed'})
            if no != 'DEMO-1005':
                order.action_approve()
        orders |= order
    S['orders'] = orders
    goc('ew.task.intake', [('platform_task_no', '=', 'DEMO-1006')], {
        'platform_task_no': 'DEMO-1006', 'task_type_id': S['types'][0].id, 'district': 'حي الياسمين',
        'platform_account_id': S['account'].id})


def materials():
    if not env['ew.material.issue'].search([('technician_id', '=', S['ali'].id)], limit=1):
        env['ew.material.issue'].create({'technician_id': S['ali'].id, 'issue_date': TODAY - timedelta(days=19), 'line_ids': [
            Command.create({'name': 'كشاف LED 150 واط', 'qty': 2, 'rate': 95, 'work_order_id': S['orders'][2].id}),
            Command.create({'name': 'كيبل 3×2.5', 'qty': 20, 'rate': 4, 'returned_qty': 5})]})


def statement():
    st = env['ew.statement'].search([('contract_id', '=', S['contract'].id)], limit=1)
    if not st:
        st = env['ew.statement'].create({'contract_id': S['contract'].id, 'from_date': TODAY - timedelta(days=45),
                                         'to_date': TODAY})
        st._mark_stage('photos', when=NOW - timedelta(minutes=40))
        st._mark_stage('review', when=NOW - timedelta(minutes=30))
        st._mark_stage('upload', when=NOW - timedelta(minutes=20), file=base64.b64encode(b'demo'), filename='statement.txt')
        st._mark_stage('approval', when=NOW - timedelta(minutes=10), approver='مشرف العميل')
        st.action_submit()
    S['statement'] = st


def incentive_and_clearance():
    start, end = TODAY - timedelta(days=45), TODAY
    if not env['ew.incentive'].search([('contract_id', '=', S['contract'].id)], limit=1):
        inc = env['ew.incentive'].create({'from_date': start, 'to_date': end, 'contract_id': S['contract'].id,
                                          'per_task_rate': 25, 'min_tasks': 1})
        inc.action_calculate()


def tools():
    store = goc('ew.tool.store', [('name', '=', 'مستودع الرياض (تجريبي)')],
                {'name': 'مستودع الرياض (تجريبي)', 'keeper_id': S['keeper'].id, 'region': 'الرياض'})
    Move = env['ew.tool.movement']
    if Move.search([('store_id', '=', store.id)], limit=1):
        return
    P = lambda code: env.ref('electrical_works.product_%s' % code)
    buy = Move.create({'movement_type': 'purchase', 'store_id': store.id, 'supplier_id': S['tool_supplier'].id,
                       'posting_date': TODAY - timedelta(days=30), 'line_ids': [
                           Command.create({'product_id': P('et_001').id, 'qty': 5, 'rate': 60}),
                           Command.create({'product_id': P('et_012').id, 'qty': 3, 'rate': 150})]})
    buy.action_confirm()
    give = Move.create({'movement_type': 'handover', 'store_id': store.id, 'posting_date': TODAY - timedelta(days=25),
                        'worker_ids': [Command.set([S['ali'].id, S['omar'].id])],
                        'line_ids': [Command.create({'product_id': P('et_001').id, 'qty': 1})]})
    give.action_confirm()
    back = Move.create({'movement_type': 'return', 'store_id': store.id, 'worker_id': S['omar'].id,
                        'line_ids': [Command.create({'product_id': P('et_001').id, 'qty': 1})]})
    back.action_confirm()


def hire():
    agreement = env['ew.hire.agreement'].search([('supplier_id', '=', S['supplier'].id)], limit=1)
    if not agreement:
        agreement = env['ew.hire.agreement'].create({
            'supplier_id': S['supplier'].id, 'start_date': TODAY - timedelta(days=90), 'contract_type': 'ajeer',
            'ajeer_contract_no': 'AJ-DEMO-1', 'ajeer_expiry': TODAY + timedelta(days=60), 'rate_ids': [
                Command.create({'resource_type': 'equipment', 'description': 'رافعة سلة', 'uom': 'hour', 'rate': 120,
                                'min_hours': 4, 'valid_from': TODAY - timedelta(days=90)}),
                Command.create({'resource_type': 'labour', 'description': 'عامل', 'uom': 'day', 'rate': 200,
                                'valid_from': TODAY - timedelta(days=90)})]})
        agreement.action_activate()
    if not env['ew.hire.request'].search([('agreement_id', '=', agreement.id)], limit=1):
        req = env['ew.hire.request'].create({
            'supplier_id': S['supplier'].id, 'agreement_id': agreement.id, 'needed_from': TODAY,
            'reason': 'تغيير كشافات على ارتفاع', 'line_ids': [Command.create(
                {'resource_type': 'equipment', 'description': 'رافعة سلة', 'uom': 'hour', 'qty': 1, 'expected_units': 8})]})
        req.action_submit()
        req.action_approve()
    sheet = env['ew.hire.day.sheet'].search([('agreement_id', '=', agreement.id)], limit=1)
    if not sheet:
        sheet = env['ew.hire.day.sheet'].create({
            'supplier_id': S['supplier'].id, 'agreement_id': agreement.id, 'supervisor_id': S['saad'].id,
            'sheet_date': TODAY - timedelta(days=18), 'client_approved': True, 'line_ids': [Command.create(
                {'resource_type': 'equipment', 'description': 'رافعة سلة', 'uom': 'hour', 'hours': 3})],
            'task_ids': [Command.create({'work_order_id': S['orders'][2].id, 'hours': 2}),
                         Command.create({'work_order_id': S['orders'][3].id, 'hours': 1})]})
        sheet.action_approve()
    if not env['ew.hire.reconciliation'].search([('supplier_id', '=', S['supplier'].id)], limit=1):
        rec = env['ew.hire.reconciliation'].create({
            'supplier_id': S['supplier'].id, 'from_date': TODAY - timedelta(days=30), 'to_date': TODAY,
            'invoice_no': 'SUP-DEMO-77', 'invoice_amount': 600})
        rec.action_load_sheets()
        rec.line_ids.write({'invoiced_amount': 600})


for t, f in [("Parties", parties), ("Technicians", people), ("Vehicle", vehicle), ("Contract and rates", contract),
             ("Team and platform account", team_and_account), ("Task intake and work orders", tasks),
             ("Material issue", materials), ("Work statement", statement), ("Incentive", incentive_and_clearance),
             ("Tool custody", tools), ("Hire", hire)]:
    step(t, f)


def clearance():
    start, end = TODAY - timedelta(days=45), TODAY
    for key in ('ali', 'omar'):
        if not env['ew.clearance'].search([('technician_id', '=', S[key].id)], limit=1):
            env['ew.clearance'].create({'technician_id': S[key].id, 'from_date': start, 'to_date': end})


step("Monthly clearances", clearance)
env.cr.commit()
log("done" if not FAILED else "done with failures: %s" % ", ".join(FAILED))
