# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models, fields, api


class HospitalSurgery(models.Model):
    _name = 'hospital.surgery'
    _description = 'Patient Surgery and Room Management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'surgery_id'

    # Fields
    stage = fields.Selection([('draft', 'Draft'),
                              ('in_progress', 'In Progress'),
                              ('done', 'Complete'),
                              ('cancel', 'Cancel')], default='draft')
    surgery_code = fields.Char(
        string='Code', required=True, readonly=True, default=lambda self: ('New'))
    surgery_id = fields.Many2one(
        'surgery.details', string='Surgery', required=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    surgery_charge = fields.Monetary(
        related='surgery_id.charge', string='Estimated Cost')
    description = fields.Char(string='Description')
    schedule_date = fields.Datetime(string='Schedule Date')
    start_date = fields.Datetime(string='Start Time')
    end_date = fields.Datetime(string='End Time')
    surgery_type = fields.Selection([('immediate', 'Immediate'),
                                     ('urgent', 'Urgent'),
                                     ('expedited', 'Expedited'),
                                     ('elective', 'Elective')],
                                    string='Urgency', required=True, default='elective')
    agreement = fields.Binary(string='Agreement')
    agreement_name = fields.Char(string='File Name')

    # Relational Field
    case_id = fields.Many2one('patient.case', string='Patient', domain=[
        ('state', '!=', 'done')], required=True)
    age = fields.Integer(related='case_id.patient_id.age', string='Age')
    doctor_id = fields.Many2one(
        'hospital.staff', string='Surgeon', required=True, domain=[('staff', '=', 'doctor')])
    supportive_doctor_ids = fields.Many2many('hospital.staff', string='Supportive Doctors',
                                             domain=[('staff', '=', 'doctor')])
    nurse_ids = fields.Many2many('hospital.staff', 'hospital_nurse_surgery_rel', 'nurse_id', 'surgery_id',
                                 string='Nurses', domain=[('staff', '=', 'nurse')])
    tag_ids = fields.Many2many('surgeries.tag', string="Tags")
    is_invoiced = fields.Boolean(default=False)
    invoice_id = fields.Many2one('account.move', string="Invoice")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('surgery_code', ('New')) == ('New'):
                vals['surgery_code'] = self.env['ir.sequence'].next_by_code(
                    'hospital.surgery') or ('New')
        res = super(HospitalSurgery, self).create(vals_list)
        return res

    def action_in_progress(self):
        for rec in self:
            rec.stage = 'in_progress'
        return True

    def action_complete(self):
        for rec in self:
            rec.stage = 'done'
            desc = "Surgery Charges " + "\n" + " -> Surgery : " + str(rec.surgery_id.name) + " - " + str(
                rec.surgery_charge) + " " + str(rec.currency_id.symbol)
            invoice_id = self.env['account.move'].create({
                'partner_id': rec.case_id.patient_id.contact_id.id,
                'move_type': 'out_invoice',
                'case_id': rec.case_id.id,
                'surgery_id': rec.id,
                'invoice_date': fields.Date.today(),
                'invoice_line_ids': [(0, 0, {
                    'product_id': self.env.ref('tk_hospital_management.surgery_product_1').id,
                    'name': desc,
                    'quantity': 1,
                    'price_unit': rec.surgery_charge,
                })]
            })
            self.invoice_id = invoice_id.id
            self.env['case.invoice'].create({
                'product_id': self.env.ref('tk_hospital_management.surgery_product_1').id,
                'case_id': rec.case_id.id,
                'date': fields.Date.today(),
                'name': 'Surgery Charges',
                'desc': desc,
                'invoice_id': invoice_id.id,
                'amount': rec.surgery_charge,
                'from_case': True
            })
            rec.is_invoiced = True

    def action_cancel(self):
        for rec in self:
            rec.stage = 'cancel'
        return True


class SurgeryDetails(models.Model):
    _name = 'surgery.details'
    _description = 'Surgery Details'

    name = fields.Char(string='Surgery', required=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    duration = fields.Char(string='Surgery Duration')
    charge = fields.Monetary(string='Charges', required=True)


class SurgeriesTags(models.Model):
    _name = 'surgeries.tag'
    _description = 'Information about Surgeries'
    _rec_name = 'tags'

    tags = fields.Char(string=' Surgery Tag')
    color = fields.Integer(string='Color')
