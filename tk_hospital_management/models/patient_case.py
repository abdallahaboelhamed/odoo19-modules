# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class PatientCase(models.Model):
    _name = 'patient.case'
    _description = 'Patient Case Related to Hospital'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'case_seq'

    case_seq = fields.Char(string='Case No.', readonly=True, copy=False, index=True, default=lambda self: 'New')
    patient_id = fields.Many2one("hospital.patient", string='Patient')
    appointment_date = fields.Datetime(string='Appointment Date',
                                       required=True)
    doctor_ids = fields.Many2many("hospital.staff", compute="_get_available_doctors", string="Available Doctors")
    doctor_id = fields.Many2one("hospital.staff", string='Doctor', domain="[('id', 'in' , doctor_ids)]")
    state = fields.Selection(
        [('draft', 'Draft'), ('confirm', 'Confirmed'), ('in_consultation', 'In Consultation'), ('done', 'Close'),
         ('cancel', 'Cancel')],
        string='State', default='draft', required=True)
    invoice_state = fields.Boolean(string='Invoice State', default=False)
    followup = fields.Html(string='Remark')
    is_any_treatment = fields.Boolean(string='Treatment')
    is_vaccination = fields.Boolean(string='Vaccination')
    is_admit = fields.Boolean(string='Admit')
    is_discharge = fields.Boolean(string="Discharged")
    is_surgery = fields.Boolean()
    is_medical_report = fields.Boolean(string='Medical Report')

    # Currency
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')

    # Relational Field
    patient_report_ids = fields.One2many('patient.report', 'case_id', string='Report')
    room_ids = fields.One2many('room.manage', 'case_id', string='Ward')
    surgery_ids = fields.One2many('hospital.surgery', 'case_id', string='Surgery')
    prescription_ids = fields.One2many('hospital.prescription', 'case_id', string='Prescription')
    case_invoice_id = fields.Many2one('account.move', string='Invoice ')
    treatment_ids = fields.One2many('medical.treatment', 'case_id', string='Treatments')
    vaccination_ids = fields.One2many('hospital.vaccination.details', 'case_id', string='Vaccination Details')
    case_invoice_ids = fields.One2many('case.invoice', 'case_id', string="Case Invoice")

    # Total Invoice
    total_room_charge = fields.Monetary(string='Total Room Charges', compute='_compute_room_charge')
    total_report_charge = fields.Monetary(string='Total Report Charges', compute='_compute_report_charge')
    total_treatment_charge = fields.Monetary(string='Total Treatment Charges', compute='_compute_treatment_charge')
    total_vaccination_charge = fields.Monetary(string='Total Vaccination Charges',
                                               compute='_compute_vaccination_charge')

    available_nurse_ids = fields.Many2many('hospital.staff', compute="_get_available_nurses")
    nurse_ids = fields.Many2many('hospital.staff', string="Nurse", domain="[('id', 'in', available_nurse_ids)]")

    available_therapist_ids = fields.Many2many('hospital.staff', compute='_get_available_therapists')
    therapist_ids = fields.Many2many('hospital.staff', string="Therapist", relation="hospital_therapist_case_rel",
                                     column1="therapist_id", column2="case_id",
                                     domain="[('id', 'in', available_therapist_ids)]")
    disease_ids = fields.Many2many("disease.details", string='Diseases')
    disease_description = fields.Text(string='Disease Description')
    # Counts
    prescription_count = fields.Integer(string='Prescription Count', compute='_compute_prescription_count')
    admit_count = fields.Integer(string='Admit Count', compute='_compute_admit_count')
    patient_report_count = fields.Integer(string='Report Count', compute='_compute_report_count')
    surgery_count = fields.Integer(string='Surgeries', compute='_compute_surgery_count')
    medical_bill_count = fields.Integer(string="Medical Bill Count", compute='compute_bill_count')
    invoice_count = fields.Integer(string="Medical Invoice Count", compute='compute_invoice_count')
    total_invoiced = fields.Monetary(string='Invoice')
    medical_history = fields.Html(related='patient_id.medical_history')

    @api.model_create_multi
    def create(self, vals):
        for data_list in vals:
            if data_list.get('case_seq', 'New') == 'New':
                data_list['case_seq'] = self.env['ir.sequence'].next_by_code('patient.case') or 'New'
        res = super(PatientCase, self).create(vals)
        return res

    @api.depends('case_seq', 'patient_id.seq_no', 'patient_id.patient_name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = '%s - %s  %s' % (rec.case_seq, rec.patient_id.seq_no, rec.patient_id.patient_name)

    def unlink(self):
        for rec in self:
            if rec.state in ['done', 'in_consultation']:
                raise ValidationError(_("Records that are in the consultation or closed states cannot be deleted."))
            return super(PatientCase, self).unlink()

    @api.depends('appointment_date')
    def _get_available_doctors(self):
        for rec in self:
            doctor_id = []
            if rec.appointment_date:
                day = rec.appointment_date.strftime('%A').lower()
                doctor_id = self.env["hospital.staff"].sudo().search([('staff', '=', 'doctor'), (day, '=', True)])
            rec.doctor_ids = doctor_id

    @api.depends('appointment_date')
    def _get_available_nurses(self):
        for rec in self:
            nurse_id = []
            if rec.appointment_date:
                day = rec.appointment_date.strftime('%A').lower()
                nurse_id = self.env["hospital.staff"].sudo().search([('staff', '=', 'nurse'), (day, '=', True)])
            rec.available_nurse_ids = nurse_id

    @api.depends('appointment_date')
    def _get_available_therapists(self):
        for rec in self:
            therapist_id = []
            if rec.appointment_date:
                day = rec.appointment_date.strftime('%A').lower()
                therapist_id = self.env["hospital.staff"].sudo().search([('staff', '=', 'therapist'), (day, '=', True)])
            rec.available_therapist_ids = therapist_id

    @api.depends('vaccination_ids')
    def _compute_vaccination_charge(self):
        for rec in self:
            total = 0.0
            for data in rec.vaccination_ids:
                total = total + data.charges
            rec.total_vaccination_charge = total
        return True

    @api.depends('room_ids')
    def _compute_room_charge(self):
        for rec in self:
            total = 0.0
            for data in rec.room_ids:
                total = total + data.amount
            rec.total_room_charge = total
        return True

    @api.depends('treatment_ids')
    def _compute_treatment_charge(self):
        for rec in self:
            total = 0.0
            for data in rec.treatment_ids:
                total = total + data.charges
            rec.total_treatment_charge = total
        return True

    @api.depends('patient_report_ids')
    def _compute_report_charge(self):
        for rec in self:
            total = 0.0
            for data in rec.patient_report_ids:
                total = total + data.price
            rec.total_report_charge = total
        return True

    # Buttons
    def action_close(self):
        if self.medical_bill_count == 0:
            self.state = 'done'
            self.patient_id.state = 'draft'
            desc = f"""{self.patient_id.medical_history}""" if self.patient_id.medical_history else ""
            disease = ", ".join(self.disease_ids.mapped('disease_name'))
            treatments = ", ".join(self.treatment_ids.mapped('type_id').mapped('title'))
            vaccines = ", ".join(self.vaccination_ids.mapped('vaccination_name').mapped('name'))
            surgeries = ", ".join(self.surgery_ids.mapped('surgery_id').mapped('name'))
            meds = []
            for rec in self.prescription_ids:
                for line in rec.prescription_line_ids:
                    meds.append(line.product_id.name)
            medicines = ", ".join(meds)
            desc = (desc +
                    f"""<br><strong>Case no.</strong>: {self.case_seq}, <strong>Doctor</strong>: {self.doctor_id.name}<br>""")
            if self.disease_ids:
                desc = desc + f"""&emsp;<strong> Disease </strong>: {disease}<br>"""
            if self.prescription_count > 0:
                desc = desc + f"""&emsp;<strong>Medicines</strong>: {medicines}<br>"""
            if self.treatment_ids:
                desc = desc + f"""&emsp;<strong>Treatments</strong>: {treatments}<br>"""
            if self.vaccination_ids:
                desc = desc + f"""&emsp;<strong>Vaccines</strong>: {vaccines}<br>"""
            if self.surgery_ids:
                desc = desc + f"""&emsp;<strong>Surgeries</strong>: {surgeries}<br>"""

            self.patient_id.medical_history = desc
        else:
            notification = {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Invoice Payment Pending'),
                    'type': 'warning',
                    'message': _('You cannot close an appointment until all the invoices are paid.'),
                    'sticky': False,
                }
            }
            return notification

    def action_cancel(self):
        self.state = 'cancel'
        self.patient_id.state = 'draft'

    def action_confirm(self):
        self.state = 'confirm'

    def action_in_consultation(self):
        self.state = 'in_consultation'
        self.patient_id.state = 'in_consultation'
        self.action_add_doctor_charge()

    def action_add_doctor_charge(self):
        desc = f"Consultancy Charges \n > {self.doctor_id.name} - {self.doctor_id.consultancy_charge} {self.currency_id.symbol}"
        self.env["case.invoice"].create({
            'product_id': self.env.ref('tk_hospital_management.consultancy_product_1').id,
            'case_id': self.id,
            'date': fields.Date.today(),
            'name': 'Doctor Charges',
            'desc': desc,
            'amount': self.doctor_id.consultancy_charge,
            'from_case': True
        })

    def compute_bill_count(self):
        for rec in self:
            rec.medical_bill_count = self.env['case.invoice'].search_count(
                [('case_id', '=', rec.id), '|', ('invoice_id.payment_state', '!=', 'paid'),
                 ('invoice_id', '=', False)])

    @api.depends('prescription_ids')
    def _compute_prescription_count(self):
        for rec in self:
            prescription_count = self.env['hospital.prescription'].search_count([('case_id', '=', rec.id)])
            rec.prescription_count = prescription_count
        return True

    @api.depends('room_ids')
    def _compute_admit_count(self):
        for rec in self:
            admit_count = self.env['room.manage'].search_count([('case_id', '=', rec.id)])
            rec.admit_count = admit_count
        return True

    @api.depends('patient_report_ids')
    def _compute_report_count(self):
        for rec in self:
            report_count = self.env['patient.report'].search_count([('case_id', '=', rec.id)])
            rec.patient_report_count = report_count
        return True

    @api.depends('surgery_ids')
    def _compute_surgery_count(self):
        for rec in self:
            surgery_count = self.env['hospital.surgery'].search_count([('case_id', '=', rec.id)])
            rec.surgery_count = surgery_count
        return True

    def compute_invoice_count(self):
        for rec in self:
            case_invoice = self.env['case.invoice'].search(
                [('case_id', '=', self.id), ('invoice_id', '!=', False)]).mapped(
                'invoice_id').mapped('id')
            report_invoices = self.env['patient.report'].search(
                [('case_id', '=', self.id), ('invoice_id', '!=', False)]).mapped('invoice_id').mapped('id')
            rec.invoice_count = len(case_invoice + report_invoices)

    def action_create_prescription(self):
        context = {
            'default_case_id': self.id,
        }
        return {
            'type': 'ir.actions.act_window',
            'name': _('Prescription'),
            'res_model': 'hospital.prescription',
            'context': context,
            'view_mode': 'form',
            'target': 'new'
        }

    def action_prescription(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Prescriptions',
            'res_model': 'hospital.prescription',
            'domain': [('case_id', '=', self.id)],
            'context': {'default_case_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    def action_patient_report_count(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Patient Reports',
            'res_model': 'patient.report',
            'domain': [('case_id', '=', self.id)],
            'context': {'default_case_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    def action_surgeries(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Surgeries',
            'res_model': 'hospital.surgery',
            'domain': [('case_id', '=', self.id)],
            'context': {'default_case_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    def action_admit_details(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Rooms',
            'res_model': 'room.manage',
            'domain': [('case_id', '=', self.id)],
            'context': {'default_case_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    def action_view_medical_bill(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Pending Medical Bills',
            'res_model': 'case.invoice',
            'domain': [('case_id', '=', self.id), '|', ('invoice_id.payment_state', '!=', 'paid'),
                       ('invoice_id', '=', False)],
            'context': {'default_case_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    def action_view_medical_invoice(self):
        case_invoice = self.env['case.invoice'].search([('case_id', '=', self.id), ('invoice_id', '!=', False)]).mapped(
            'invoice_id').mapped('id')
        report_invoices = self.env['patient.report'].search(
            [('case_id', '=', self.id), ('invoice_id', '!=', False)]).mapped('invoice_id').mapped('id')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoices',
            'res_model': 'account.move',
            'domain': [('id', 'in', case_invoice + report_invoices)],
            'context': {'create': False},
            'view_mode': 'list,form',
            'target': 'current'
        }

    # Scheduler
    @api.model
    def validate_appointment_status(self):
        today = fields.Date.today()
        cases_records = self.env["patient.case"].sudo().search([('state', '=', 'draft')])
        for rec in cases_records:
            if rec.appointment_date.date() < today:
                rec.write({'state': 'cancel'})


class CaseInvoice(models.Model):
    _name = 'case.invoice'
    _description = "Case Invoice"

    case_id = fields.Many2one('patient.case', string="Case")
    product_id = fields.Many2one('product.product', string="Service Type")
    name = fields.Char(string="Invoice For")
    date = fields.Date(string="Date")
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')
    amount = fields.Monetary(string="Amount")
    desc = fields.Text(string="Description")
    from_case = fields.Boolean()
    invoice_id = fields.Many2one('account.move', string="Invoice")
    payment_state = fields.Selection(related="invoice_id.payment_state", string="Payment State")
    patient_id = fields.Many2one('hospital.patient', string='Patient')

    def unlink(self):
        for rec in self:
            if rec.invoice_id.state == "posted":
                raise ValidationError(_("It is prohibited for you to remove a posted invoice."))
            return super(CaseInvoice, self).unlink()

    def action_create_invoice(self):
        invoice_id = self.env['account.move'].create({
            'partner_id': self.case_id.patient_id.contact_id.id,
            'move_type': 'out_invoice',
            'case_id': self.case_id.id,
            'invoice_date': self.date,
            'invoice_line_ids': [(0, 0, {
                'product_id': self.product_id.id,
                'name': self.desc if self.desc else self.name,
                'quantity': 1,
                'price_unit': self.amount,
            })]
        })
        self.invoice_id = invoice_id.id


class MedicalTreatment(models.Model):
    _name = 'medical.treatment'
    _description = 'Medical Treatment that Provided by Doctor'

    type_id = fields.Many2one('treatment.type', string='Type')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')
    charges = fields.Monetary(string='Charges', store=True)
    description = fields.Char(string='Descriptions')
    precautions = fields.Char(string='Precautions')
    case_id = fields.Many2one('patient.case')
    charges_added = fields.Boolean()

    def action_add_to_bill(self):
        amount = 0.0
        desc = "Treatment Charges" + "\n"
        for rec in self:
            if not rec.charges_added:
                amount = amount + rec.charges
                desc = desc + " -> " + str(rec.type_id.title) + " - " + str(rec.charges) + " " + str(
                    rec.currency_id.symbol) + "\n"
                rec.charges_added = True
        if amount > 0:
            self.env['case.invoice'].create({
                'product_id': self.env.ref('tk_hospital_management.treatment_product_1').id,
                'case_id': self.case_id.id,
                'date': fields.Date.today(),
                'name': 'Treatment',
                'desc': desc,
                'amount': amount,
                'from_case': True
            })

    @api.onchange('type_id')
    def _onchange_charge(self):
        for rec in self:
            if rec.type_id:
                rec.charges = rec.type_id.charges
            else:
                rec.charges = 0.0


class TreatmentType(models.Model):
    _name = 'treatment.type'
    _description = 'Treatment Type'
    _rec_name = 'title'

    title = fields.Char(string='Title')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')
    charges = fields.Monetary(string='Charges')
