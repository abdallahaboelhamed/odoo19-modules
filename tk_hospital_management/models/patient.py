# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import calendar
import datetime
from datetime import timedelta, datetime
from datetime import date
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


def find_current_quarter_date():
    now = datetime.now()
    quarter = f'q{(now.month - 1) // 3 + 1}'
    if quarter == 'q1':
        start = now.replace(day=1, month=1)
        end = now.replace(day=1, month=4)
    elif quarter == 'q2':
        start = now.replace(day=1, month=4)
        end = now.replace(day=1, month=7)
    elif quarter == 'q3':
        start = now.replace(day=1, month=7)
        end = now.replace(day=1, month=10)
    else:
        start = now.replace(day=1, month=10)
        end = now.replace(day=1, month=1, year=now.year + 1)
    return start, end


def get_date(date_filter):
    today = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
    if date_filter == 'today':
        end = today + timedelta(1)
        start = today
    elif date_filter == 'yesterday':
        end = today
        start = end - timedelta(1)
    elif date_filter == 'this_week':
        start = today - timedelta(days=datetime.today().weekday())
        end = start + timedelta(7)
    elif date_filter == 'this_month':
        start = today.replace(day=1)
        if start.month == 12:
            month = 1
        else:
            month = start.month + 1
        end = start.replace(month=month)
    elif date_filter == 'this_year':
        start = today.replace(day=1, month=1)
        end = start.replace(day=31, month=12)
    elif date_filter == 'this_quarter':
        start, end = find_current_quarter_date()
    else:
        start = today.replace(day=1, month=1, year=today.year - 1)
        end = start.replace(day=31, month=12)
    data = (start, end)
    return data


