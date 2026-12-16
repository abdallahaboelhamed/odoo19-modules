# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, api


class NewAppointment(models.TransientModel):
    _name = 'appointment.wizard'
    _description = 'For creating New Appointment Using Wizard in patient'

    patient_id = fields.Many2one('hospital.patient', string='Patient')
    appointment_time = fields.Datetime(
        string='Time', default=fields.Datetime.now)
    days_availability_ids = fields.Many2many(
        'hospital.staff', compute="compute_staff_availability")
    doctor_id = fields.Many2one(
        'hospital.staff', string='Doctor', domain="[('id','in',days_availability_ids)]")
    message = fields.Text(compute="_compute_message")

    @api.model
    def default_get(self, fields):
        res = super(NewAppointment, self).default_get(fields)
        active_id = self._context.get('active_id')
        res['patient_id'] = active_id
        dt = res.get('appointment_time')
        if dt:
            day = (dt.strftime('%A')).lower()
            default_doctor_id = self.env['hospital.patient'].browse(active_id).primary_doctor_id.id
            doctor = self.env['hospital.staff'].sudo().search([('id', '=', default_doctor_id), (day, '=', True)])
            if doctor:
                res['doctor_id'] = doctor.id
        return res

    @api.depends('appointment_time')
    def compute_staff_availability(self):
        for rec in self:
            ids = []
            if rec.appointment_time:
                dt = rec.appointment_time
                day = (dt.strftime('%A')).lower()
                ids = self.env['hospital.staff'].sudo().search(
                    [('staff', '=', 'doctor'), (day, '=', True)]).mapped('id')
            rec.days_availability_ids = ids

    @api.onchange('appointment_time')
    def onchange_appointment_time(self):
        if self.appointment_time:
            if self.doctor_id.id not in self.days_availability_ids.ids:
                self.doctor_id = False

    @api.depends('appointment_time', 'patient_id')
    def _compute_message(self):
        for rec in self:
            msg = ""
            if rec.patient_id and rec.appointment_time and rec.patient_id.primary_doctor_id:
                if rec.patient_id.primary_doctor_id.id not in rec.days_availability_ids.ids:
                    msg = f"{rec.patient_id.patient_name}'s Primary care doctor - {rec.patient_id.primary_doctor_id.name} is not available on {rec.appointment_time.date()}"
            rec.message = msg

    def set_appointment(self):
        data = {
            'patient_id': self.patient_id.id,
            'appointment_date': self.appointment_time,
            'doctor_id': self.doctor_id.id
        }
        self.env['patient.case'].create(data)

        state_record = {
            'state': 'draft',
        }
        self.patient_id.write(state_record)

        return True
