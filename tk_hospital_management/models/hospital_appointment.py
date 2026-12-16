from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class HospitalAppointment(models.Model):
    _name = 'hospital.appointment'
    _description = 'Appointment For Patients'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "appointment_seq"

    appointment_seq = fields.Char("Appointment No.")
    name = fields.Char(string='Patient Name')
    phone = fields.Char(string='Phone')
    email = fields.Char(string='Email')
    message = fields.Text(string='Message')
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed Appointment'), ('cancel', 'Cancel')],
                             default='draft')
    case_id = fields.Many2one('patient.case', string="Case No.")
    patient_id = fields.Many2one('hospital.patient', string="Patient")

    @api.model_create_multi
    def create(self, vals):
        for data_list in vals:
            if data_list.get('appointment_seq', 'New') == 'New':
                data_list['appointment_seq'] = self.env['ir.sequence'].next_by_code('hospital.appointment.seq') or 'New'
        res = super(HospitalAppointment, self).create(vals)
        return res

    def unlink(self):
        for rec in self:
            if rec.state == 'confirmed':
                raise ValidationError(_('When an appointment is confirmed, you are not permitted to delete it.'))
            return super(HospitalAppointment, self).unlink()

    def action_cancel(self):
        self.write({
            'state': 'cancel'
        })

    def action_reset_to_draft(self):
        self.write({
            'state': 'draft'
        })

    def action_patient_view(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Patient',
            'res_model': 'hospital.patient',
            'res_id': self.patient_id.id,
            'view_mode': 'form',
            'target': 'current'
        }

    def action_case_view(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Case',
            'res_model': 'patient.case',
            'res_id': self.case_id.id,
            'view_mode': 'form',
            'target': 'current'
        }

    @api.model
    def cancel_appointment_schedular(self):
        today = fields.Date.today()
        cancellation_days = int(self.env['ir.config_parameter'].sudo().get_param(
            'tk_hospital_management.appointment_cancel_days') or 0)
        if not cancellation_days:
            return
        for rec in self.sudo().search([('state', '=', 'draft')]):
            if (today - rec.create_date.date()).days > cancellation_days:
                rec.write({'state': 'cancel'})
