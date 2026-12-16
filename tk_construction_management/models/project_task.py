# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, api, models


class ConProject(models.Model):
    """Construction Project"""
    _inherit = 'project.project'

    construction_project_id = fields.Many2one(
        'tk.construction.project')


class ConstructionTask(models.Model):
    """Construction Project Task"""
    _inherit = 'project.task'

    job_order_id = fields.Many2one('job.order', string="Work Order")
    is_inspection_task = fields.Boolean()
    con_project_id = fields.Many2one(
        'tk.construction.project', string="Construction Project")


class ConstructionTimesheet(models.Model):
    """Construction External Timesheet"""
    _inherit = 'account.analytic.line'

    job_order_id = fields.Many2one(
        related="task_id.job_order_id", string="Work Order", store=True)
    sub_project_id = fields.Many2one(
        related="task_id.con_project_id", string="Construction Project", store=True)
    hourly_cost = fields.Monetary(related="employee_id.hourly_cost")
    total_amount = fields.Monetary(compute="_compute_total_amount")
    bill_id = fields.Many2one('account.move')
    is_validate = fields.Boolean(string="Is Validated")

    @api.depends('total_amount', 'hourly_cost', 'employee_id')
    def _compute_total_amount(self):
        """Compute Total Amount"""
        for rec in self:
            total_amount = 0.0
            if rec.hourly_cost and rec.unit_amount:
                total_amount = rec.hourly_cost * rec.unit_amount
            rec.total_amount = total_amount

    def action_validate_timesheet(self):
        """Validate Timesheet"""
        self.is_validate = True

    def action_tree_validate_timesheet(self):
        """Validate Timesheet Tree"""
        timesheets = self.browse(self.ids)
        for data in timesheets:
            data.action_validate_timesheet()

    def action_create_timesheet_bill(self):
        """Create Timesheet Bills"""
        form_view_ref = self.env.ref(
            'tk_construction_management.hr_timesheet_bill_view_form').id
        return {
            'name': 'Timesheet Bill',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'timesheet.billing',
            'view_id': form_view_ref,
            'target': 'new',
            'context': {
                'active_ids': self.ids,
            },
        }


class ConstructionTimesheetReport(models.Model):
    """Expose the construction timesheet fields on the timesheet analysis report.

    The timesheet analysis report search view inherits the timesheet search view
    extended by this module. In Odoo 19 every inherited view is validated, so the
    report model must know the fields used by the added filters.
    """
    _inherit = 'timesheets.analysis.report'

    is_validate = fields.Boolean(
        string="Is Validated", compute='_compute_construction_fields',
        search='_search_is_validate')
    job_order_id = fields.Many2one(
        'job.order', string="Work Order", compute='_compute_construction_fields',
        search='_search_job_order_id')
    sub_project_id = fields.Many2one(
        'tk.construction.project', string="Construction Project",
        compute='_compute_construction_fields', search='_search_sub_project_id')

    def _compute_construction_fields(self):
        lines = self.env['account.analytic.line'].browse(self.ids)
        data = {line.id: line for line in lines}
        for rec in self:
            line = data.get(rec.id)
            rec.is_validate = line.is_validate if line else False
            rec.job_order_id = line.job_order_id if line else False
            rec.sub_project_id = line.sub_project_id if line else False

    def _search_is_validate(self, operator, value):
        return self._search_line_field('is_validate', operator, value)

    def _search_job_order_id(self, operator, value):
        return self._search_line_field('job_order_id', operator, value)

    def _search_sub_project_id(self, operator, value):
        return self._search_line_field('sub_project_id', operator, value)

    def _search_line_field(self, field_name, operator, value):
        lines = self.env['account.analytic.line'].search([(field_name, operator, value)])
        return [('id', 'in', lines.ids)]
