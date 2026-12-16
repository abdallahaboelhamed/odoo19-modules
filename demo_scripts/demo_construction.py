# Demo data for the tk_construction_management module.
# Run:  odoo-bin shell -c /etc/odoo19.conf -d first1 < demo_construction.py
# Safe to run more than once: records are found by name/code before creating.
from datetime import date, timedelta

LOG = []


def log(msg):
    print("[demo-con] " + msg)
    LOG.append(msg)


def get_or_create(model, domain, vals):
    rec = env[model].search(domain, limit=1)
    return rec or env[model].create(vals)


def step(title, func):
    try:
        with env.cr.savepoint():
            res = func()
        log("OK    " + title)
        return res
    except Exception as e:  # noqa
        log("FAIL  %s -> %s: %s" % (title, type(e).__name__, str(e)[:300]))
        return None


today = date.today()
user = env.user
sa = env['res.country'].search([('code', '=', 'SA')], limit=1)
types, subs, prods, depts = {}, {}, {}, {}
site = None
projects = {}
phases = {}

# ------------------------------------------------------------ configuration


def make_config():
    for n in ('Excavation', 'Foundation', 'Structure', 'Finishing', 'MEP Works'):
        types[n] = get_or_create('job.type', [('name', '=', n)], {'name': n})
    for n in ('Earth Work', 'Concrete', 'Steel Work', 'Masonry', 'Plastering', 'Electrical', 'Plumbing'):
        subs[n] = get_or_create('job.sub.category', [('name', '=', n)], {'name': n})
    types['Foundation'].sub_category_ids = [(6, 0, [subs['Earth Work'].id, subs['Concrete'].id, subs['Steel Work'].id])]
    types['Structure'].sub_category_ids = [(6, 0, [subs['Concrete'].id, subs['Steel Work'].id, subs['Masonry'].id])]
    types['Finishing'].sub_category_ids = [(6, 0, [subs['Plastering'].id])]
    types['MEP Works'].sub_category_ids = [(6, 0, [subs['Electrical'].id, subs['Plumbing'].id])]
    for n in ('Civil Works', 'Electrical & Plumbing'):
        depts[n] = get_or_create('construction.department', [('name', '=', n)],
                                 {'name': n, 'manager_ids': [(6, 0, [user.id])], 'user_ids': [(6, 0, [user.id])]})


step('work types, sub types, departments', make_config)


def make_products():
    mats = [('Cement (50kg bag)', 18.0), ('Steel Rebar 12mm (ton)', 2900.0), ('Sand (m3)', 55.0),
            ('Red Bricks (1000 pcs)', 420.0), ('Ready Mix Concrete (m3)', 260.0)]
    equip = [('Excavator (per day)', 1800.0), ('Concrete Mixer (per day)', 350.0), ('Tower Crane (per day)', 4200.0)]
    labour = [('Mason (per hour)', 35.0), ('Electrician (per hour)', 40.0), ('Site Engineer (per hour)', 90.0)]
    over = [('Site Office Rent (month)', 2500.0), ('Safety Equipment', 1200.0)]
    for lst, flag, ptype in ((mats, 'is_material', 'consu'), (equip, 'is_equipment', 'service'),
                             (labour, 'is_labour', 'service'), (over, 'is_overhead', 'service')):
        for name, price in lst:
            vals = {'name': name, 'type': ptype, 'list_price': price, 'standard_price': price, flag: True}
            if flag == 'is_material':
                vals['is_storable'] = True
            prods[name] = get_or_create('product.product', [('name', '=', name)], vals)


step('construction products', make_products)

# ------------------------------------------------------------ site and projects


def make_site():
    global site
    site = get_or_create('tk.construction.site', [('name', '=', 'Riyadh Business Park')], {
        'name': 'Riyadh Business Park', 'start_date': today - timedelta(days=120),
        'end_date': today + timedelta(days=500), 'status': 'in_progress',
        'street': 'King Fahd Road', 'city': 'Riyadh', 'zip': '12211',
        'country_id': sa.id if sa else False, 'email': 'site@demo.example.com', 'phone': '+966 11 000 0000',
        'latitude': '24.7136', 'longitude': '46.6753',
    })
    owner = get_or_create('res.partner', [('name', '=', 'Al Noor Development Co. / شركة النور للتطوير')],
                          {'name': 'Al Noor Development Co. / شركة النور للتطوير', 'is_company': True})
    if not site.stakeholder_ids:
        site.stakeholder_ids = [(0, 0, {'stakeholder_id': owner.id, 'percentage': 100.0})]
    if not site.site_dimension_ids:
        site.site_dimension_ids = [(0, 0, {'name': 'Main plot', 'length': 120.0, 'width': 80.0})]


step('construction site', make_site)


def make_projects():
    data = [
        ('Office Tower 1', 'OT1', 'Civil Works', 'Construction'),
        ('Parking Building', 'PKB', 'Civil Works', 'Planning'),
        ('Landscape & Utilities', 'LSU', 'Electrical & Plumbing', 'draft'),
    ]
    for name, code, dept, stage in data:
        rec = env['tk.construction.project'].search([('code', '=', code)], limit=1)
        if not rec:
            rec = env['tk.construction.project'].create({
                'name': name, 'code': code, 'construction_site_id': site.id,
                'start_date': today - timedelta(days=90), 'end_date': today + timedelta(days=360),
                'responsible_id': user.id, 'user_id': user.id,
                'department_id': depts[dept].id, 'stage': stage,
                'street': site.street, 'city': site.city, 'country_id': site.country_id.id,
            })
        projects[code] = rec


