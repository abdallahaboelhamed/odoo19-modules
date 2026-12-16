import calendar
from datetime import date, datetime, timedelta
from odoo import models, fields, api


class HospitalDashboard(models.Model):
    _name = "hospital.dashboard"
    _description = "Model For Dashboard data"

    @api.model
    def get_hospital_stats(self):
        cases = self.env['patient.case'].search_count(
            [])
        admit_count = self.env['room.manage'].search_count(
            [('is_discharge', '=', False)])
        today = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(1)
        today_appointment = self.env['patient.case'].search_count(
            [('appointment_date', '>=', today), ('appointment_date', '<', tomorrow)])
        maintain_count = self.env['hospital.maintenance'].search_count(
            [('stage', '=', 'requested')])
        maintain_today_count = self.env['hospital.maintenance'].search_count(
            [('stage', '=', 'requested'), ('maintenance_date', '=', today.date())])
        surgery_count = self.env['hospital.surgery'].sudo().search_count([])
        surgery_today_count = self.env['hospital.surgery'].search_count(
            [('schedule_date', '>=', today), ('schedule_date', '<', tomorrow)])
        pending_appointment_count = self.env['hospital.appointment'].search_count([('state', '=', 'draft')])
        active_case_count = self.env['patient.case'].search_count([('state', '=', 'in_consultation')])
        pending_bill_count = self.env['case.invoice'].search_count(['|', ('invoice_id.payment_state', '!=', 'paid'),
                                                                    ('invoice_id', '=', False)])

        dt = fields.Date.today()
        day = (dt.strftime('%A')).lower()
        doctor_day = self.env['hospital.staff'].search_count(
            [(day, '=', True), ('staff', '=', 'doctor')])
        doctor = self.env['hospital.staff'].search_count(
            [('staff', '=', 'doctor')])
        nurse_day = self.env['hospital.staff'].search_count(
            [(day, '=', True), ('staff', '=', 'nurse')])
        nurse = self.env['hospital.staff'].search_count(
            [('staff', '=', 'nurse')])
        therapist_day = self.env['hospital.staff'].search_count(
            [(day, '=', True), ('staff', '=', 'therapist')])
        therapist = self.env['hospital.staff'].search_count(
            [('staff', '=', 'therapist')])

        male_count = self.env['hospital.patient'].search_count(
            [('gender', '=', 'm')])
        female_count = self.env['hospital.patient'].search_count(
            [('gender', '=', 'f')])
        other_count = self.env['hospital.patient'].search_count([('gender', '=', 'o')])

        patient_kids = self.env['hospital.patient'].search_count(
            [])
        patient_young = self.env['hospital.patient'].search_count(
            [])
        patient_adult = self.env['hospital.patient'].search_count(
            [])
        patient_senior = self.env['hospital.patient'].search_count(
            [])

        male_female = [male_count, female_count, other_count]
        age_group = [['Kids', 'Young', 'Adult', 'Senior'], [
            patient_kids, patient_young, patient_adult, patient_senior]]

        data = {
            'active_appointment': cases,
            'admit_count': admit_count,
            'today_appointment': today_appointment,
            'maintain_count': maintain_count,
            'maintain_today_count': maintain_today_count,
            'surgery_today_count': surgery_today_count,
            'pending_appointment_count': pending_appointment_count,
            'active_case_count': active_case_count,
            'pending_bill_count': pending_bill_count,
            'doctor_day': doctor_day,
            'doctor': doctor,
            'nurse_day': nurse_day,
            'nurse': nurse,
            'surgery': surgery_count,
            'therapist_day': therapist_day,
            'therapist': therapist,
            'male_female': male_female,
            'age_group': age_group,
            'top_medicine': self.get_top_medicine(),
            'appointment_month': self.appointment_month(),
            'appointment_day': self.appointment_day(),
        }
        return data

    def get_top_medicine(self):
        product, qty, data = [], [], []
        product_template = self.env['product.product'].search(
            [('is_medicine', '=', True)]).mapped('id')
        product_product = self.env['product.product'].search(
            [('product_tmpl_id', 'in', product_template)]).mapped('id')
        for prod, total_qty in self.env['account.move.line']._read_group(
                [('product_id', 'in', product_template)], ['product_id'], ['quantity:sum'],
                order='quantity:sum desc', limit=5):
            if prod:
                product.append(prod.sudo().name)
                qty.append(total_qty)
        data = [product, qty]
        return data

    def appointment_month(self):
        data_dict = {'January': 0,
                     'February': 0,
                     'March': 0,
                     'April': 0,
                     'May': 0,
                     'June': 0,
                     'July': 0,
                     'August': 0,
                     'September': 0,
                     'October': 0,
                     'November': 0,
                     'December': 0,
                     }
        appointment = self.env['patient.case'].search([])
        for data in appointment:
            data_dict[data.appointment_date.strftime(
                "%B")] = data_dict[data.appointment_date.strftime("%B")] + 1

        return [list(data_dict.keys()), list(data_dict.values())]

    def appointment_day(self):
        day_dict = {}
        year = fields.Date.today().year
        month = fields.Date.today().month
        num_days = calendar.monthrange(year, month)[1]
        days = [date(year, month, day) for day in range(1, num_days + 1)]
        for data in days:
            day_dict[data.strftime('%d') + " " + data.strftime('%h')] = 0
        appointment = self.env['patient.case'].search([])
        for data in appointment:
            if data.appointment_date.year == year and month == data.appointment_date.month:
                appointment_time = data.appointment_date.strftime(
                    '%d') + " " + data.appointment_date.strftime('%h')
                day_dict[appointment_time] = day_dict[appointment_time] + 1

        return [list(day_dict.keys()), list(day_dict.values())]
