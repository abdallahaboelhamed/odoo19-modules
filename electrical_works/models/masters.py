from odoo import _, api, fields, models

UNITS = [('nos', 'Nos'), ('meter', 'Meter'), ('hour', 'Hour'), ('m2', 'M2'), ('m3', 'M3'), ('km', 'KM'),
         ('set', 'Set'), ('assembly', 'Assembly'), ('kit', 'Kit'), ('percent', 'Percent'),
         ('month', 'Month'), ('btu', 'BTU')]


class TaskType(models.Model):
    _name = 'ew.task.type'
    _description = 'Task Type'
    _order = 'name'

    name = fields.Char(string='Task Type Name', required=True)
    name_en = fields.Char(string='Name (English)')
    unit = fields.Selection(UNITS, default='nos')
    standard_duration_hours = fields.Float(string='Standard Duration (Hours)', default=24)
    default_rate = fields.Float(string='Default Rate', digits='Product Price')
    active = fields.Boolean(default=True)
    item_no = fields.Char(string='Contract Item No')
    full_description = fields.Text()
    required_evidence = fields.Text()
    expected_materials = fields.Text()

    _name_uniq = models.Constraint('unique(name)', 'A task type with this name already exists.')


class Feeder(models.Model):
    _name = 'ew.feeder'
    _description = 'Feeder / Line'
    _order = 'name'

    name = fields.Char(string='Feeder', required=True)

    _name_uniq = models.Constraint('unique(name)', 'This feeder already exists.')

    @api.model
    def _find_or_create(self, name):
        name = ' '.join((name or '').split())
        if not name:
            return self.browse()
        return self.search([('name', '=', name)], limit=1) or self.sudo().create({'name': name}).sudo(False)


class Region(models.Model):
    _name = 'ew.region'
    _description = 'Saudi Region'
    _order = 'name'

    name = fields.Char(string='Region', required=True)

    _name_uniq = models.Constraint('unique(name)', 'This region already exists.')


class City(models.Model):
    _name = 'ew.city'
    _description = 'Saudi City'
    _order = 'name'

    name = fields.Char(string='City', required=True)
    region_id = fields.Many2one('ew.region', string='Region', required=True)

    _name_uniq = models.Constraint('unique(name)', 'This city already exists.')


class Observation(models.Model):
    _name = 'ew.observation'
    _description = 'Platform Observation'
    _order = 'name'

    name = fields.Char(string='Observation (as the platform writes it)', required=True)
    task_type_id = fields.Many2one('ew.task.type', string='Contract Task Type')

    _name_uniq = models.Constraint('unique(name)', 'This observation already exists.')


class Settings(models.Model):
    _name = 'ew.settings'
    _description = 'Electrical Works Settings'

    name = fields.Char(default='Electrical Works Settings', readonly=True)
    default_contract_id = fields.Many2one('ew.contract', string='Default Contract')
    analytic_account_id = fields.Many2one('account.analytic.account', string='Cost Center')
    income_account_id = fields.Many2one('account.account', string='Income Account')
    tool_expense_account_id = fields.Many2one('account.account', string='Tool Expense Account')
    purchase_tax_ids = fields.Many2many('account.tax', string='Purchase Taxes',
                                        domain=[('type_tax_use', '=', 'purchase')])
    default_tool_store_id = fields.Many2one('ew.tool.store', string='Default Tool Store')
    auto_create_work_orders = fields.Boolean(string='Create Work Orders Automatically', default=True)
    auto_assign_technician = fields.Boolean(string='Auto-assign Technician from Account', default=True)
    block_close_without_evidence = fields.Boolean(string='Block Closing Without Evidence')
    enable_penalties = fields.Boolean(string='Enable Late Penalties')
    labour_hour_rate = fields.Float(string='Own Labour Cost per Hour', digits='Product Price')
    overhead_per_task = fields.Float(string='Overhead per Task', digits='Product Price')
    hire_approval_limit = fields.Float(string='Hire Approval Limit', default=5000, digits='Product Price')
    require_client_approval_on_day_sheet = fields.Boolean(
        string='Require Client Confirmation on Day Sheets', default=True)
    readiness_window_days = fields.Integer(string='Readiness Window (days)', default=30)
    send_readiness_alert = fields.Boolean(string='Email the Daily Readiness Alert', default=True)

    @api.model
    def _get(self):
        record = self.env.ref('electrical_works.settings_default', raise_if_not_found=False)
        return (record or self.search([], limit=1)).sudo()


class Employee(models.Model):
    _inherit = 'hr.employee'

    ew_license_expiry = fields.Date(string='Driving Licence Expiry', groups='hr.group_hr_user', tracking=True)


class Vehicle(models.Model):
    _inherit = 'fleet.vehicle'

    ew_istimara_expiry = fields.Date(string='Registration (Istimara) Expiry')
    ew_fahas_expiry = fields.Date(string='Periodic Inspection (Fahas) Expiry')
    ew_operating_card_expiry = fields.Date(string='Operating Card Expiry')
    ew_insurance_expiry = fields.Date(string='Insurance Expiry')


class Partner(models.Model):
    _inherit = 'res.partner'

    ew_is_hire_supplier = fields.Boolean(string='Supplies Hired Labour / Equipment')
    ew_hire_contract_type = fields.Selection(
        [('ajeer', 'Ajeer'), ('subcontract', 'Subcontract'), ('other', 'Other')], string='Cover Type')
    ew_ajeer_contract_no = fields.Char(string='Ajeer / Contract No')
    ew_hire_cover_expiry = fields.Date(string='Cover Expiry')
    ew_license_expiry = fields.Date(string='Licence Expiry')