step('construction projects', make_projects)

# ------------------------------------------------------------ phases (job costing)


def make_phases():
    plan = [
        ('OT1', 'Excavation', 'Excavation Works', -80, 20),
        ('OT1', 'Foundation', 'Foundation & Footings', -50, 60),
        ('OT1', 'Structure', 'Concrete Structure', 0, 180),
        ('PKB', 'Foundation', 'Parking Foundation', 10, 90),
    ]
    for code, wtype, title, start, end in plan:
        project = projects[code]
        rec = env['job.costing'].search([('title', '=', title), ('project_id', '=', project.id)], limit=1)
        if rec:
            phases[title] = rec
            continue
        vals = {
            'title': title, 'project_id': project.id, 'site_id': site.id, 'activity_id': types[wtype].id,
            'start_date': today + timedelta(days=start), 'close_date': today + timedelta(days=end),
            'responsible_id': user.id, 'user_id': user.id,
            'cost_material_ids': [
                (0, 0, {'material_id': prods['Cement (50kg bag)'].id, 'name': 'Cement', 'qty': 400, 'cost': 18.0}),
                (0, 0, {'material_id': prods['Steel Rebar 12mm (ton)'].id, 'name': 'Rebar', 'qty': 12, 'cost': 2900.0}),
                (0, 0, {'material_id': prods['Ready Mix Concrete (m3)'].id, 'name': 'Concrete', 'qty': 150,
                        'cost': 260.0}),
            ],
            'cost_equipment_ids': [
                (0, 0, {'equipment_id': prods['Excavator (per day)'].id, 'name': 'Excavator rental', 'qty': 10,
                        'cost': 1800.0}),
            ],
            'cost_labour_ids': [
                (0, 0, {'product_id': prods['Mason (per hour)'].id, 'name': 'Masons', 'hours': 320, 'cost': 35.0}),
            ],
            'cost_overhead_ids': [
                (0, 0, {'product_id': prods['Site Office Rent (month)'].id, 'name': 'Site office', 'qty': 3,
                        'cost': 2500.0}),
            ],
        }
        phases[title] = env['job.costing'].create(vals)


step('project phases (job cost sheets)', make_phases)

# ------------------------------------------------------------ work orders


def make_orders():
    plan = [
        ('Excavation Works', 'Excavate main basement', 'Excavation'),
        ('Foundation & Footings', 'Pour footing concrete - Zone A', 'Foundation'),
        ('Foundation & Footings', 'Steel fixing - Zone B', 'Foundation'),
        ('Concrete Structure', 'Ground floor columns', 'Structure'),
    ]
    for phase_title, task, wtype in plan:
        phase = phases.get(phase_title)
        if not phase:
            continue
        if env['job.order'].search([('task_name', '=', task)], limit=1):
            continue
        env['job.order'].create({
            'task_name': task, 'task_desc': 'Demo work order: ' + task,
            'job_sheet_id': phase.id, 'project_id': phase.project_id.id, 'site_id': site.id,
            'work_type_id': types[wtype].id, 'responsible_id': user.id,
            'start_date': phase.start_date, 'end_date': phase.close_date,
            'assignees_ids': [(6, 0, [user.id])],
            'material_order_ids': [
                (0, 0, {'material_id': prods['Cement (50kg bag)'].id, 'name': 'Cement', 'qty': 100, 'price': 18.0}),
                (0, 0, {'material_id': prods['Sand (m3)'].id, 'name': 'Sand', 'qty': 30, 'price': 55.0}),
            ],
        })


step('work orders', make_orders)

# ------------------------------------------------------------ material requisitions


def make_requisitions():
    for ref, phase_title in (('Cement and sand for footings', 'Foundation & Footings'),
                             ('Rebar for columns', 'Concrete Structure')):
        phase = phases.get(phase_title)
        if not phase or env['material.requisition'].search([('title', '=', ref)], limit=1):
            continue
        wo = env['job.order'].search([('job_sheet_id', '=', phase.id)], limit=1)
        env['material.requisition'].create({
            'title': ref, 'site_id': site.id, 'project_id': phase.project_id.id,
            'work_type_id': phase.activity_id.id, 'work_order_id': wo.id if wo else False,
            'responsible_id': user.id,
            'material_line_ids': [
                (0, 0, {'material_id': prods['Cement (50kg bag)'].id, 'name': 'Cement', 'qty': 120}),
                (0, 0, {'material_id': prods['Steel Rebar 12mm (ton)'].id, 'name': 'Rebar', 'qty': 4}),
            ],
        })


step('material requisitions', make_requisitions)

# ------------------------------------------------------------ states (so dashboards show activity)


def advance_states():
    if projects.get('OT1'):
        projects['OT1'].write({'stage': 'Construction'})
    for title in ('Excavation Works', 'Foundation & Footings'):
        if phases.get(title):
            phases[title].write({'status': 'in_progress'})


step('advance project/phase status', advance_states)

env.cr.commit()
print("[demo-con] finished: %d OK, %d FAIL" % (
    sum(1 for m in LOG if m.startswith('OK')), sum(1 for m in LOG if m.startswith('FAIL'))))
