# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models, fields


class MedicalReport(models.Model):
    _name = 'medical.report'
    _description = 'Medical test and creating report'

    name = fields.Char(string='Test Name', required=True)
    # Currency
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', string='Currency')
    price = fields.Monetary(string='Price', required=True)
