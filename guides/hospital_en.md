# Hospital Management - End User Guide for Odoo 19

This guide explains how to run the daily work of a clinic or hospital with the **Hospital Management** app (technical name `tk_hospital_management`, originally by TechKhedut) in Odoo 19. It is written for receptionists, doctors, nurses, pharmacists, accountants and managers who have never used the app. Everything described here is based on what the app actually does in this version. Where the behaviour is not clear from the application itself, the guide says so.

## 1. Overview and key concepts

The app follows one patient through a visit, from the first appointment to the final invoice. The main chain of records is:

1. **Patient** is the person's file (the "Patient Card"). Saving a patient also creates a normal Odoo contact for him or her.
2. **Appointment** (menu **Appointments**) is a request received from a person who is not yet a patient (name, phone, email, message). Confirming it creates the patient and the case in one step.
3. **Patient Case** (menu **Cases**) is one visit or episode of care with one doctor on one date. It is the central record of the app: everything else hangs on it.
4. **Consultation** is the state of the case where the doctor sees the patient. Moving the case to **In Consultation** adds the doctor's consultancy charge to the case bills.
5. From the case you can add, as needed:
   - **Prescription** (medicines, with an optional sale order for the pharmacy),
   - **Surgery**,
   - **Room / bed** admission and discharge,
   - **Medical Reports** (lab tests and similar),
   - **Treatments** and **Vaccinations**.
6. **Invoice**: charges are collected in the case's **Medical Bills** tab and turned into normal Odoo customer invoices. The case cannot be closed until all of its bills are invoiced and paid.

Supporting records:

- **Medical Staff**: doctors, nurses, therapists and support staff (cleaners and similar).
- **Configuration** lists: surgery types, surgery tags, diseases, treatment types, vaccines, medical report types, intake times, rooms with beds.
- **Medicament Groups**: ready-made medicine lists per disease.
- **Maintenance Orders**: cleaning, electrical and equipment jobs with an optional vendor bill.

Key terms:

- **Case No.**: automatic number such as CS/2026/12/00001. Patients get HP/..., appointments AP/..., prescriptions MDPR/..., surgeries HPS/..., maintenance orders HM/... numbers in the same style.
- **Consultancy charge**: the fee stored on each doctor.
- **Medical Bills** (technical: case invoice lines): the list of charges of a case before and after they are invoiced.
- **Medicine**: an ordinary Odoo product that has the **Medicine** checkbox ticked.

Most documents have a chatter (messages, notes, activities) at the bottom of the form.

The top menus under **Hospital** are: **Statistics**, **Appointments**, **Cases**, **Patients**, **Medical Reports**, **Medical Staff**, **Pharmacy**, **Reports**, **Maintenance Orders** and **Configurations**. Each user only sees the menus allowed for his or her role (section 2).

## 2. Roles and access

Access is defined by seven groups, found on the user form (Settings > Users) under the privilege **Hospital Management**:

- **Admin** (the manager group): everything, including **Reports**, **Configurations** and the Hospital block in Settings.
- **Receptionist**: appointments, cases, patients, medical reports, staff lists, pharmacy, statistics, maintenance orders.
- **Doctor**: cases, patients, medical staff list, medicament groups.
- **Nurse**: cases and patients.
- **Therapist**: cases and patients.
- **Pharmacist**: cases, patients, prescriptions, medicine list. A user must be in this group to be selectable as **Pharmacist** on a prescription.
- **Lab Technician**: cases, patients and medical reports. A user must be in this group to be selectable as **Lab Technician** on a medical report.

Menu visibility per role (summary):

- **Statistics** and **Appointments** and **Maintenance Orders**: Admin, Receptionist.
- **Cases** and **Patients**: all seven roles.
- **Medical Reports**: Admin, Receptionist, Lab Technician.
- **Medical Staff**: Admin, Receptionist, Doctor.
- **Pharmacy**: Admin, Receptionist, Pharmacist, Doctor. Inside it, **Prescriptions** and **Medicines Details** are shown to Admin, Receptionist and Pharmacist; **Medicament Groups** to Admin, Receptionist and Doctor.
- **Reports** and **Configurations**: Admin only.

Important points:

