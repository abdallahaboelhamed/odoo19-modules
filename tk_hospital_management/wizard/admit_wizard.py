# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models, fields, api


class AdmitPatientWizard(models.TransientModel):
    _name = 'admit.wizard'
    _description = 'For Admitting Wizard in Ward and Change Stage'

    case_id = fields.Many2one('patient.case', string='Patient')
    patient_id = fields.Many2one(
        related='case_id.patient_id', string='Patient ')
    room_id = fields.Many2one('hospital.room', string='Room',
                              required=True)
    bed_id = fields.Many2one('hospital.bed', domain="[('room_id', '=', room_id), ('stage', '=', 'free')]")
    admit_date = fields.Datetime(
        string='Admit Date', default=fields.Datetime.now)
    amount = fields.Integer(string='Payable Amount')
    nurse_id = fields.Many2one('hospital.staff',
                               string='Nurse',
                               domain="[('staff','=','nurse')]")
    therapist_id = fields.Many2one('hospital.staff',
                                   string='Therapist',
                                   domain="[('staff','=','therapist')]")

    @api.model
    def default_get(self, fields):
        res = super(AdmitPatientWizard, self).default_get(fields)
        active_id = self._context.get('active_id')
        res['case_id'] = active_id
        return res

    @api.onchange('room_id')
    def set_(self):
        for rec in self:
            if rec.room_id:
                rec.amount = rec.room_id.charge

    def admit_action(self):
        self.case_id.is_admit = True
        self.bed_id.stage = 'book'

        data = {
            'case_id': self.case_id.id,
            'room_id': self.room_id.id,
            'admit_date': self.admit_date,
            'amount': self.amount,
            'nurse_id': self.nurse_id.id,
            'therapist_id': self.therapist_id.id,
            'bed_id': self.bed_id.id
        }
        self.env['room.manage'].create(data)
        return True
