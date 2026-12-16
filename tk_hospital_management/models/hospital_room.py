# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, api, models, _
from odoo.exceptions import ValidationError


class HospitalRoom(models.Model):
    _name = 'hospital.room'
    _description = 'Room Management for Patient'
    _rec_name = 'room_no'

    # Fields
    room_no = fields.Char(string='Room No.', required=True)
    type = fields.Char(string='Type')
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    charge = fields.Monetary(string='Charges')
    bed_ids = fields.One2many('hospital.bed', 'room_id', string='Table', required=True)
    stage = fields.Selection([('free', 'Available'),
                              ('maintenance', 'Maintenance')], string='Stage', default='free', required=True)

    def action_free(self):
        for rec in self:
            rec.stage = 'free'
        return True

    def action_maintenance(self):
        for rec in self:
            rec.stage = 'maintenance'
        return True


class RoomManage(models.Model):
    _name = 'room.manage'
    _description = 'Room Management'
    _rec_name = 'room_id'

    # patient_id = fields.Many2one('hospital.patient', string='Patient', required=True)
    case_id = fields.Many2one('patient.case', string='Patient', required=True)
    room_id = fields.Many2one('hospital.room', string='Rooms', required=True)
    bed_id = fields.Many2one("hospital.bed", domain="[('room_id', '=', room_id), ('stage', '=', 'free')]")
    admit_date = fields.Datetime(string='Admit Date')
    today_date = fields.Datetime(
        string='Discharge Date', default=fields.Datetime.now)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    charge = fields.Monetary(related='room_id.charge', string='Charges/Hour')
    amount = fields.Monetary(string='Payable Amount', required=True)
    is_discharge = fields.Boolean(string='Discharged', default=False)
    nurse_id = fields.Many2one(
        'hospital.staff', string='Nurse', domain="[('staff','=','nurse')]")
    therapist_id = fields.Many2one(
        'hospital.staff', string='Therapist', domain="[('staff','=','therapist')]")

    hours = fields.Float(
        string='Hours')

    def unlink(self):
        for rec in self:
            if rec.is_discharge:
                raise ValidationError(_("It is not allowed for you to delete an invoiced record."))
            return super(RoomManage, self).unlink()

    @api.onchange('room_id')
    def set_price(self):
        for rec in self:
            if rec.room_id:
                rec.amount = rec.room_id.charge

    @api.onchange('today_date', 'admit_date')
    def compute_hours(self):
        for rec in self:
            seconds = (rec.today_date - rec.admit_date).total_seconds()
            hours = seconds / 3600
            rec.hours = hours
            rec.amount = rec.charge * hours

    def discharge_action(self):
        for rec in self:
            rec.is_discharge = True
            rec.bed_id.stage = 'free'
            desc = "Admit Charges " + "\n" + " -> Admit : Room - " + str(rec.room_id.room_no) + ", Bed -" + str(
                rec.bed_id.bed_no) + " - " + str(
                rec.amount) + " " + str(rec.currency_id.symbol)
            invoice_id = self.env['account.move'].create({
                'partner_id': rec.case_id.patient_id.contact_id.id,
                'move_type': 'out_invoice',
                'case_id': rec.case_id.id,
                'invoice_date': fields.Date.today(),
                'invoice_line_ids': [(0, 0, {
                    'product_id': self.env.ref('tk_hospital_management.room_product_1').id,
                    'name': desc,
                    'quantity': 1,
                    'price_unit': rec.amount,
                })]
            })
            self.env['case.invoice'].create({
                'product_id': self.env.ref('tk_hospital_management.room_product_1').id,
                'case_id': rec.case_id.id,
                'date': fields.Date.today(),
                'name': 'Admit Charges',
                'desc': desc,
                'invoice_id': invoice_id.id,
                'amount': rec.amount,
                'from_case': True
            })

        return True


class HospitalBed(models.Model):
    _name = 'hospital.bed'
    _description = 'Bed Management For Patient'
    _rec_name = 'bed_no'

    bed_no = fields.Char(string='Bed No.', required=True)
    room_id = fields.Many2one('hospital.room')
    stage = fields.Selection([('free', 'Available'), ('book', 'Booked')], string='Stage', default='free', required=True)