- **No role is assigned automatically to new users.** In the original product new users got a role by default; in this version the administrator must open each user and tick the right Hospital group. Until a group is ticked the user does not see the Hospital menu at all. Only the Odoo administrator and the root user are placed in **Admin** automatically.
- Every Hospital group makes the user an internal user.
- Menus are the main restriction. All Hospital data models grant read, write, create and delete to every internal user, so the groups mostly decide **what is shown in the menu**, not what a determined user could open by other means. The delete protections in section 17 are the real safeguards.
- A few record rules exist. A **Doctor** sees only the cases where the case's doctor is a staff record whose **Related Partner** is the same contact as the doctor's own user. So for each doctor you must set **Related Partner** on the staff record to the contact of his or her user, otherwise that doctor sees an empty case list. A **Pharmacist** sees only prescriptions where he or she is the Pharmacist. A **Lab Technician** sees only medical reports where he or she is the Lab Technician.
- The file that defines the rules for Admin and Receptionist reuses the same technical ids for the prescription, report and case rules, so only the last definition (the case rule) is kept for those two groups. In practice Admin and Receptionist see everything. If someone has both the Pharmacist and Receptionist groups, the "own records only" prescription rule may apply to him or her; test this if you combine roles.
- Invoices, sale orders and vendor bills are standard Odoo documents. Whether a user can open them depends on the Invoicing and Sales access rights of that user, which this guide could not verify per role. Give accountants and pharmacists the matching Invoicing / Sales rights as needed.

Suggested allocation: front desk as Receptionist; physicians as Doctor (plus Related Partner); ward staff as Nurse or Therapist; pharmacy staff as Pharmacist; lab staff as Lab Technician; the hospital director as Admin; accountants as Admin or as Receptionist plus Odoo Invoicing rights.

## 3. Initial setup

Do these steps once, in this order. Most are under **Hospital > Configurations** (Admin only).

### 3.1 Settings

Open **Settings > Hospital** (block **Hospital Management**). There is one option:

- **Appointment Cancellation Days** (default 5): "Cancel Draft Appointment in N days". It is used by the optional daily job described in 3.9.

### 3.2 Staff

Create doctors, nurses, therapists and support staff under **Hospital > Medical Staff** (see section 5). Set the **weekdays** each person works (3.3).

### 3.3 Weekday availability

On each staff form there are seven checkboxes, **Sunday** to **Saturday**. They matter because:

- When you pick the appointment date on a case, the **Doctor** list only offers doctors who work that weekday. The same is true for **Nurses** and **Therapists** on the case, for the doctor in the **Create Appointment** and **Confirm Appointment** wizards, and for the **Employee** (cleaner) on a maintenance order.
- The Statistics page counts "doctors/nurses/therapists available today" from these boxes.

A staff member with no weekday ticked never appears in those lists. Remember to tick the days when you create the record.

### 3.4 Rooms and beds

**Configurations > Rooms > Rooms**. For each room enter **Room No.**, **Type** (free text), **Charges** and, in the **Beds** tab, one line per bed (**Bed No.**). The charge is used **per hour** of stay (section 11). The stage buttons **Available** and **Maintenance** change the room's stage; the beds have their own stage, **Available** or **Booked**, which the app maintains automatically.

### 3.5 Diseases

**Configurations > Diseases > Diseases Details**. A simple list of disease names. Diseases are chosen on the case (**Disease Details** tab) and drive the automatic medicament groups on prescriptions.

### 3.6 Medicines (products flagged as medicine)

**Hospital > Pharmacy > Medicines Details** opens the product list filtered to medicines. When you create a product there, **Medicine** is ticked by default and the product is a goods product with inventory tracking. On any product form you can tick **Medicine** (next to Can be Purchased); a **Medicine** tab then appears with **Form** (Liquid, Tablet, Capsules, Suppositories, Drops, Inhalers, Injections, Patches) and **Pack Size**. The **Sales Price** of the product is the unit price used on prescriptions. Only products with **Medicine** ticked can be chosen on prescription lines and in medicament groups.

### 3.7 Intake times

**Configurations > Medicines > Intake Medicines**. Ten times are loaded with the app: Morning, Morning after breakfast, Morning before breakfast, Noon, Noon after lunch, Noon before lunch, Night, Night after dinner, Night before dinner, Night before sleep. Add your own if needed. Every prescription line needs at least one intake time.

### 3.8 Other configuration lists

- **Treatment Types** (**Configurations > Treatments**): **Title** and **Charges**. The charge is copied onto the case's treatment line.
- **Vaccines** (**Configurations > Vaccines > Vaccine Details**): **Vaccine** name and **Charges**.
- **Medical Reports** (**Configurations > Reports > Medical Reports**): **Test Name** and **Price** (both required). Despite the name these are the test types (lab tests and similar).
- **Surgery Details** (**Configurations > Surgery Details**): **Surgery** name, **Surgery Duration** (free text) and **Charges** (required). Also **Surgery Tags** (name and colour).
- **Medicament Groups** (**Pharmacy > Medicament Groups**, also open to Doctors): pick a **Disease** and add medicine lines with **Medicine**, **Intake Time** (several allowed) and **Frequency** (text, default "Daily"). See section 9.
- Six service products named **Room**, **Consultancy**, **Report**, **Surgery**, **Treatment** and **Vaccine** (category **Medical**) are loaded with the app and used on the invoice lines. Do not delete or archive them.

