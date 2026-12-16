# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class HospitalStaff(models.Model):
    _name = 'hospital.staff'
    _description = 'Registration For hospital staff employee,doctor,nurse,therapist'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    # Common Field --------------------------------------------
    name = fields.Char(string='Name', size=40, required=True)
    avatar = fields.Image(string='Image')
    date_of_brith = fields.Date(string='Birth Date')
    gender = fields.Selection([('m', 'Male'),
                               ('f', 'Female'), ('o', 'Other')],
                              string='Gender')
    phone_no = fields.Char(string='Work Mobile', size=13, required=True)
    email = fields.Char(string='Work Email')
    staff = fields.Selection([('doctor', 'Doctor'),
                              ('therapist', 'Therapist'),
                              ('nurse', 'Nurse'),
                              ('employee', 'Support Staff')],
                             string='Staff')

    zip = fields.Char(string='Pin Code', size=6)
    street = fields.Char(string='Street1')
    street2 = fields.Char(string='Street2')
    city = fields.Char(string='City')
    country_id = fields.Many2one('res.country', 'Country')
    state_id = fields.Many2one(
        "res.country.state", string='State ', readonly=False, store=True,
        domain="[('country_id', '=?', country_id)]")

    degrees = fields.Char(string='Degrees')
    license = fields.Char(string='Licence #', size=7)
    consultancy_type = fields.Selection([('residential', 'Residential'),
                                         ('Hospital', 'Hospital')],
                                        string='Consultancy Type')

    graduation_institute = fields.Char(string='Graduation Institute')
    related_partner_id = fields.Many2one('res.partner', string='Related Partner')

    # Doctor
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    consultancy_charge = fields.Monetary(string='Consultancy Charges')
    sunday = fields.Boolean(string="Sunday")
    monday = fields.Boolean(string="Monday")
    tuesday = fields.Boolean(string="Tuesday")
    wednesday = fields.Boolean(string="Wednesday")
    thursday = fields.Boolean(string="Thursday")
    friday = fields.Boolean(string="Friday")
    saturday = fields.Boolean(string="Saturday")

    # Nurse

    # Therapist
    specification = fields.Char(string='Specification')

    # Employee
    age = fields.Char(string='Age')

    # Relational Field Doctor
    patient_count = fields.Integer(
        string='Patient Count', compute='_compute_patient_count')
    surgery_count = fields.Integer(
        string='Surgery Count', compute='_compute_surgery_count')

    # Relational Field Nurse
    nurse_patient_count = fields.Integer(compute='_compute_nurse_patient_count')

    # Relational Field Therapist
    therapist_patient_count = fields.Integer(compute='_compute_therapist_patient_count')

    # Relational Field Employee

    # Create, Unlink, Name_tag
    @api.depends('staff', 'name', 'degrees')
    def _compute_display_name(self):
        for rec in self:
            if rec.staff == 'employee':
                rec.display_name = '%s' % rec.name
            else:
                rec.display_name = '%s - %s' % (rec.name, rec.degrees)

    def unlink(self):
        for rec in self:
            if rec.surgery_count > 0:
                raise ValidationError(
                    _("Deleting a doctor's record that is connected to a patient's record is prohibited."))
            return super(HospitalStaff, self).unlink()

    # Depends, Onchange, Constrain
    def _compute_patient_count(self):
        for rec in self:
            patient_count = self.env['patient.case'].search_count(
                [('doctor_id', '=', rec.id), ('state', 'in', ['in_consultation', 'confirm'])])
            rec.patient_count = patient_count
        return True

    def _compute_surgery_count(self):
        for rec in self:
            count = self.env['hospital.surgery'].search_count(
                [('doctor_id', '=', rec.id)])
            rec.surgery_count = count
        return True

    def _compute_nurse_patient_count(self):
        for rec in self:
            count = self.env['room.manage'].search_count(
                [('nurse_id', '=', rec.id)])
            rec.nurse_patient_count = count
        return True

    def _compute_therapist_patient_count(self):
        for rec in self:
            count = self.env['room.manage'].search_count(
                [('therapist_id', '=', rec.id)])
            rec.therapist_patient_count = count
        return True

    @api.onchange('related_partner_id')
    def _onchange_related_partner_id(self):
        for rec in self:
            if rec.related_partner_id:
                rec.avatar = rec.related_partner_id.image_1920
                rec.phone_no = rec.related_partner_id.phone
                rec.email = rec.related_partner_id.email
                rec.street = rec.related_partner_id.street
                rec.street2 = rec.related_partner_id.street2
                rec.city = rec.related_partner_id.city
                rec.state_id = rec.related_partner_id.state_id
                rec.country_id = rec.related_partner_id.country_id
                rec.zip = rec.related_partner_id.zip

    # Smart Button
    def action_view_patient(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Patient Cases',
            'res_model': 'patient.case',
            'domain': [('doctor_id', '=', self.id), ('state', 'in', ['in_consultation', 'confirm'])],
            'view_mode': 'list,form,calendar',
            'target': 'current'
        }

    def action_view_patient_nurse(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Patients',
            'res_model': 'room.manage',
            'domain': [('nurse_id', '=', self.id)],
            'context': {'default_nurse_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    def action_view_patient_therapist(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Patients',
            'res_model': 'room.manage',
            'domain': [('therapist_id', '=', self.id)],
            'context': {'default_therapist_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    def action_view_surgeries(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Surgeries',
            'res_model': 'hospital.surgery',
            'domain': [('doctor_id', '=', self.id)],
            'context': {'default_doctor_id': self.id},
            'view_mode': 'calendar,list,form',
            'target': 'current'
        }
