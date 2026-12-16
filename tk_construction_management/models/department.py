# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, api, models


class ConstructionDepartment(models.Model):
    """Construction Department"""
    _name = 'construction.department'
    _description = "Construction department"

    name = fields.Char()
    manager_ids = fields.Many2many('res.users')
    user_ids = fields.Many2many(
        'res.users', 'construction_user_team_rel',
        'user_id', 'team_id_id')
    department_id = fields.Many2one('hr.department',
                                    string="HR Department")


