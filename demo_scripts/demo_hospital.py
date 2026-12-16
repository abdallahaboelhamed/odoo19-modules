# Demo data for tk_hospital_management. Idempotent (finds by name before creating).
# Run: sudo -u odoo19 /opt/odoo19/venv/bin/python /opt/odoo19/odoo/odoo-bin shell -c /etc/odoo19.conf -d first1 < demo_hospital.py
from datetime import datetime, timedelta, date


def log(m):
    print("[demo-hosp] " + m)


def goc(model, domain, vals):
    r = env[model].search(domain, limit=1)
    return r or env[model].create(vals)


def step(title, fn):
    try:
        with env.cr.savepoint():
            fn()
        log("OK   " + title)
    except Exception as e:
        log("FAIL %s: %s" % (title, e))


S = {}
sa = env.ref('base.sa', raise_if_not_found=False)
all_days = dict(sunday=True, monday=True, tuesday=True, wednesday=True,
                thursday=True, friday=True, saturday=True)


def staff():
    rows = [
        ("د. أحمد الخالدي", 'doctor', 'm', 300, "Cardiology", "MD", "0501110001"),
        ("د. سارة العتيبي", 'doctor', 'f', 250, "Pediatrics", "MD", "0501110002"),
        ("د. خالد المنصور", 'doctor', 'm', 400, "Orthopedics", "MD, PhD", "0501110003"),
        ("نورة الشمري", 'nurse', 'f', 0, "", "BSN", "0501110004"),
        ("فهد القحطاني", 'therapist', 'm', 0, "Physiotherapy", "BPT", "0501110005"),
        ("ليلى الحربي", 'employee', 'f', 0, "", "", "0501110006"),
    ]
    for name, kind, g, fee, spec, deg, ph in rows:
        vals = dict(name=name, staff=kind, gender=g, phone_no=ph,
                    consultancy_charge=fee, specification=spec, degrees=deg,
                    city="Riyadh", email="%s@demo-hospital.com" % ph)
        if kind == 'doctor':
            vals.update(all_days)
        S[name] = goc('hospital.staff', [('name', '=', name)], vals)


def diseases():
    for n in ["Diabetes", "Hypertension", "Asthma", "Fracture", "Influenza", "Migraine"]:
        goc('disease.details', [('disease_name', '=', n), ('case_id', '=', False)], {'disease_name': n})


def rooms():
    for no, charge, beds in [("101", 300, 2), ("102", 300, 2), ("201", 500, 1), ("ICU-1", 1200, 1)]:
        r = env['hospital.room'].search([('room_no', '=', no)], limit=1)
        if not r:
            env['hospital.room'].create({
                'room_no': no, 'charge': charge,
                'bed_ids': [(0, 0, {'bed_no': "%s-B%d" % (no, i + 1)}) for i in range(beds)]})


def vaccines():
    for n in ["Influenza", "Hepatitis B", "COVID-19", "Tetanus", "MMR"]:
        goc('patient.vaccine', [('name', '=', n)], {'name': n})


def medicines():
    rows = [("Paracetamol 500mg", 'tablet', 5), ("Amoxicillin 250mg", 'capsules', 18),
            ("Ibuprofen 400mg", 'tablet', 8), ("Cough Syrup", 'liquid', 22),
            ("Insulin Pen", 'injections', 65), ("Salbutamol Inhaler", 'inhalers', 30),
            ("Eye Drops", 'drops', 15)]
    for n, form, price in rows:
        goc('product.product', [('name', '=', n)], {
            'name': n, 'is_medicine': True, 'medicine_form': form,
            'list_price': price, 'type': 'consu', 'is_storable': True})
    for n in ["Morning", "Afternoon", "Evening", "Night"]:
        goc('intake.medicine', [('name', '=', n)], {'name': n})


def patients():
    rows = [("محمد العلي", 'm', "0551230001", '1985-03-12', 'a+'),
            ("فاطمة الزهراني", 'f', "0551230002", '1992-07-30', 'o+'),
            ("عبدالله الدوسري", 'm', "0551230003", '1978-11-05', 'b+'),
            ("مريم السالم", 'f', "0551230004", '2015-01-20', 'ab+'),
            ("يوسف البلوي", 'm', "0551230005", '1965-09-14', 'o-'),
            ("هند الغامدي", 'f', "0551230006", '2000-05-02', 'a-')]
    for n, g, ph, bd, bg in rows:
        goc('hospital.patient', [('patient_name', '=', n)], dict(
            patient_name=n, gender=g, phone_no=ph, birthdate=bd, blood_group=bg,
            city="Riyadh", country_id=sa.id if sa else False,
            email="p%s@demo-hospital.com" % ph[-4:]))


def cases():
    docs = [S["د. أحمد الخالدي"], S["د. سارة العتيبي"], S["د. خالد المنصور"]]
    pats = env['hospital.patient'].search([('patient_name', 'in', [
        "محمد العلي", "فاطمة الزهراني", "عبدالله الدوسري", "مريم السالم"])])
    now = datetime.now()
    for i, p in enumerate(pats):
        if env['patient.case'].search_count([('patient_id', '=', p.id)]):
            continue
        c = env['patient.case'].create({
            'patient_id': p.id, 'doctor_id': docs[i % 3].id,
            'appointment_date': now + timedelta(days=i - 1, hours=1)})
        if i >= 1:
            c.action_confirm()
        if i >= 2:
            c.action_in_consultation()


def appointments():
    for n, ph in [("سلمى القرني", "0561110001"), ("ناصر العمري", "0561110002")]:
        goc('hospital.appointment', [('name', '=', n)], {
            'name': n, 'phone': ph, 'email': "%s@demo-hospital.com" % ph,
            'message': "Request for a check-up appointment."})


for t, f in [("Staff", staff), ("Diseases", diseases), ("Rooms & beds", rooms),
             ("Vaccines", vaccines), ("Medicines & intake times", medicines),
             ("Patients", patients), ("Cases", cases), ("Online appointments", appointments)]:
    step(t, f)
env.cr.commit()
log("done")
