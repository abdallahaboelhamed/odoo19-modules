# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class PatientReport(models.Model):
    _name = 'patient.report'
    _description = 'For Creating Many Report'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'case_id'

    lab_technician_id = fields.Many2one('res.users', string='Lab Technician', domain=lambda self: [
        ('group_ids', 'in', self.env.ref('tk_hospital_management.hospital_lab_technician').id)])
    case_id = fields.Many2one('patient.case', string='Patient', required=True)
    date = fields.Date(string='Date', default=fields.Date.today)
    report_id = fields.Many2one(
        'medical.report', string='Report', required=True)
    document = fields.Binary(string='Documents')
    file_name = fields.Char(string='File Name')
    invoice_id = fields.Many2one('account.move', string="Invoice")
    # Currency
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    price = fields.Monetary(related='report_id.price', string='Price')
    report_count = fields.Integer(
        string='Report Count', compute='_compute_report_count')
    stages = fields.Selection([('draft', "New"), ('in_progress', "In Progress"), ('complete', "Complete"),
                               ('cancel', "Cancel")], default='draft')

    def unlink(self):
        for rec in self:
            if rec.stages in ['in_progress', 'complete']:
                raise ValidationError(_('You are not allowed to delete records in progress or complete stages.'))
            return super(PatientReport, self).unlink()

    def action_progress(self):
        self.stages = 'in_progress'

    def action_create_invoice(self):
        invoice_id = self.env['account.move'].create({
            'partner_id': self.case_id.patient_id.contact_id.id,
            'move_type': 'out_invoice',
            'invoice_date': self.date,
            'invoice_line_ids': [(0, 0, {
                'product_id': self.env.ref('tk_hospital_management.report_product_1').id,
                'name': self.report_id.name,
                'quantity': 1,
                'price_unit': self.price,
            })]
        })
        self.invoice_id = invoice_id.id
        self.stages = 'complete'

    def action_cancel(self):
        self.stages = 'cancel'
