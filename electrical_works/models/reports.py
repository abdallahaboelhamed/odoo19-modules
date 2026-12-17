"""Read-only SQL views behind the key reports."""
from odoo import fields, models, tools


class SqlReport(models.AbstractModel):
    _name = 'ew.sql.report'
    _description = 'Electrical Works SQL report'

    def init(self):
        if self._abstract:
            return
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute('CREATE VIEW %s AS (%s)' % (self._table, self._query()))


class HireSpendReport(models.Model):
    _name = 'ew.report.hire.spend'
    _inherit = ['ew.sql.report']
    _description = 'Hire Spend by Supplier'
    _auto = False
    _order = 'month desc'

    supplier_id = fields.Many2one('res.partner', string='Supplier', readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    month = fields.Date(readonly=True)
    sheet_count = fields.Integer(string='Day Sheets', readonly=True)
    hire_cost = fields.Monetary(readonly=True)
    unallocated = fields.Monetary(string='Not on any Task', readonly=True)
    unconfirmed = fields.Monetary(readonly=True)
    disputed = fields.Monetary(readonly=True)

    def _query(self):
        return """
            SELECT MIN(id) AS id, supplier_id, company_id, date_trunc('month', sheet_date)::date AS month,
                   COUNT(*) AS sheet_count, SUM(total_amount) AS hire_cost, SUM(unallocated_amount) AS unallocated,
                   SUM(CASE WHEN client_approved THEN 0 ELSE total_amount END) AS unconfirmed,
                   SUM(CASE WHEN state = 'disputed' THEN total_amount ELSE 0 END) AS disputed
              FROM ew_hire_day_sheet WHERE state != 'cancelled'
             GROUP BY supplier_id, company_id, date_trunc('month', sheet_date)"""


class UnallocatedReport(models.Model):
    _name = 'ew.report.unallocated'
    _inherit = ['ew.sql.report']
    _description = 'Unallocated Cost'
    _auto = False
    _order = 'date desc'

    source = fields.Selection([('material', 'Material Issue'), ('hire', 'Hire Day Sheet')], readonly=True)
    document = fields.Char(readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Technician', readonly=True)
    supplier_id = fields.Many2one('res.partner', string='Supplier', readonly=True)
    detail = fields.Char(readonly=True)
    amount = fields.Monetary(string='Unallocated Amount', readonly=True)

    def _query(self):
        return """
            SELECT l.id * 2 AS id, 'material' AS source, i.name AS document, i.company_id, i.issue_date AS date,
                   i.technician_id AS employee_id, NULL::int AS supplier_id, l.name AS detail, l.amount
              FROM ew_material_issue_line l JOIN ew_material_issue i ON i.id = l.issue_id
             WHERE i.state != 'cancelled' AND l.work_order_id IS NULL AND l.amount != 0
            UNION ALL
            SELECT id * 2 + 1, 'hire', name, company_id, sheet_date, NULL::int, supplier_id, NULL, unallocated_amount
              FROM ew_hire_day_sheet
             WHERE state IN ('draft', 'pending', 'approved') AND unallocated_amount > 0.005"""


class SlaReport(models.Model):
    _name = 'ew.report.sla'
    _inherit = ['ew.sql.report']
    _description = 'SLA Compliance by District'
    _auto = False

    district = fields.Char(readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    completed_at = fields.Datetime(readonly=True)
    closed = fields.Integer(string='Closed Tasks', readonly=True)
    on_time = fields.Integer(readonly=True)
    late = fields.Integer(readonly=True)
    compliance = fields.Float(string='Compliance %', readonly=True, aggregator='avg')
    late_hours = fields.Float(string='Avg Late (h)', readonly=True, aggregator='avg')

    def _query(self):
        return """
            SELECT id, NULLIF(district, '') AS district, company_id, completed_at, 1 AS closed,
                   CASE WHEN within_sla THEN 1 ELSE 0 END AS on_time,
                   CASE WHEN within_sla THEN 0 ELSE 1 END AS late,
                   CASE WHEN within_sla THEN 100.0 ELSE 0 END AS compliance, late_hours
              FROM ew_work_order WHERE state IN ('executed', 'approved')"""


class AccountActivityReport(models.Model):
    _name = 'ew.report.account.activity'
    _inherit = ['ew.sql.report']
    _description = 'Platform Account Activity'
    _auto = False
    _order = 'idle_days desc'

    account_id = fields.Many2one('ew.platform.account', string='Account', readonly=True)
    username = fields.Char(readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    state = fields.Selection([('active', 'Active'), ('suspended', 'Suspended'), ('withdrawn', 'Withdrawn')],
                             string='Status', readonly=True)
    technician_id = fields.Many2one('hr.employee', string='Technician', readonly=True)
    last_task_date = fields.Date(string='Last Task', readonly=True)
    idle_days = fields.Integer(readonly=True, aggregator='max')
    task_count = fields.Integer(string='Tasks (30d)', readonly=True)
    task_value = fields.Monetary(string='Value (30d)', readonly=True)

    def _query(self):
        return """
            SELECT a.id, a.id AS account_id, a.username, a.company_id, a.state,
                   a.current_technician_id AS technician_id, a.last_task_date,
                   CURRENT_DATE - a.last_task_date AS idle_days,
                   COUNT(w.id) AS task_count, COALESCE(SUM(w.amount), 0) AS task_value
              FROM ew_platform_account a
              LEFT JOIN ew_work_order w ON w.platform_account_id = a.id AND w.state != 'cancelled'
                    AND w.received_date >= CURRENT_DATE - INTERVAL '30 days'
             GROUP BY a.id"""


class ToolBalanceReport(models.Model):
    _name = 'ew.report.tool.balance'
    _inherit = ['ew.sql.report']
    _description = 'Tool Balance'
    _auto = False
    _order = 'product_id'

    product_id = fields.Many2one('product.product', string='Tool', readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    bought = fields.Float(readonly=True)
    in_store = fields.Float(string='With Store Keeper', readonly=True)
    with_workers = fields.Float(readonly=True)
    workers = fields.Integer(string='Workers Holding', readonly=True)
    lost = fields.Float(readonly=True)
    rate = fields.Monetary(string='Last Price', readonly=True, aggregator=None)
    value = fields.Monetary(string='Value in Hands', readonly=True)

    def _query(self):
        return """
            WITH held AS (
                SELECT product_id, company_id, worker_id, SUM(qty) AS qty
                  FROM ew_tool_ledger WHERE holder_type = 'worker'
                 GROUP BY product_id, company_id, worker_id HAVING SUM(qty) > 0.0001),
            price AS (
                SELECT DISTINCT ON (product_id) product_id, rate FROM ew_tool_ledger
                 WHERE movement_type = 'purchase' AND rate > 0 ORDER BY product_id, posting_date DESC, id DESC),
            total AS (
                SELECT MIN(id) AS id, product_id, company_id,
                       SUM(CASE WHEN movement_type = 'purchase' THEN qty ELSE 0 END) AS bought,
                       SUM(CASE WHEN holder_type = 'store' THEN qty ELSE 0 END) AS in_store,
                       SUM(CASE WHEN holder_type = 'worker' THEN qty ELSE 0 END) AS with_workers,
                       SUM(CASE WHEN holder_type = 'lost' THEN qty ELSE 0 END) AS lost
                  FROM ew_tool_ledger GROUP BY product_id, company_id)
            SELECT t.id, t.product_id, t.company_id, t.bought, t.in_store, t.with_workers, t.lost,
                   (SELECT COUNT(*) FROM held h WHERE h.product_id = t.product_id AND h.company_id = t.company_id) AS workers,
                   COALESCE(p.rate, 0) AS rate, (t.in_store + t.with_workers) * COALESCE(p.rate, 0) AS value
              FROM total t LEFT JOIN price p ON p.product_id = t.product_id"""


class ToolCustodyReport(models.Model):
    _name = 'ew.report.tool.custody'
    _inherit = ['ew.sql.report']
    _description = 'Worker Tool Custody'
    _auto = False
    _order = 'worker_id, product_id'

    worker_id = fields.Many2one('hr.employee', string='Worker', readonly=True)
    product_id = fields.Many2one('product.product', string='Tool', readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    qty = fields.Float(string='Qty', readonly=True)
    value = fields.Monetary(readonly=True)
    since = fields.Date(string='Held Since', readonly=True, aggregator='min')

    def _query(self):
        return """
            WITH price AS (
                SELECT DISTINCT ON (product_id) product_id, rate FROM ew_tool_ledger
                 WHERE movement_type = 'purchase' AND rate > 0 ORDER BY product_id, posting_date DESC, id DESC)
            SELECT MIN(l.id) AS id, l.worker_id, l.product_id, l.company_id, SUM(l.qty) AS qty,
                   SUM(l.qty) * COALESCE(MAX(p.rate), 0) AS value,
                   MIN(CASE WHEN l.qty > 0 THEN l.posting_date END) AS since
              FROM ew_tool_ledger l LEFT JOIN price p ON p.product_id = l.product_id
             WHERE l.holder_type = 'worker'
             GROUP BY l.worker_id, l.product_id, l.company_id
            HAVING SUM(l.qty) > 0.0001"""
