from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class MaterialIssue(models.Model):
    _name = 'ew.material.issue'
    _description = 'Material Issue'
    _inherit = ['ew.sequenced.mixin', 'mail.thread']
    _sequence_code = 'ew.material.issue'
    _order = 'issue_date desc, id desc'

    issue_date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    technician_id = fields.Many2one('hr.employee', string='Issued To (Technician)', required=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    state = fields.Selection(
        [('issued', 'Issued'), ('partial', 'Partially Returned'), ('settled', 'Settled'), ('cancelled', 'Cancelled')],
        string='Status', compute='_compute_state', store=True, tracking=True)
    cancelled = fields.Boolean(copy=False)
    line_ids = fields.One2many('ew.material.issue.line', 'issue_id', string='Materials', copy=True)
    total_amount = fields.Monetary(compute='_compute_totals', store=True)
    unallocated_amount = fields.Monetary(string='Not Linked to a Task', compute='_compute_totals', store=True)

    @api.depends('cancelled', 'line_ids.qty', 'line_ids.returned_qty')
    def _compute_state(self):
        for r in self:
            if r.cancelled:
                r.state = 'cancelled'
            elif r.line_ids and all(l.returned_qty >= l.qty for l in r.line_ids):
                r.state = 'settled'
            elif any(l.returned_qty for l in r.line_ids):
                r.state = 'partial'
            else:
                r.state = 'issued'

    @api.depends('line_ids.amount', 'line_ids.work_order_id')
    def _compute_totals(self):
        for r in self:
            r.total_amount = sum(r.line_ids.mapped('amount'))
            r.unallocated_amount = sum(r.line_ids.filtered(lambda l: not l.work_order_id).mapped('amount'))

    def action_cancel(self):
        self.write({'cancelled': True})

    def action_restore(self):
        self.write({'cancelled': False})


class MaterialIssueLine(models.Model):
    _name = 'ew.material.issue.line'
    _description = 'Material Issue Line'

    issue_id = fields.Many2one('ew.material.issue', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='issue_id.company_id', store=True)
    currency_id = fields.Many2one(related='issue_id.currency_id')
    product_id = fields.Many2one('product.product', string='Item')
    name = fields.Char(string='Description', required=True, compute='_compute_name', store=True, readonly=False,
                       precompute=True)
    qty = fields.Float(string='Qty', required=True, default=1.0, digits='Product Unit')
    rate = fields.Monetary(compute='_compute_rate', store=True, readonly=False, precompute=True)
    returned_qty = fields.Float(string='Returned', digits='Product Unit')
    amount = fields.Monetary(compute='_compute_amount', store=True)
    work_order_id = fields.Many2one('ew.work.order', string='Work Order', index=True)

    @api.depends('product_id')
    def _compute_name(self):
        for l in self:
            l.name = l.product_id.display_name or l.name

    @api.depends('product_id')
    def _compute_rate(self):
        for l in self:
            l.rate = l.product_id.sudo().standard_price or l.rate

    @api.depends('qty', 'returned_qty', 'rate')
    def _compute_amount(self):
        for l in self:
            l.amount = (l.qty - l.returned_qty) * l.rate

    @api.constrains('qty', 'returned_qty')
    def _check_qty(self):
        for l in self:
            if l.qty <= 0:
                raise ValidationError(_('%s: quantity must be more than zero.', l.name))
            if l.returned_qty < 0 or l.returned_qty > l.qty:
                raise ValidationError(_('%s: the returned quantity must be between zero and the issued quantity.', l.name))
