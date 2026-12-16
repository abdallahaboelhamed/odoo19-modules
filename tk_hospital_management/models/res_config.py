from odoo import api, models, fields


class ResConfig(models.TransientModel):
    _inherit = 'res.config.settings'

    appointment_cancel_days = fields.Integer(string="Appointment Cancellation Days", default=5,
                                             config_parameter='tk_hospital_management.appointment_cancel_days')
