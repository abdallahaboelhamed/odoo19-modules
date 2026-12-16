import pytz
from odoo import fields, models, api


class ConfirmAppointmentWizard(models.TransientModel):
    _name = 'confirm.appointment.wizard'
    _description = 'A wizard for confirming Appointment'

    appointment_id = fields.Many2one('hospital.appointment', string='Appointment')
    patient_name = fields.Char(related="appointment_id.name", string='Patient Name')
    gender = fields.Selection([('m', 'Male'), ('f', 'Female'), ('o', 'Other')], string='Gender')
    birthdate = fields.Date(string='Birthdate')
    phone = fields.Char(related='appointment_id.phone', string='Phone')
    email = fields.Char(related='appointment_id.email', string='Email')
    confirm_appointment_time = fields.Datetime(string="Appointment Time")
    doctor_ids = fields.Many2many('hospital.staff', compute='_get_available_doctors', string="Available Doctors")
    doctor_id = fields.Many2one('hospital.staff', domain="[('id', 'in', doctor_ids)]", string="Doctor")
    # Address
    zip = fields.Char(string='Pin Code', size=6)
    street = fields.Char(string='Street1')
    street2 = fields.Char(string='Street2')
    city = fields.Char(string='City')
    country_id = fields.Many2one('res.country', 'Country')
    state_id = fields.Many2one(
        "res.country.state", string='State', readonly=False, store=True,
        domain="[('country_id', '=?', country_id)]")
    availability = fields.Text(compute='_compute_availability')
    patient_id = fields.Many2one('hospital.patient')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    @api.model
    def default_get(self, fields):
        res = super(ConfirmAppointmentWizard, self).default_get(fields)
        active_id = self._context.get('active_id')
        res['appointment_id'] = active_id
        return res

    @api.depends('confirm_appointment_time')
    def _get_available_doctors(self):
        for rec in self:
            doctor_id = []
            if rec.confirm_appointment_time:
                day = rec.confirm_appointment_time.strftime('%A').lower()
                doctor_id = self.env["hospital.staff"].sudo().search([('staff', '=', 'doctor'), (day, '=', True)])
            rec.doctor_ids = doctor_id

    @api.depends('confirm_appointment_time', 'doctor_id')
    def _compute_availability(self):
        for rec in self:
            text = ""
            if rec.confirm_appointment_time and rec.doctor_id:
                user_timezone = pytz.timezone(self.env.user.partner_id.tz)
                case_records = self.env['patient.case'].sudo().search([('state', '=', 'draft')])
                for case in case_records:
                    appointment_datetime = case.appointment_date.astimezone(user_timezone)
                    naive_datetime = appointment_datetime.replace(tzinfo=None)
                    if case.appointment_date.date() == rec.confirm_appointment_time.date() and case.doctor_id == rec.doctor_id:
                        text = text + f"Appointment - {case.case_seq} {naive_datetime}, Doctor - {case.doctor_id.name}\n"
                if text == "":
                    rec.availability = f"No appointments booked on {rec.confirm_appointment_time.date()} for Dr.{rec.doctor_id.name}"
                else:
                    rec.availability = text
            else:
                rec.availability = ""

    def confirm_appointment(self):
        patient_data = {
            'patient_name': self.patient_name,
            'phone_no': self.phone,
            'email': self.email,
            'birthdate': self.birthdate,
            'gender': self.gender,
            'zip': self.zip,
            'street': self.street,
            'street2': self.street2,
            'city': self.city,
            'country_id': self.country_id.id,
            'state_id': self.state_id.id,
        }
        patient_id = self.env['hospital.patient'].sudo().create(patient_data)
        self.patient_id = patient_id.id
        case_data = {
            'patient_id': patient_id.id,
            'appointment_date': self.confirm_appointment_time,
            'doctor_id': self.doctor_id.id,
        }
        case_id = self.env['patient.case'].sudo().create(case_data)
        self.appointment_id.write({
            'patient_id': patient_id.id,
            'case_id': case_id.id,
            'state': 'confirmed'
        })

        mail_template = self.env.ref("tk_hospital_management.appointment_confirmed_mail_template").sudo()
        if mail_template:
            mail_template.send_mail(self.id, force_send=True)
