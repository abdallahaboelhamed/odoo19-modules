from odoo import fields, models, api


class Vaccination(models.Model):
    """Vaccination"""
    _name = 'hospital.vaccination.details'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = __doc__
    _rec_name = 'vaccination_name'

    patient_id = fields.Many2one('hospital.patient', string='Patient')
    case_id = fields.Many2one('patient.case', string='Case No.')
    patient_name = fields.Char(related='patient_id.patient_name')
    vaccination_name = fields.Many2one('patient.vaccine', string='Vaccine')
    vaccine_data = fields.Date(string='Vaccination Date')
    vaccine_end = fields.Date(string='End Date')
    description = fields.Text(string='Description')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')
    charges = fields.Monetary(string='Charges', store=True)
    charges_added = fields.Boolean()

    @api.onchange('vaccination_name')
    def onchange_get_charges_of_vaccine(self):
        for rec in self:
            if rec.vaccination_name:
                rec.charges = rec.vaccination_name.charges

    def action_add_to_bill(self):
        amount = 0.0
        desc = "Vaccination Charges" + "\n"
        for rec in self:
            if not rec.charges_added:
                amount = amount + rec.charges
                desc = desc + " -> " + str(rec.vaccination_name.name) + " - " + str(rec.charges) + " " + str(
                    rec.currency_id.symbol) + "\n"
                rec.charges_added = True
        if amount > 0:
            self.env['case.invoice'].create({
                'product_id': self.env.ref('tk_hospital_management.vaccination_product_1').id,
                'case_id': self.case_id.id,
                'date': fields.Date.today(),
                'name': 'Vaccination',
                'desc': desc,
                'amount': amount,
                'from_case': True
            })


class PatientVaccine(models.Model):
    """Patient Vaccine"""
    _name = 'patient.vaccine'
    _description = __doc__
    _rec_name = 'name'

    name = fields.Char(string='Vaccine', required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')
    charges = fields.Monetary(string='Charges', store=True)