### 3.9 Cron jobs and cancellation days

Two scheduled actions are installed **inactive** (Settings > Technical > Scheduled Actions, search "Hospital Management"). Activate them only if you want automatic cancellation:

- **Validate Patient Cases Status date based**: daily; sets every **Draft** case whose appointment date is before today to **Cancel**.
- **Validate Appointment Status based on Cancellation Days**: daily; intended to cancel **Draft** appointments older than the **Appointment Cancellation Days** setting. In this version the job looks like it does not work: it loops over an empty record set and compares a number with the stored text of the setting. Do not rely on it; cancel old appointments by hand.

### 3.10 Users

Create the users and tick their Hospital group (section 2). For doctors, set **Related Partner** on the staff record (section 5).

## 4. Dashboard

Open **Hospital > Statistics** (Admin and Receptionist). It is a live page with counters and charts. Nothing on it needs input.

- **All Statistics**: **Pending Appointments** (online appointments in Draft), **Admit Patients** (admissions not yet discharged), **Active Cases** (cases In Consultation), **Pending Bills** (medical bill lines not invoiced or not fully paid).
- **Statistics**: total **Doctors**, **Nurses**, **Therapists**, all **Cases**, all **Surgeries**, **Maintenances** (orders still Requested).
- **Today's Statistics**: doctors, nurses and therapists working today (from the weekday checkboxes), cases with an appointment date today, surgeries scheduled today, maintenance orders requested for today.
- Charts: **Cases By Months** (all years added together), **Patient By Gender**, **Cases By Days** (current month), **Top 5 Medicines**.

Notes: the chart code for patient age groups exists but is switched off. The **Top 5 Medicines** chart sums the quantities on accounting lines of medicine products; this guide could not confirm that it always matches reality, so treat it as indicative.

## 5. Staff (doctors, nurses, therapists, support)

Open **Hospital > Medical Staff** and choose **Doctors**, **Nurses**, **Therapists** or **Support Staff**. The type (**Staff**: Doctor, Therapist, Nurse, Support Staff) is preset by the menu you opened and can be changed on the form.

Common fields:

- **Name** (max 40 characters) and **Work Mobile** (required, max 13 characters), **Work Email**, photo, **Gender**, address.
- **Related Partner**: an existing Odoo contact. Choosing it copies the photo, phone, email and address. For doctors this contact must be the contact of the doctor's user (see the Doctor record rule in section 2).
- **Birth Date**, **Degrees**, **Licence #** (max 7 characters), **Graduation Institute** (not shown for Support Staff).
- **Consultancy Type** (Residential or Hospital) and **Consultancy Charges**: shown on doctor forms. The charge is billed when a case goes to consultation.
- **Therapist**: a **Specification** field. **Support Staff**: an **Age** text field instead of birth date.
- The seven weekday checkboxes (section 3.3).

Smart buttons: on a doctor, the number of **Patients** (cases Confirmed or In Consultation) and **Surgeries**; on a nurse or therapist, the number of room admissions assigned to him or her.

Display name: "Name - Degrees" for doctors, nurses and therapists; just the name for support staff. A doctor connected to surgeries cannot be deleted.

## 6. Patients

### 6.1 Registration

Open **Hospital > Patients > New**. Required: **Name** (max 40) and **Phone** (max 13). Useful fields:

- **Gender**, **Birthdate** (the **Age** is calculated), **Email**, address (**Pin Code** max 6 characters).
- **General Information** tab: **Blood Group**, **Marital Status** (Married, Single), **Nationality**, **Passport Number**, **Government Identity**, **Occupation**, **Height**, **Weight** (free text).
- **Medical History** tab: rich text. The app also adds a summary here automatically when a case is closed (section 8).
- **Followups** tab: free text.
- **Primary Care Doctor**, **Nurse**, **Therapist**: optional preferred staff.

The patient number (HP/year/month/00001) is given on saving.

### 6.2 Contact auto-creation

When a patient is saved for the first time, the app creates an Odoo contact with the same name, phone, email and address and ticks **Patient** on it. The contact is shown on the patient card as **Related Partner** and is used as the customer of all invoices and sale orders of this patient. On the contact form there is a **Patient** tab (visible when **Patient** is ticked) pointing back to the patient file. Later changes to the patient's phone, email or address are **not** copied to the contact; change the contact yourself if needed.

