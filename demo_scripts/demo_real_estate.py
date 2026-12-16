# Demo data for the real_estate_bits module.
# Run:  odoo-bin shell -c /etc/odoo19.conf -d first1 < demo_real_estate.py
# Safe to run more than once: records are found by name/code before creating.
from datetime import date, timedelta

LOG = []


def log(msg):
    print("[demo-re] " + msg)
    LOG.append(msg)


def get_or_create(model, domain, vals):
    rec = env[model].search(domain, limit=1)
    if rec:
        return rec
    return env[model].create(vals)


def step(title, func):
    """Run a block in a savepoint so a failure never stops the other blocks."""
    try:
        with env.cr.savepoint():
            res = func()
        log("OK    " + title)
        return res
    except Exception as e:  # noqa
        log("FAIL  %s -> %s: %s" % (title, type(e).__name__, str(e)[:300]))
        return None


company = env.company
sa = env.ref('base.sa', raise_if_not_found=False) or env['res.country'].search([('code', '=', 'SA')], limit=1)
today = date.today()

# ---------------------------------------------------------------- partners
partners = {}


def make_partners():
    data = [
        ('developer', 'Al Noor Development Co. / شركة النور للتطوير', False),
        ('t1', 'Ahmed Al-Harbi / أحمد الحربي', False),
        ('t2', 'Sara Al-Otaibi / سارة العتيبي', False),
        ('t3', 'Khalid Al-Qahtani / خالد القحطاني', False),
        ('t4', 'Mona Al-Ghamdi / منى الغامدي', False),
        ('t5', 'Yousef Trading Est. / مؤسسة يوسف التجارية', True),
        ('t6', 'Fahad Al-Dosari / فهد الدوسري', False),
    ]
    for key, name, is_company in data:
        partners[key] = get_or_create('res.partner', [('name', '=', name)], {
            'name': name, 'is_company': is_company, 'country_id': sa.id if sa else False,
            'email': key + '@demo.example.com', 'phone': '+966 5%08d' % (abs(hash(key)) % 10 ** 8),
        })


step('partners', make_partners)

# ---------------------------------------------------------------- lookups
types = {}
amenities = {}
regions = {}
templates = {}


def make_lookups():
    for n in ('Apartment', 'Villa', 'Office', 'Shop'):
        types[n] = get_or_create('property.type', [('name', '=', n)], {'name': n})
    for n in ('Swimming Pool', 'Gym', 'Covered Parking', '24h Security', 'Garden', 'Elevators'):
        amenities[n] = get_or_create('project.amenities', [('name', '=', n)], {'name': n})
    riyadh = get_or_create('region.region', [('name', '=', 'Riyadh')],
                           {'name': 'Riyadh', 'city': 'Riyadh', 'country_id': sa.id if sa else False})
    jeddah = get_or_create('region.region', [('name', '=', 'Jeddah')],
                           {'name': 'Jeddah', 'city': 'Jeddah', 'country_id': sa.id if sa else False})
    regions['Riyadh'] = riyadh
    regions['Jeddah'] = jeddah
    for name, parent in (('Al Olaya', riyadh), ('Al Malqa', riyadh), ('Al Rawdah', jeddah)):
        regions[name] = get_or_create('region.region', [('name', '=', name), ('region_id', '=', parent.id)], {
            'name': name, 'region_id': parent.id, 'city': parent.city,
            'country_id': sa.id if sa else False})
    templates['5y'] = get_or_create('installment.template', [('name', '=', '5 Years - Monthly')], {
        'name': '5 Years - Monthly', 'duration_year': 5, 'duration_month': 0, 'repetition_rate': 1,
        'adv_payment_rate': 10, 'annual_raise': 0})
    templates['3y'] = get_or_create('installment.template', [('name', '=', '3 Years - Quarterly')], {
        'name': '3 Years - Quarterly', 'duration_year': 3, 'duration_month': 0, 'repetition_rate': 3,
        'adv_payment_rate': 20, 'annual_raise': 0})


step('types / amenities / regions / installment templates', make_lookups)

# ---------------------------------------------------------------- worksites
sites = {}


def make_sites():
    owner = partners['developer']
    main = [
        ('Al Noor Towers', 'ANT', 'tower', 'Al Olaya', 12),
        ('Garden Villas', 'GRV', 'villa', 'Al Malqa', 3),
        ('Red Sea Mall', 'RSM', 'commercial', 'Al Rawdah', 4),
    ]
    for name, code, ptype, region, floors in main:
        sites[code] = get_or_create('project.worksite', [('default_code', '=', code), ('parent_id', '=', False)], {
            'name': name, 'default_code': code, 'project_type': ptype, 'partner_id': owner.id,
            'region_id': regions[region].id, 'no_of_floors': floors, 'is_enabled': True,
            'description': 'Demo worksite: ' + name,
            'amenities_ids': [(6, 0, [a.id for a in amenities.values()][:4])],
            'launch_date': today - timedelta(days=400), 'construction_date': today - timedelta(days=900),
        })
    subs = [
        ('Tower A', 'ANT-A', 'ANT', 'tower', 'Al Olaya'),
        ('Tower B', 'ANT-B', 'ANT', 'tower', 'Al Olaya'),
        ('Villa Phase 1', 'GRV-1', 'GRV', 'villa', 'Al Malqa'),
        ('Mall Ground Floor', 'RSM-G', 'RSM', 'commercial', 'Al Rawdah'),
    ]
    for name, code, parent, ptype, region in subs:
        sites[code] = get_or_create('project.worksite', [('default_code', '=', code)], {
            'name': name, 'default_code': code, 'parent_id': sites[parent].id, 'project_type': ptype,
            'partner_id': owner.id, 'region_id': regions[region].id, 'is_enabled': True,
        })


