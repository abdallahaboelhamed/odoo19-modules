# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, api


class HospitalMaintenance(models.Model):
    _name = 'hospital.maintenance'
    _description = 'Details About any type of Maintenance'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'seq_no'

    seq_no = fields.Char(string='Maintainable-No', readonly=True,
                         copy=False, index=True, default=lambda self: 'New')
    type = fields.Selection(
        [('room', 'Cleaning'), ('electrical', 'Electrical'),
         ('equipment', 'Equipment'), ('other', 'Other')],
        string='Type')

    description = fields.Char(string='Description')
    supplier_id = fields.Many2one('res.partner', string='Supplier', domain=[
        ('supplier_rank', '!=', 0)])
    view_bill = fields.Integer(string="Bill", compute='_compute_view_bill')
    bill_ids = fields.One2many(
        'account.move', 'maintenance_id', string='Bills')
    maintenance_date = fields.Date(string='Date')
    stage = fields.Selection(
        [('requested', 'Requested'), ('close', 'Close'), ('cancel', 'Cancel')], string='Stage', default='requested')
    days_availability_ids = fields.Many2many(
        'hospital.staff', compute="compute_staff_availability")
    cleaner_id = fields.Many2one(
        'hospital.staff', string="Cleaner", domain="[('id','in',days_availability_ids)]")

    @api.depends('maintenance_date')
    def compute_staff_availability(self):
        for rec in self:
            ids = []
            if rec.maintenance_date:
                dt = rec.maintenance_date
                day = (dt.strftime('%A')).lower()
                ids = self.env['hospital.staff'].sudo().search(
                    [('staff', '=', 'employee'), (day, '=', True)]).mapped('id')
            rec.days_availability_ids = ids

    @api.model_create_multi
    def create(self, vals):
        for vals_list in vals:
            if vals_list.get('seq_no', 'New') == 'New':
                vals_list['seq_no'] = self.env['ir.sequence'].next_by_code(
                    'hospital.maintenance') or 'New'
        res = super(HospitalMaintenance, self).create(vals)
        return res

    def action_cancel(self):
        self.stage = 'cancel'

    def action_bill(self):
        data = {
            'partner_id': self.supplier_id.id,
            'date': fields.Date.today(),
            'move_type': 'in_invoice',
            'maintenance_id': self.id
        }
        supplier_id = self.env['account.move'].sudo().create(data)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Bill',
            'res_model': 'account.move',
            'res_id': supplier_id.id,
            'view_mode': 'form',
            'target': 'current'
        }

    def action_view_bill(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Bills',
            'res_model': 'account.move',
            'domain': [('maintenance_id', '=', self.id)],
            'context': {'default_maintenance_id': self.id},
            'view_mode': 'list,form',
            'target': 'current'
        }

    @api.depends('bill_ids')
    def _compute_view_bill(self):
        for rec in self:
            count = self.env['account.move'].search_count(
                [('maintenance_id', '=', rec.id)])
            rec.view_bill = count

    def action_close(self):
        for rec in self:
            rec.stage = 'close'
        return True


class BillInherit(models.Model):
    _inherit = 'account.move'

    maintenance_id = fields.Many2one(
        'hospital.maintenance', string='Maintenance')