The app does not check for duplicates. Search the patient list (by name or number) before creating a new one.

### 6.3 Patient card, smart buttons and state

At the top of the patient form:

- **Create Appointment** button (visible only while the patient is not in an active consultation): opens a small wizard, see section 8.1.
- Smart buttons: **Cases**, **Surgeries**, **Prescriptions**, **Reports** (medical reports) and **Invoices** (all customer invoices of the related contact).

The patient state (hidden on the form) is **Draft** when no case is in consultation and **Active** while a case is in consultation. The list can be filtered by **Male** / **Female** and grouped by gender.

### 6.4 Printing

In the **Print** menu of a patient: **Patient Card** and **Patient Information** (PDF). See section 15.

## 7. Appointments

The **Appointments** menu (Admin and Receptionist) holds simple requests from people who are not yet patients. A record has: **Appointment No.** (AP/...), **Patient Name**, **Phone** and **Email** (both required on the form), **Message**, and a state: **Draft**, **Confirmed Appointment** or **Cancel**.

Important: this version does **not** contain a public website form. The module does not depend on the Website app and has no web page of its own. Appointments are therefore created by staff with **New** (for example when someone phones or sends an email). If you have your own website form that creates this record, it will appear in the same list, but this guide cannot describe it.

Steps:

1. Create the appointment with name, phone, email and message. State: **Draft**.
2. Press **Confirm Appointment**. A wizard opens with:
   - **Gender** and **Birthdate** (required), address fields,
   - **Appointment Time** (required),
   - **Doctor** (required; only doctors working that weekday are offered),
   - a text box **Availability** that lists the draft cases of that doctor on that day (or says there are none).
3. Press the confirm button of the wizard. The app then:
   - creates a **new patient** with the data (and its contact),
   - creates a **case** in state **Draft** for that doctor and time,
   - sets the appointment to **Confirmed Appointment** and links the patient and the case (smart buttons **Patient** and **Case** on the appointment),
   - sends the email "Appointment Confirmation" to the patient's email address (text: appointment confirmed at the company, with date and time and the company address). The mail is sent immediately, so the outgoing mail server must be configured. If sending fails the confirmation may fail with an error; check the mail settings.

Other buttons: **Cancel** (while Draft) and **Reset to Draft** (from Cancel). A confirmed appointment cannot be deleted. Appointments never create a duplicate check: if the person is already a patient, the wizard still creates a second patient file. For existing patients create the visit from the patient card instead (section 8.1).

## 8. Patient Cases

### 8.1 Creating a case

There is no **New** button on the case list or calendar. A case is created in one of two ways:

- From the patient card: **Create Appointment**. In the wizard choose **Time** (default now, required) and **Doctor** (required, only doctors working that day). If the patient has a **Primary Care Doctor** working that day he or she is proposed; otherwise a message tells you the primary doctor is not available that day. Confirm to create a **Draft** case.
- From an appointment: **Confirm Appointment** (section 7).

The **Cases** menu has list and calendar views, filters by state, grouping by status, doctor, patient and date, and a search by state.

### 8.2 States and buttons

The statusbar shows **Draft > Confirmed > In Consultation > Close**, plus **Cancel**.

| State | Button | What it does |
| --- | --- | --- |
| Draft | **Confirm Appointment** | moves to Confirmed |
| Draft or Confirmed | **Cancel** | moves to Cancel; patient set back to Draft |
| Confirmed | **In Consultation** | moves to In Consultation; patient becomes Active; adds the doctor's consultancy charge to Medical Bills |
| In Consultation | **Create Prescription**, **Admit**, **Close** | see below |

Editing rules on the form: **Appointment Date** and **Patient** can only be changed in Draft; **Doctor** only in Draft or Confirmed; **Nurses** and **Therapists** until the case is Close or Cancel. Doctor, nurse and therapist lists depend on the weekday of the appointment date, so set the date first. The date and time are read in UTC for the weekday test, so near midnight the offered doctors may be those of the neighbouring day.

The checkboxes **Treatment**, **Vaccination**, **Medical Report** and **Surgery** (shown only when the case is **In Consultation** or **Close**) switch on the matching tabs of the case.

### 8.3 Tabs of the case

