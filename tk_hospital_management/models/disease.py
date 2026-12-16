# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models, fields


class DiseaseDetails(models.Model):
    _name = 'disease.details'
    _description = 'Disease Details'
    _rec_name = "disease_name"

    disease_name = fields.Char(string='Disease Name', required=True)
    case_id = fields.Many2one("patient.case")