class PatientDetails(models.Model):
    _name = 'hospital.patient'
    _description = 'For Registration patient and crete appointment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'seq_no'

    # fields-------------------------------------
    seq_no = fields.Char(string='Patient-No', readonly=True,
                         copy=False, index=True, default=lambda self: 'New')
    patient_name = fields.Char(string='Name', required=True, size=40)
    gender = fields.Selection([('m', 'Male'),
                               ('f', 'Female'), ('o', 'Other')],
                              string='Gender')
    phone_no = fields.Char(string='Phone', required=True, size=13)
    email = fields.Char(string='Email')
    birthdate = fields.Date(string="Birthdate")
    age = fields.Integer(string='Age', compute='_compute_birthdate')
    state = fields.Selection([('draft', 'Draft'),
                              ('in_consultation', 'Active'),
                              ('done', 'Close')],
                             string='State ', default='draft', required=True)

    contact_state = fields.Boolean(string='Contact State')
    appointment_state = fields.Boolean(string='Appointment State')

    # Currency
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')

    # Address
    zip = fields.Char(string='Pin Code', size=6)
    street = fields.Char(string='Street1')
    street2 = fields.Char(string='Street2')
    city = fields.Char(string='City')
    country_id = fields.Many2one('res.country', 'Country')
    state_id = fields.Many2one(
        "res.country.state", string='State', readonly=False, store=True,
        domain="[('country_id', '=?', country_id)]")
    medical_history = fields.Html()

    # General Information
    height = fields.Char(string="Height")
    weight = fields.Char(string="Weight")
    blood_group = fields.Selection([('a+', 'A+'),
                                    ('a-', 'A-'),
                                    ('b+', 'B+'),
                                    ('b-', 'B-'),
                                    ('o+', 'O+'),
                                    ('o-', 'O-'),
                                    ('ab+', 'AB+'),
                                    ('ab-', 'AB-')],
                                   string='Blood Group')

    # Followups
    followups = fields.Text(string='Followup Description')
    case_ids = fields.One2many('patient.case', 'patient_id', string='Cases')
    nurse_id = fields.Many2one(
        'hospital.staff', string='Nurse', domain="[('staff','=','nurse')]")
    therapist_id = fields.Many2one(
        'hospital.staff', string='Therapist', domain="[('staff','=','therapist')]")
    contact_id = fields.Many2one(
        'res.partner', string='Contact', domain="[('is_patient','=','True')]")
    primary_doctor_id = fields.Many2one('hospital.staff', domain="[('staff', '=', 'doctor')]",
                                        string="Primary Care Doctor")

    # Counts
    cases_count = fields.Integer(
        string='Case Count', compute='_compute_case_count')
    surgery_count = fields.Integer(
        string='Appointment Count', compute='_compute_surgery_count')
    prescription_count = fields.Integer(
        string='Prescription Count', compute='_compute_prescription_count')
    patient_report_count = fields.Integer(
        string='Report Count', compute='_compute_report_count')
    invoice_count = fields.Integer(
        string='Invoice Count', compute='_compute_invoice_count')

    # New Fields
    nationality = fields.Char(string="Nationality")
    passport_number = fields.Char(string="Passport Number")
    government_identity = fields.Char(string="Government Identity")
    occupation = fields.Char(string="Occupation")
    marital_status = fields.Selection([('married', 'Married'), ('single', 'Single')], string="Marital Status")

    def unlink(self):
        for rec in self:
            if rec.invoice_count > 0:
                raise ValidationError(
                    _('A patient record that contains a transaction history cannot be deleted.'))
            return super(PatientDetails, self).unlink()

    # Create, Unlink, Name_tag Method
    @api.model_create_multi
    def create(self, vals):
        for vals_list in vals:
            if vals_list.get('seq_no', 'New') == 'New':
                vals_list['seq_no'] = self.env['ir.sequence'].next_by_code(
                    'hospital.seq.patient') or 'New'
        res = super(PatientDetails, self).create(vals)
        for rec in res:
            data = {
                'patient_id': rec.id,
                'is_patient': True,
                'name': rec.patient_name,
                'email': rec.email,
                'phone': rec.phone_no,
                'street': rec.street,
                'street2': rec.street2,
                'city': rec.city,
                'state_id': rec.state_id.id,
                'zip': rec.zip,
                'country_id': rec.country_id.id
            }
            contact_id = self.env['res.partner'].create(data)
            rec['contact_id'] = contact_id.id
            rec['contact_state'] = True
        return res

    @api.depends('seq_no', 'patient_name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = '%s - %s' % (rec.seq_no, rec.patient_name)

    @api.depends('birthdate')
    def _compute_birthdate(self):
        today = fields.Date.today()
        for rec in self:
            if rec.birthdate:
                age = today.year - rec.birthdate.year
                if today.month < rec.birthdate.month or (
                        today.month == rec.birthdate.month and today.day < rec.birthdate.day):
                    age -= 1
                rec.age = age
            else:
                rec.age = 0

    @api.depends('case_ids')
    def _compute_case_count(self):
        for rec in self:
            case_count = self.env['patient.case'].search_count(
                [('patient_id', '=', rec.id)])
            rec.cases_count = case_count
        return True

    @api.depends('case_ids')
    def _compute_surgery_count(self):
        for rec in self:
            case_ids = self.env['patient.case'].search(
                [('patient_id', '=', rec.id)]).mapped('id')
            count = self.env['hospital.surgery'].search_count(
                [('case_id', 'in', case_ids)])
            rec.surgery_count = count
        return True

    @api.depends('case_ids')
    def _compute_prescription_count(self):
        for rec in self:
            case_ids = self.env['patient.case'].search(
                [('patient_id', '=', rec.id)]).mapped('id')
            cases_count = self.env['hospital.prescription'].search_count(
                [('case_id', 'in', case_ids)])
            rec.prescription_count = cases_count
        return True

    @api.depends('case_ids')
    def _compute_report_count(self):
        for rec in self:
            case_ids = self.env['patient.case'].search(
                [('patient_id', '=', rec.id)]).mapped('id')
            report_count = self.env['patient.report'].search_count(
                [('case_id', 'in', case_ids)])
            rec.patient_report_count = report_count
        return True

    @api.depends('case_ids')
    def _compute_invoice_count(self):
        for rec in self:
            invoice_count = self.env['account.move'].search_count(
                [('partner_id', '=', self.contact_id.id), ('move_type', '=', 'out_invoice')])
            rec.invoice_count = invoice_count
        return True

    # Smart Button
    def action_view_surgery(self):
        for rec in self:
            case_ids = self.env['patient.case'].search(
                [('patient_id', '=', rec.id)]).mapped('id')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Surgeries',
            'res_model': 'hospital.surgery',
            'domain': [('case_id', 'in', case_ids)],
            'view_mode': 'list',
            'target': 'current'
        }

    def action_patient_report_count(self):
        for rec in self:
            case_ids = self.env['patient.case'].search(
                [('patient_id', '=', rec.id)]).mapped('id')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Reports',
            'res_model': 'patient.report',
            'domain': [('case_id', 'in', case_ids)],
            'view_mode': 'list',
            'target': 'current'
        }

    def action_prescription_appointment(self):
        for rec in self:
            case_ids = self.env['patient.case'].search(
                [('patient_id', '=', rec.id)]).mapped('id')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Prescriptions',
            'res_model': 'hospital.prescription',
            'domain': [('case_id', 'in', case_ids)],
            'view_mode': 'list',
            'target': 'current'
        }

    def action_patient_case(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Cases',
            'res_model': 'patient.case',
            'domain': [('patient_id', '=', self.id)],
            'context': {'default_patient_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    #
    def action_invoices(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoices',
            'res_model': 'account.move',
            'domain': [('partner_id', '=', self.contact_id.id), ('move_type', '=', 'out_invoice')],
            'view_mode': 'list',
            'target': 'current'
        }


# Inherit
class ContactPatient(models.Model):
    _inherit = 'res.partner'

    patient_id = fields.Many2one('hospital.patient', string='Patient')
    is_patient = fields.Boolean(string='Patient ')


class PatientProduct(models.Model):
    _inherit = 'product.product'

    is_medicine = fields.Boolean(string='Medicine')

    medicine_form = fields.Selection([('liquid', 'Liquid'),
                                      ('tablet', 'Tablet'),
                                      ('capsules', 'Capsules'),
                                      ('suppositories', 'Suppositories'),
                                      ('drops', 'Drops'),
                                      ('inhalers', 'Inhalers'),
                                      ('injections', 'Injections'),
                                      ('patches', 'Patches')],
                                     string='Form')
    pack_size = fields.Char(string='Pack Size')
