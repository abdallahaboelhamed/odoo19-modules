# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class HospitalPrescription(models.Model):
    _name = 'hospital.prescription'
    _description = 'Hospital prescription Details'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'prescription_no'

    prescription_no = fields.Char(
        string='Prescription No.', required=True, readonly=True, default=lambda self: ('New'))
    pharmacist_id = fields.Many2one('res.users', string='Pharmacist', domain=lambda self: [
        ('group_ids', 'in', self.env.ref('tk_hospital_management.hospital_pharmacist').id)])
    case_id = fields.Many2one('patient.case', string='Case', domain=[
        ('state', '=', 'in_consultation')], required=True)
    patient_id = fields.Many2one('res.partner', related='case_id.patient_id.contact_id', string='Patient')
    phone = fields.Char(related='patient_id.phone')
    email = fields.Char(related='patient_id.email')
    doctor_id = fields.Many2one(related='case_id.doctor_id', string='Doctor')
    prescription_date = fields.Date(string='Date', default=fields.Date.today)
    prescription_line_ids = fields.One2many(
        'prescription.line', 'prescription_id', string='Prescription Lines')
    stage = fields.Selection(
        [('draft', 'Draft'), ('done', 'Done'), ('cancel', 'Cancel')], string='Stage', default='draft')
    sale_order_id = fields.Many2one('sale.order', string="Sale Order")
    medicament_group_ids = fields.Many2many('medicament.group', string="Medicament Group")
    invoice_id = fields.Many2one('account.move', compute="_compute_invoice")
    total_amount = fields.Monetary(compute="_compute_total_amount", string='Total Amount')
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('prescription_no', _('New')) == _('New'):
                vals['prescription_no'] = self.env['ir.sequence'].next_by_code(
                    'hospital.prescription') or _('New')
        res = super(HospitalPrescription, self).create(vals_list)
        return res

    def default_get(self, fields_list):
        res = super(HospitalPrescription, self).default_get(fields_list)
        if res.get('case_id'):
            case_id = self.env['patient.case'].browse(res.get('case_id'))
            disease_ids = case_id.disease_ids.ids
            disease_template = self.env['medicament.group'].search([('disease_id', 'in', disease_ids)]).mapped('id')
            res['medicament_group_ids'] = [(6, 0, disease_template)]
        return res

    def unlink(self):
        for rec in self:
            if rec.stage == 'done':
                raise ValidationError(_('You are not allowed to delete a prescription record in the done stage.'))
            return super(HospitalPrescription, self).unlink()

    @api.depends('prescription_line_ids')
    def _compute_total_amount(self):
        for rec in self:
            total = 0.0
            for data in rec.prescription_line_ids:
                total += data.taxed_price
            rec.total_amount = total

    @api.onchange('medicament_group_ids')
    def onchange_medicament_group(self):
        lines = []
        self.prescription_line_ids = [(5, 0, 0)]
        for record in self.medicament_group_ids:
            for rec in record.medicine_line_ids:
                lines.append((0, 0, {
                    'product_id': rec.medicine_id.id,
                    'prescription_id': self.id,
                    'intake_ids': rec.intake_ids.ids,
                    'frequency': rec.frequency,
                }))
        self.prescription_line_ids = lines

    @api.depends('sale_order_id')
    def _compute_invoice(self):
        for rec in self:
            invoice = self.env['account.move'].sudo().search([('prescription_id', '=', rec.id)], limit=1)
            rec.invoice_id = invoice.id

    def action_cancel(self):
        self.write({
            'stage': 'cancel'
        })

    def action_create_sale_order(self):
        sale_order_id = self.env['sale.order'].sudo().create({
            'partner_id': self.case_id.patient_id.contact_id.id,
            'date_order': fields.Datetime.now(),
            'prescription_id': self.id,
            'order_line': [(0, 0, {
                'product_id': medicine.product_id.product_variant_id.id,
                'product_uom_qty': medicine.quantity,
                'price_unit': medicine.price,
                'name': medicine.product_id.name,
            }) for medicine in self.prescription_line_ids],
        })
        self.stage = 'done'
        self.sale_order_id = sale_order_id.id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale Order',
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'view_mode': 'form',
            'target': 'current'
        }

    def action_view_sale_order(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale Order',
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'view_mode': 'form',
            'target': 'current'
        }

    def action_view_invoice(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'target': 'current'
        }


class IntakeMedicine(models.Model):
    _name = 'intake.medicine'
    _description = 'Medicine Intake time'

    name = fields.Char('Intake Time', required=True)


class PrescriptionLine(models.Model):
    _name = 'prescription.line'
    _description = 'Details about Prescription'

    product_id = fields.Many2one('product.product', string='Medicine',
                                 domain="[('is_medicine','=',True)]")
    price = fields.Float(related='product_id.list_price', string='Unit Price')
    tax_ids = fields.Many2many('account.tax', string='Taxes')
    intake_ids = fields.Many2many(
        'intake.medicine', string='Intake Time', required=True)
    quantity = fields.Integer(string='Qty.', default=1)
    form = fields.Selection(related='product_id.medicine_form', string='Form')
    duration = fields.Integer(string='Duration(Days)', default=30)
    frequency = fields.Char(string='Frequency', default='Daily', required=True)
    prescription_id = fields.Many2one(
        'hospital.prescription', string='Prescription')
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    t_price = fields.Monetary(string="Tax excl.", compute='_compute_t_price')
    taxed_price = fields.Monetary(string='Tax incl.', compute='_computed_taxed_price')

    @api.depends('price', 'quantity')
    def _compute_t_price(self):
        for rec in self:
            rec.t_price = rec.price * rec.quantity

    @api.depends('tax_ids', 't_price')
    def _computed_taxed_price(self):
        for rec in self:
            total_tax_percent = 0.0
            for data in rec.tax_ids:
                total_tax_percent += data.amount
            tax_price = (rec.t_price * total_tax_percent) / 100
            rec.taxed_price = rec.t_price + tax_price


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    prescription_id = fields.Many2one('hospital.prescription', string="Prescription")

    def _prepare_invoice(self):
        res = super(SaleOrder, self)._prepare_invoice()
        if self.prescription_id:
            res['prescription_id'] = self.prescription_id.id
        return res


class RoomInvoiceLine(models.Model):
    _inherit = 'account.move'

    prescription_id = fields.Many2one('hospital.prescription', string='Prescription')
    case_id = fields.Many2one('patient.case', string='Case No.')
    surgery_id = fields.Many2one('hospital.surgery', string="Surgery")
