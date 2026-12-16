# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import xlwt
import base64
import pytz
from io import BytesIO
from odoo import fields, models


class AppointmentDetails(models.TransientModel):
    _name = 'appointment.details.wizard'
    _description = 'Find Cases list between two dates '

    start_date = fields.Date('Start Date')
    end_date = fields.Date('End Date')

    def action_details(self):
        domain = []
        if self.start_date and not self.end_date:
            domain = [('appointment_date', '>=', self.start_date)]
        elif self.end_date and not self.start_date:
            domain = [('appointment_date', '<=', self.end_date)]
        elif self.start_date and self.end_date:
            domain = [('appointment_date', '>=', self.start_date), ('appointment_date', '<=', self.end_date)]

        case_records = self.env['patient.case'].sudo().search(domain)
        user_timezone = pytz.timezone(self.env.user.partner_id.tz)
        workbook = xlwt.Workbook(encoding="utf-8")
        sheet = workbook.add_sheet("Cases Details", cell_overwrite_ok=True)
        sheet.show_grid = False
        sheet.row(0).height = 1000
        sheet.row(1).height = 600
        sheet.col(0).width = 200
        for i in range(1, 12):
            sheet.col(i).width = 4500
        sheet.col(3).width = 6000
        sheet.col(1).width = 5000
        xlwt.add_palette_colour("custom_light_green", 0x21)
        workbook.set_colour_RGB(0x21, 247, 255, 250)
        xlwt.add_palette_colour("custom_normal_red", 0x22)
        workbook.set_colour_RGB(0x22, 250, 234, 232)
        xlwt.add_palette_colour("custom_normal_green", 0x23)
        workbook.set_colour_RGB(0x23, 235, 255, 242)
        border_squre = xlwt.Borders()
        border_squre.top = xlwt.Borders.HAIR
        border_squre.left = xlwt.Borders.HAIR
        border_squre.right = xlwt.Borders.HAIR
        border_squre.bottom = xlwt.Borders.HAIR
        border_squre.top_colour = xlwt.Style.colour_map["gray50"]
        border_squre.bottom_colour = xlwt.Style.colour_map["gray50"]
        border_squre.right_colour = xlwt.Style.colour_map["gray50"]
        border_squre.left_colour = xlwt.Style.colour_map["gray50"]
        al = xlwt.Alignment()
        al.horz = xlwt.Alignment.HORZ_CENTER
        al.vert = xlwt.Alignment.VERT_CENTER
        date_format = xlwt.XFStyle()
        date_format.num_format_str = 'mm/dd/yyyy h:mm:ss'
        date_format.font.name = "Century Gothic"
        date_format.borders = border_squre
        date_format.alignment = al
        title = xlwt.easyxf(
            "font: height 440, name Century Gothic, bold on, color_index blue_gray;"
            " align: vert center, horz center;"
            "border: bottom thick, bottom_color sea_green;"
            "pattern: pattern solid, fore_colour custom_light_green;")
        sub_title = xlwt.easyxf(
            "font: height 185, name Century Gothic, bold on, color_index gray80; "
            "align: vert center, horz center; "
            "border: top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        border_all_right = xlwt.easyxf(
            "align:horz right, vert center;"
            "font:name Century Gothic;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        border_all_center = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:name Century Gothic;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        border_all_center_green_bg = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:name Century Gothic;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50;"
            "pattern: pattern solid, fore_colour custom_normal_green;")
        border_all_center_red_bg = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:name Century Gothic;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50;"
            "pattern: pattern solid, fore_colour custom_normal_red;")
        green_text = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:name Century Gothic, color_index sea_green, bold on;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        red_text = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:bold on, name Century Gothic, color_index dark_red;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        blue_text = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:name Century Gothic, color_index dark_blue, bold on;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        yellow_text = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:name Century Gothic, color_index olive_ega, bold on;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        gray_text = xlwt.easyxf(
            "align:horz center, vert center;"
            "font:name Century Gothic, color_index gray80, bold on;"
            "border:  top hair, bottom hair, left hair, right hair, "
            "top_color gray50, bottom_color gray50, left_color gray50, right_color gray50")
        sheet.write_merge(0, 0, 1, 11, "Patient Case Details", title)
        sheet.write(1, 1, "Case No.", sub_title)
        sheet.write(1, 2, "Patient", sub_title)
        sheet.write(1, 3, "Appointment Date", sub_title)
        sheet.write(1, 4, "Doctor", sub_title)
        sheet.write(1, 5, "Treatment", sub_title)
        sheet.write(1, 6, "Vaccination", sub_title)
        sheet.write(1, 7, "Medical Reports", sub_title)
        sheet.write(1, 8, "Admit", sub_title)
        sheet.write(1, 9, "Surgery", sub_title)
        sheet.write(1, 10, "Pending Bills", sub_title)
        sheet.write(1, 11, "Status", sub_title)
        row = 2
        for record in case_records:
            treatment = ""
            vaccination = ""
            medical_report = ""
            admit = ""
            surgery = ""
            sheet.row(row).height = 400
            appointment_datetime = record.appointment_date.astimezone(user_timezone)
            naive_datetime = appointment_datetime.replace(tzinfo=None)
            if record.treatment_ids:
                treatment = "✔️"
            if record.vaccination_ids:
                vaccination = "✔️"
            if record.patient_report_ids:
                medical_report = "✔️"
            if record.surgery_ids:
                surgery = "✔️"
            if record.room_ids:
                admit = "✔️"
            bill_back = ""
            if record.medical_bill_count == 0:
                bill_back = border_all_center_green_bg
            elif record.medical_bill_count > 0:
                bill_back = border_all_center_red_bg
            status = ""
            style = ""
            if record.state == 'draft':
                status = "Draft"
                style = gray_text
            elif record.state == 'confirm':
                status = "Confirm"
                style = blue_text
            elif record.state == 'in_consultation':
                status = "In Consultation"
                style = yellow_text
            elif record.state == 'done':
                status = "Close"
                style = green_text
            elif record.state == 'cancel':
                status = 'Cancel'
                style = red_text

            sheet.write(row, 1, record.case_seq, border_all_center)
            sheet.write(row, 2, record.patient_id.patient_name, border_all_center)
            sheet.write(row, 3, naive_datetime, date_format)
            sheet.write(row, 4, record.doctor_id.name, border_all_center)
            sheet.write(row, 5, treatment, border_all_center)
            sheet.write(row, 6, vaccination, border_all_center)
            sheet.write(row, 7, medical_report, border_all_center)
            sheet.write(row, 8, admit, border_all_center)
            sheet.write(row, 9, surgery, border_all_center)
            sheet.write(row, 10, record.medical_bill_count, bill_back)
            sheet.write(row, 11, status, style)
            row += 1
        stream = BytesIO()
        workbook.save(stream)
        out = base64.encodebytes(stream.getvalue())

        attachment = self.env['ir.attachment'].sudo()
        filename = 'Case Details' + ".xls"
        attachment_id = attachment.create(
            {'name': filename,
             'type': 'binary',
             'public': False,
             'datas': out})
        report = {}
        if attachment_id:
            report = {
                'type': 'ir.actions.act_url',
                'url': '/web/content/%s?download=true' % (attachment_id.id),
                'target': 'self',
            }
        return report