step('worksites and sub projects', make_sites)

# ---------------------------------------------------------------- properties
props = {}


def make_props():
    rows = []
    # (code, name, sub, type, floor, area, price/sqft, rent/month, kind)
    for i in range(1, 7):
        rows.append(('A-%02d' % (100 + i), 'Apartment A-%d' % (100 + i), 'ANT-A', 'tower', i, 95 + i * 5, 4200 + i * 50,
                     3500 + i * 100, 'Apartment'))
    for i in range(1, 4):
        rows.append(('B-%02d' % (200 + i), 'Apartment B-%d' % (200 + i), 'ANT-B', 'tower', i + 2, 120 + i * 8, 4500,
                     4200 + i * 120, 'Apartment'))
    for i in range(1, 4):
        rows.append(('V-%02d' % i, 'Villa V-%d' % i, 'GRV-1', 'villa', 0, 320 + i * 20, 3900, 9500 + i * 500, 'Villa'))
    for i in range(1, 4):
        rows.append(('S-%02d' % i, 'Shop S-%d' % i, 'RSM-G', 'commercial', 0, 45 + i * 10, 9000, 6500 + i * 400, 'Shop'))
    for code, name, sub, ptype, floor, area, price, rent, kind in rows:
        site = sites[sub]
        props[code] = get_or_create('product.template', [('default_code', '=', code), ('is_property', '=', True)], {
            'name': name, 'default_code': code, 'is_property': True, 'type': 'service',
            'project_type': ptype, 'floor': floor, 'property_area': area,
            'property_price_type': 'sft', 'price_per_m': price,
            'rental_fee': rent, 'insurance_fee': rent, 'property_type_id': types[kind].id,
            'worksite_id': site.parent_id.id, 'project_worksite_id': site.id,
            'region_id': site.region_id.id, 'partner_id': partners['developer'].id,
            'template_id': templates['5y'].id,
            'description': 'Demo %s on floor %s' % (kind.lower(), floor),
        })


step('properties', make_props)

# ---------------------------------------------------------------- contracts
income = env['account.account'].search([('account_type', '=', 'income')], limit=1)
deposit_acc = env['account.account'].search([('account_type', 'in', ('liability_current', 'asset_current'))], limit=1)


def make_contract(code, partner, ctype, confirm=True, months=12):
    prop = props[code]
    vals = {
        'contract_type': ctype, 'partner_id': partners[partner].id, 'property_id': prop.id,
        'date_from': today - timedelta(days=60), 'date_payment': today - timedelta(days=60),
        'date_to': today - timedelta(days=60) + timedelta(days=30 * months),
        'insurance_fee': int(prop.insurance_fee or 1000), 'pricing': prop.net_price or prop.price_per_m * prop.property_area,
        'type': prop.project_type, 'project_id': prop.project_worksite_id.id, 'region_id': prop.region_id.id,
        'periodicity': 'months', 'recurring_interval': 1, 'rental_fee': prop.rental_fee,
        'account_income': income.id, 'account_security_deposit': deposit_acc.id,
        'template_id': templates['5y'].id,
    }
    c = env['property.contract'].create(vals)
    c.action_calculate()
    if confirm:
        c.action_confirm()
    return c


step('rental contract 1 (confirmed)', lambda: make_contract('A-101', 't1', 'is_rental'))
step('rental contract 2 (confirmed)', lambda: make_contract('A-102', 't2', 'is_rental'))
step('rental contract 3 (draft)', lambda: make_contract('B-201', 't3', 'is_rental', confirm=False))
step('rental contract 4 shop (confirmed)', lambda: make_contract('S-01', 't5', 'is_rental'))
step('ownership contract 1 (confirmed)', lambda: make_contract('A-103', 't4', 'is_ownership', months=60))
step('ownership contract 2 (confirmed)', lambda: make_contract('V-01', 't6', 'is_ownership', months=60))
step('ownership contract 3 (draft)', lambda: make_contract('V-02', 't1', 'is_ownership', confirm=False, months=60))

# ---------------------------------------------------------------- reservations


def make_reservation(code, partner, confirm=False):
    prop = props[code]
    r = env['property.reservation'].create({
        'property_id': prop.id, 'partner_id': partners[partner].id, 'booking_type': 'is_ownership',
        'project_id': prop.project_worksite_id.id, 'region_id': prop.region_id.id, 'type': prop.project_type,
        'net_price': prop.net_price or prop.price_per_m * prop.property_area, 'deposit': 5000,
        'template_id': templates['3y'].id, 'date_payment': today + timedelta(days=15),
    })
    if confirm:
        r.action_confirm()
    return r


step('reservation 1 (confirmed)', lambda: make_reservation('A-104', 't2', confirm=True))
step('reservation 2 (confirmed)', lambda: make_reservation('B-202', 't3', confirm=True))
step('reservation 3 (draft)', lambda: make_reservation('S-02', 't5'))

env.cr.commit()
print("[demo-re] finished: %d OK, %d FAIL" % (
    sum(1 for m in LOG if m.startswith('OK')), sum(1 for m in LOG if m.startswith('FAIL'))))
