from odoo import fields, models, api


class MedicamentGroup(models.Model):
    _name = 'medicament.group'
    _description = 'Model For Medicine Group'
    _rec_name = 'disease_id'

    disease_id = fields.Many2one('disease.details', string='Disease')
    medicine_line_ids = fields.One2many('medicine.line', 'medicament_group_id')


class MedicineLine(models.Model):
    _name = 'medicine.line'
    _description = 'Medicines For Medicament Group'
    _rec_name = 'medicine_id'

    medicine_id = fields.Many2one('product.product', string='Medicine', domain="[('is_medicine','=',True)]")
    intake_ids = fields.Many2many(
        'intake.medicine', string='Intake Time')
    frequency = fields.Char(string='Frequency', default='Daily')
    medicament_group_id = fields.Many2one('medicament.group')