- **Medical History** and **Disease Details** (In Consultation / Close): read-only patient history, **Diseases** (several), **Disease Description**.
- **Treatment**, **Vaccination**, **Medical Reports**, **Surgery**: see sections 10 and 12.
- **Admit Details** (appears once the patient has been admitted): see section 11.
- **Remarks**: free rich text.
- **Medical Bills**: the charges of the case (section 8.4).

Smart buttons: **Admit** (only when the case is Close), **Prescriptions**, **Reports**, **Surgeries**, **Pending Bills** (charges not invoiced or not paid) and **Invoices** (invoices created from this case and its medical reports).

### 8.4 Consultancy charge and invoicing

When the case moves to **In Consultation** the app adds a line **Doctor Charges** to the **Medical Bills** tab: product Consultancy, amount = the doctor's **Consultancy Charges**. Other charges arrive in the same list:

- Treatments and vaccinations: when you press **Add to Bill** on the line (one bill line per press, covering all lines not yet added).
- Admission: created automatically at discharge.
- Surgery: created automatically when the surgery is completed.

On each bill line of the **Medical Bills** tab, **Create Invoice** creates a **draft customer invoice** in Odoo Invoicing for the patient's contact (with the case number and one invoice line). The payment state of the invoice is shown on the bill line. The accountant then opens the invoice (smart button **Invoices** on the case), confirms (posts) it and registers the payment in the usual Odoo way.

Admission and surgery invoices are created directly (draft) at discharge/completion, and their bill line is already linked to the invoice.

### 8.5 Closing a case

Press **Close** (In Consultation only). The app checks the **Pending Bills** count. If any bill line has no invoice, or its invoice is not fully **Paid**, you get a warning "You cannot close an appointment until all the invoices are paid" and nothing changes. Otherwise:

- The case becomes **Close** and the patient returns to Draft.
- A summary is appended to the patient's **Medical History**: case number, doctor, diseases, medicines (from all prescription lines), treatments, vaccines and surgeries.

A closed case is locked for most edits (the tabs become read-only).

## 9. Prescriptions and Pharmacy

### 9.1 Medicament groups

**Pharmacy > Medicament Groups** are templates: one **Disease** with its list of medicines, intake times and frequency. They save typing when the same disease is treated often.

### 9.2 Creating a prescription

Start from a case in **In Consultation**: press **Create Prescription** (a form opens in a pop-up). You can also create one from **Pharmacy > Prescriptions > New**, but the case list is limited to cases In Consultation.

- When opened from a case, the **Medicament Group** field is pre-filled with the groups of all diseases of the case, and medicine lines can be generated from them.
- **Pharmacist** (required): choose from users in the Pharmacist group.
- **Date** (today), **Patient** and **Doctor** come from the case.
- **Medicament Group**: choosing or changing groups **erases all current lines** and recreates them from the groups. Pick groups first, then adjust the lines. Lines you typed by hand are lost when the groups are changed.
- **Prescription Lines**: **Medicine**, **Taxes** (optional), **Intake Time** (required, several allowed), **Qty.** (default 1), **Form** (from the product), **Duration (Days)** (default 30), **Frequency** (required text, default Daily), **Unit Price** (the product's sales price), **Tax excl.** and **Tax incl.**. The form shows the **Total Amount**.

The duration is informational and is not used in the amount. The **Taxes** on a prescription line only affect the printed totals; the sale order created below does not receive them (it uses the product's own taxes).

### 9.3 Sale order

**Create Sale Order** (button visible until an order exists) does three things: creates a sale order (quotation) for the patient's contact with one line per medicine (quantity and price from the line), sets the prescription to **Done**, and opens the order. After that:

- The prescription is **Done** and its lines are read-only. A done prescription cannot be deleted.
- Use the smart button **Sale Order** to go back to it. The pharmacy confirms, delivers (stock) and invoices it with the normal Sales and Inventory flow. When an invoice exists, the smart button **Invoice** appears on the prescription.
- **Cancel** is available only in Draft.

Important: the sale order is **not** linked to the case's Medical Bills. The pharmacy invoice does not stop or allow the closing of the case. Pharmacy sales are settled separately from the case bills.

### 9.4 Printing

**Print > Print Prescription** gives a PDF (section 15).

## 10. Surgeries

There is no separate Surgeries menu. Surgeries are created and reached from:

- the **Surgery** tab of a case (tick **Surgery** on the case first; the checkbox is available while the case is In Consultation or Close),
- the **Surgeries** smart button on the case, on the patient card and on a doctor.

A surgery record has:

- **Code** (HPS/...), **Surgery** (from Surgery Details; required), **Estimated Cost** (the configured charge, read-only), **Urgency** (Immediate, Urgent, Expedited, Elective; default Elective), **Description**, **Tags**.
- **Patient** (the case; required; closed cases are not offered), **Age**.
- **Surgeon** (required doctor), **Supportive Doctors**, **Nurses**.
- **Schedule Date**, **Start Time**, **End Time**, and an **Agreement** file upload.

States and buttons: **Draft > In Progress > Complete**, or **Cancel**.

- **In Progress** (from Draft) starts the surgery.
- **Complete** (from In Progress) closes it and **automatically creates a draft customer invoice** for the patient for the estimated cost, plus a bill line in the case's Medical Bills tab already linked to that invoice. The surgery shows the **Invoice**.
- **Cancel** is available from Draft only.

If you need to correct a price, change the **Charges** on the Surgery Details record before completing (the amount is taken at completion time).

## 11. Rooms, beds and admission/discharge

### 11.1 Admit

In a case that is **In Consultation**, press **Admit**. A wizard asks:

- **Room** (required) and **Bed** (only free beds of that room are listed),
- **Admit Date** (default now),
- **Payable Amount** (proposed from the room charge; whole numbers only),
- **Nurse** and **Therapist** (optional).

Confirming marks the bed as **Booked**, ticks "admit" on the case and creates a line in the **Admit Details** tab. The **Admit Details** tab appears on the case after the first admission. Rooms in stage **Maintenance** are not blocked from being chosen; check the room stage yourself.

### 11.2 Discharge

In the **Admit Details** tab each line has the dates and the charge. The room charge is **per hour** (column **Charges/Hour**).

1. In the **Admit Details** tab of the case (there is no menu entry for room admissions), set **Admit Date** and **Discharge Date**. When either date changes, **Hours** and **Payable Amount** are recalculated (hours x hourly charge). Check them.
2. Press **Discharge & Create Invoice**. The app frees the bed, marks the line as discharged, creates a draft customer invoice (product Room, text with room and bed number) and a linked bill line in Medical Bills.

Watch out: the **Discharge Date** is pre-filled with a time that is fixed when the server was last started, not the current time. Always set the discharge date yourself before discharging. A discharged line cannot be deleted. The case's **Admit** smart button is only visible once the case is **Close**.

## 12. Medical reports, treatments and vaccinations

### 12.1 Medical reports

Medical reports are lab tests or similar investigations ordered for a case.

1. In the case tick **Medical Report**, then in the **Medical Reports** tab add a line, or use **Hospital > Medical Reports > New**.
2. Choose the **Report** (test type with price), the **Lab Technician** (optional; user in the Lab Technician group) and the date.
3. Buttons: **In Progress** (from New), **Cancel** (from New only). When the lab has the result, upload the file in **Documents** (required once the report is In Progress) and press **Create Invoice**.
4. **Create Invoice** (from In Progress) creates a draft customer invoice for the test price and sets the report to **Complete**. Once Complete, the form is locked.

Note: the invoice of a report is linked to the report, not to the case's Medical Bills tab. It is counted in the case's **Invoices** button but does **not** block closing the case, and the **Total Report Charges** on the case is only a total. Remember to collect it separately.

### 12.2 Treatments

Tick **Treatment** on the case and use the **Treatment** tab. Each line: **Type** (from Treatment Types), **Descriptions**, **Precautions**, **Charges** (proposed from the type; editable). **Add to Bill** adds all lines not yet billed as one line in Medical Bills (product Treatment); billed lines turn green and cannot be billed again.

### 12.3 Vaccinations

Tick **Vaccination** on the case and use the **Vaccination** tab. Each line: **Vaccine** (required), **Vaccination Date** (required), **Effective Up to.** (end date), **Description**, **Charges** (proposed from the vaccine). **Add to Bill** works as for treatments (product Vaccine).

On the vaccination record itself the patient field is labelled **Animal**; this is an untranslated leftover of the original product and means the patient. See section 18.

## 13. Billing and invoices

Summary of how money flows:

- Everything the patient owes for a case is listed in the case's **Medical Bills** tab (also in **Pending Bills** on the dashboard).
- Consultation, treatments, vaccinations: bill lines appear first, then **Create Invoice** makes the draft invoice.
- Surgery and room: the invoice is created automatically, in draft.
- Medical reports: the invoice is created from the report.
- Medicines: a sale order from the prescription; invoicing follows the Sales flow.
- All invoices belong to the patient's contact and carry references to the case, surgery or prescription (extra fields on the invoice form).
- The accountant confirms and registers payments in **Invoicing** as usual. The patient card and the case show invoice counts.
- The case can only be closed after every bill line in Medical Bills has an invoice with payment state **Paid**.

Practical tips: the invoice list on the patient card shows all customer invoices of the contact, including unrelated sales. A patient with any customer invoice cannot be deleted.

## 14. Maintenance orders

**Hospital > Maintenance Orders** (Admin, Receptionist) records jobs on the building or equipment.

Fields: **Maintenance Order No.** (HM/...), **Type** (Cleaning, Electrical, Equipment, Other; required), **Date** (required), **Employee** (required; only support staff working on that weekday), **Supplier** (required; a contact that has been used as a vendor), **Description**.

Stages: **Requested > Close**, or **Cancel**. Buttons while the order is Requested: **Close Request**, **Cancel Request** and **Create Bill**. **Create Bill** creates an empty vendor bill (draft) for the supplier, linked to the order, and opens it; add the lines and amounts there. The smart button **Bills** shows the count. Closing the order does not check the bill. A closed or cancelled order becomes read-only.

The dashboard shows how many orders are Requested and how many are planned for today.

## 15. Reports and printouts

PDF printouts (Print menu on the form):

- **Patient Card**: a card with the patient's identification data. Print from the patient form.
- **Patient Information**: a longer printout with the patient's details. Print from the patient form. This guide did not verify exactly which sections it includes; open one to check.
- **Print Prescription**: the prescription with patient, doctor, medicines, intake times and totals.

Excel report (Admin only): **Hospital > Reports > Cases Details**. Enter an optional **Start Date** and **End Date** (either or both). The app builds and downloads an Excel file "Cases Details" with columns: Case No., Patient, Appointment Date, Doctor, Treatment, Vaccination, Medical Reports, Admit, Surgery, Pending Bills, Status. The user's **Time Zone** must be set in his or her preferences, otherwise the report fails.

Other views for analysis: list filters and group-bys on cases, prescriptions, medical reports, maintenance orders and appointments; the calendar view of cases; the **Statistics** page.

## 16. Step-by-step walk-through scenario

This scenario follows the demo data created by `demo_scripts/demo_hospital.py`. If you ran it, you have: doctors **د. أحمد الخالدي** (consultancy charge 300, works all days), **د. سارة العتيبي** (250) and **د. خالد المنصور** (400); nurse **نورة الشمري**; therapist **فهد القحطاني**; support staff **ليلى الحربي**; six patients including **محمد العلي**; diseases (Diabetes, Hypertension, Asthma, Fracture, Influenza, Migraine); rooms 101, 102 (300 per hour, 2 beds each), 201 (500) and ICU-1 (1200); vaccines; medicines such as **Paracetamol 500mg** (5), **Amoxicillin 250mg**, **Ibuprofen 400mg**, **Cough Syrup**, **Insulin Pen**, **Salbutamol Inhaler**, **Eye Drops**; intake times Morning, Afternoon, Evening, Night (in addition to the ten standard ones); a few cases; and two appointments (سلمى القرني, ناصر العمري).

The script also creates a Draft case for محمد العلي with the first doctor. Its appointment date is set to yesterday plus one hour; you may need to change the date or create a fresh case from the patient card (step 2) to continue. If you activated the daily case cron, an old Draft case would be cancelled.

**Step 1 - Receive the patient.** As Receptionist open **Hospital > Patients** and search "محمد العلي". The patient card shows his number, birthdate 12 March 1985, blood group A+, phone 0551230001.

**Step 2 - Book the visit.** On the card press **Create Appointment**. Keep today's time, choose **د. أحمد الخالدي**, confirm. A **Draft** case (CS/...) appears under **Cases**.

**Step 3 - Confirm.** Open the case and press **Confirm Appointment**. State: **Confirmed**. Optionally add **Nurses** (نورة الشمري) on the case.

**Step 4 - Start the consultation.** When the patient arrives press **In Consultation**. The patient becomes Active, and the **Medical Bills** tab now has "Doctor Charges - 300".

**Step 5 - Doctor's work.** As Doctor open the case. In **Disease Details** choose **Influenza**, and write a **Disease Description**. Tick **Vaccination**, open the **Vaccination** tab, add a line (vaccine Influenza, today's date, charge as configured) and press **Add to Bill**.

**Step 6 - Prescribe.** Press **Create Prescription**. If a medicament group exists for Influenza its medicines are loaded; otherwise add lines by hand: **Paracetamol 500mg**, intake **Morning** and **Night**, quantity 2, frequency "Daily". Choose yourself or a pharmacy user as **Pharmacist**. Save. Print with **Print Prescription** for the patient.

**Step 7 - Pharmacy.** As Pharmacist open **Pharmacy > Prescriptions**, open the prescription and press **Create Sale Order**. The prescription becomes **Done**. Confirm the sale order, deliver and invoice it from Sales.

**Step 8 - Optional extras.** Order a test: tick **Medical Report**, add a line with a test type, press **In Progress**, upload the result and **Create Invoice**. Or admit the patient: **Admit**, room 101, a free bed, nurse نورة الشمري; at discharge set the discharge date and press **Discharge & Create Invoice** (for example 5 hours at 300 gives 1,500).

**Step 9 - Bill.** The accountant opens the case, tab **Medical Bills**. For the consultancy and vaccination lines press **Create Invoice**. Open the invoices (smart button **Invoices**), confirm them and register the payment. The **Pending Bills** button must show 0.

**Step 10 - Close.** The doctor presses **Close**. The case is **Close**, the patient goes back to Draft, and the **Medical History** of محمد العلي now shows the case number, doctor, disease, medicines and vaccine.

**Step 11 - Review.** As manager open **Statistics** and, under **Reports > Cases Details**, export today's cases to Excel.

## 17. Business rules and restrictions

Deletion rules (the app raises an error):

- **Patient**: cannot be deleted if the related contact has any customer invoice.
- **Appointment**: cannot be deleted once Confirmed.
- **Case**: cannot be deleted in **In Consultation** or **Close**.
- **Prescription**: cannot be deleted once **Done**.
- **Medical report**: cannot be deleted while **In Progress** or **Complete**.
- **Bill line (case invoice)**: cannot be deleted if its invoice is posted.
- **Room admission**: cannot be deleted once discharged.
- **Staff**: a doctor connected to surgeries cannot be deleted.
- Deletion code stops after the first record when several records are deleted together; delete records one at a time.

Workflow rules:

- A case moves forward only in order Draft > Confirmed > In Consultation > Close. **Cancel** is possible only from Draft or Confirmed. There is no button to reopen a closed or cancelled case.
- A case can be closed only when all its bill lines are invoiced and paid.
- Prescriptions can only be created for cases In Consultation.
- A surgery can only be created for a case that is not Close.
- Beds in the admit wizard are limited to free beds of the selected room; a bed becomes free again at discharge.
- Weekday availability limits the doctors, nurses, therapists and employees that can be selected.
- Field lengths: patient and staff name 40, phone 13, pin code 6, licence 7. Longer entries are refused.
- Prescription lines need an intake time and a frequency; a prescription needs a pharmacist.
- Medical report: documents are required once the report is In Progress.
- Treatments, vaccinations are billed once; the **Add to Bill** button disappears afterwards.
- Pharmacist and Lab Technician users must belong to their group to be selectable.

## 18. Tips, troubleshooting, known limitations

Tips:

- Set staff weekdays first; an empty **Doctor** list on a case almost always means nobody works that weekday, or the appointment date is empty.
- Use **Patients > New** only after a search; the app does not stop duplicates.
- Check **Pending Bills** on the dashboard daily; it is the list of money not yet invoiced or paid.
- Set the user's time zone before using the Excel report or the appointment confirmation wizard (its availability box also needs the time zone).
- Doctors see no cases? Set **Related Partner** on the doctor's staff record to his or her user's contact.
- A new user sees no Hospital menu? Tick the Hospital group on the user.
- "Close" refuses: open **Medical Bills**, make an invoice for every line, post it and register payment.
- Confirming an appointment shows a mail error: check the outgoing mail server settings.

Known limitations and oddities found while reading the app:

- The vaccination form labels the patient field **Animal** (untranslated text from a veterinary product). It means the patient.
- No public website form is included, although the word "online" is used for appointments (section 7).
- The appointment cancellation job is switched off and appears not to work (section 3.9). The case cancellation job is switched off by default.
- The Admit smart button on a case only appears when the case is Close.
- The **Discharge Date** default is a stale time (section 11.2). The admit **Payable Amount** in the wizard accepts whole numbers only.
- Room stage **Maintenance** does not prevent admissions.
- Patient contact data is copied once; later edits are not synchronised.
- Sale orders and medical report invoices are not part of the case's Medical Bills and do not block closing.
- The invoices count on the patient lists all customer invoices of the contact.
- Weekday availability is computed from the stored UTC time of the appointment, so late-night times can pick the wrong day for the users in distant time zones.
- The patient age-group chart is disabled on the dashboard.
- The original product assigned a default role to new users; this version does not.
- Maintenance **Create Bill** produces an empty bill; amounts must be added manually.
- Medicine tax settings on prescriptions are not forwarded to the sale order.
