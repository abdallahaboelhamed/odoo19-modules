"""Tool custody: every tool is always in someone's hands.

    purchase   supplier -> store (keeper)
    handover   store -> each listed worker
    return     worker -> store
    lost       store or worker -> written off

Confirming writes signed ledger rows; every balance is a SUM over that ledger."""
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ToolStore(models.Model):
    _name = 'ew.tool.store'
    _description = 'Tool Store'
    _order = 'name'

    name = fields.Char(string='Store Name', required=True)
    region = fields.Char()
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    keeper_id = fields.Many2one('hr.employee', string='Keeper', required=True)
    active = fields.Boolean(default=True)

    _name_uniq = models.Constraint('unique(name)', 'A store with this name already exists.')


class ToolKit(models.Model):
    _name = 'ew.tool.kit'
    _description = 'Tool Kit'
    _order = 'name'

    name = fields.Char(string='Kit Name', required=True)
    description = fields.Text()
    line_ids = fields.One2many('ew.tool.kit.line', 'kit_id', string='Tools', copy=True)

    _name_uniq = models.Constraint('unique(name)', 'A kit with this name already exists.')


class ToolKitLine(models.Model):
    _name = 'ew.tool.kit.line'
    _description = 'Tool Kit Line'

    kit_id = fields.Many2one('ew.tool.kit', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Tool', required=True)
    qty = fields.Float(string='Qty', required=True, default=1.0)


class ToolMovement(models.Model):
    _name = 'ew.tool.movement'
    _description = 'Tool Movement'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'ew.employee.link.mixin', 'mail.thread']
    _sequence_code = 'ew.tool.movement'
    _employee_m2m = ('worker_ids',)
    _order = 'posting_date desc, id desc'
    _protected_fields = ('state', 'bill_id')

    movement_type = fields.Selection(
        [('handover', 'Hand Over'), ('return', 'Return'), ('purchase', 'Purchase'), ('lost', 'Lost')],
        required=True, default='handover', tracking=True)
    posting_date = fields.Date(required=True, default=fields.Date.context_today)
    store_id = fields.Many2one('ew.tool.store', string='Store', required=True,
                               default=lambda s: s.env['ew.settings']._get().default_tool_store_id)
    keeper_id = fields.Many2one(related='store_id.keeper_id', string='Keeper')
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    lost_from = fields.Selection([('worker', 'Worker'), ('store', 'Store')], default='worker')
    worker_id = fields.Many2one('hr.employee', string='Worker')
    worker_ids = fields.Many2many('hr.employee', 'ew_tool_movement_worker_rel', string='Workers')
    kit_id = fields.Many2one('ew.tool.kit', string='Fill From Kit')
    line_ids = fields.One2many('ew.tool.movement.line', 'movement_id', string='Tools', copy=True)
    total_qty = fields.Float(compute='_compute_totals', store=True)
    total_amount = fields.Monetary(string='Total Value', compute='_compute_totals', store=True)
    supplier_id = fields.Many2one('res.partner', string='Supplier')
    supplier_invoice_no = fields.Char()
    supplier_invoice_date = fields.Date()
    bill_id = fields.Many2one('account.move', string='Vendor Bill', readonly=True, copy=False)
    bill_name = fields.Char(string='Bill', compute='_compute_bill_name', compute_sudo=True)
    reason = fields.Text()
    deduct_from_worker = fields.Boolean(string='Deduct From Worker')
    deduction_amount = fields.Monetary()
    remarks = fields.Text()
    state = fields.Selection([('draft', 'Draft'), ('done', 'Confirmed'), ('cancelled', 'Cancelled')],
                             string='Status', default='draft', copy=False, tracking=True)

    @api.depends('movement_type', 'worker_ids', 'line_ids.qty', 'line_ids.amount')
    def _compute_totals(self):
        for r in self:
            copies = len(r.worker_ids) if r.movement_type == 'handover' else 1
            r.total_qty = sum(r.line_ids.mapped('qty')) * copies
            r.total_amount = sum(r.line_ids.mapped('amount')) * copies

    @api.depends('bill_id.name')
    def _compute_bill_name(self):
        for r in self:
            name = r.bill_id.name
            r.bill_name = (name if name and name != '/' else _('Draft Bill')) if r.bill_id else False

    @api.onchange('kit_id')
    def _onchange_kit(self):
        if self.kit_id:
            self.line_ids = [fields.Command.clear()] + [fields.Command.create(
                {'product_id': l.product_id.id, 'qty': l.qty}) for l in self.kit_id.line_ids]

    def write(self, vals):
        if not self.env.su and any(r.state != 'draft' for r in self) and set(vals) - {'message_main_attachment_id'}:
            raise UserError(_('Only a draft movement can be edited.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_done(self):
        if any(r.state == 'done' for r in self):
            raise UserError(_('Cancel the movement before deleting it.'))

    def action_fill_worker_tools(self):
        """Return everything a worker holds."""
        self.ensure_one()
        if self.state != 'draft' or self.movement_type != 'return' or not self.worker_id:
            raise UserError(_('Pick the worker returning the tools.'))
        holdings = self.env['ew.tool.ledger']._worker_holdings(self.worker_id)
        self.write({'line_ids': [fields.Command.clear()] + [fields.Command.create(
            {'product_id': h['product'].id, 'qty': h['qty']}) for h in holdings]})

    def _check_parties(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_('Add at least one tool.'))
        if any(l.qty <= 0 for l in self.line_ids):
            raise UserError(_('Quantity must be more than zero.'))
        kind = self.movement_type
        if kind == 'handover' and not self.worker_ids:
            raise UserError(_('List the worker(s) receiving the tools.'))
        if kind == 'return' and not self.worker_id:
            raise UserError(_('Pick the worker returning the tools.'))
        if kind == 'lost':
            if not (self.reason or '').strip():
                raise UserError(_('Give the reason for the loss.'))
            if self.lost_from == 'worker' and not self.worker_id:
                raise UserError(_('Pick the worker who lost the tools.'))
            if self.lost_from == 'worker' and self.deduct_from_worker and self.deduction_amount <= 0:
                raise UserError(_('Enter the amount to deduct.'))

    def _clean(self):
        vals = {}
        if self.movement_type != 'handover':
            vals['worker_ids'] = [fields.Command.clear()]
        if not (self.movement_type == 'lost' and self.lost_from == 'worker'):
            vals.update(deduct_from_worker=False, deduction_amount=0)
            if self.movement_type != 'return':
                vals['worker_id'] = False
        self.write(vals)

    def _lock_ledger(self):
        self.env.cr.execute("SELECT pg_advisory_xact_lock(hashtext('ew_tool_ledger'))")
        self.env['ew.tool.ledger'].flush_model()

    def _ledger_rows(self):
        """Signed rows (holder_type, worker, product, qty, rate) of this movement."""
        rows = []
        for line in self.line_ids:
            q, product, rate = line.qty, line.product_id, line.rate
            kind = self.movement_type
            if kind == 'purchase':
                rows.append(('store', False, product, q, rate))
            elif kind == 'handover':
                for worker in self.worker_ids:
                    rows.append(('store', False, product, -q, rate))
                    rows.append(('worker', worker.id, product, q, rate))
            elif kind == 'return':
                rows.append(('worker', self.worker_id.id, product, -q, rate))
                rows.append(('store', False, product, q, rate))
            else:
                worker = self.worker_id.id if self.lost_from == 'worker' else False
                rows.append(('worker' if worker else 'store', worker, product, -q, rate))
                rows.append(('lost', worker, product, q, rate))
        return rows

    def _holder_balance(self, holder_type, worker_id, product):
        domain = [('holder_type', '=', holder_type), ('product_id', '=', product.id)]
        domain.append(('worker_id', '=', worker_id) if holder_type == 'worker' else ('store_id', '=', self.store_id.id))
        return sum(self.env['ew.tool.ledger'].sudo().search(domain).mapped('qty'))

    def _holder_name(self, holder_type, worker_id):
        if holder_type == 'worker':
            return self.env['hr.employee'].sudo().browse(worker_id).name
        return self.store_id.name

    def action_confirm(self):
        self.check_access('write')
        for r in self:
            if r.state != 'draft':
                raise UserError(_('Only a draft movement can be confirmed.'))
            r._check_parties()
            r._clean()
            r._lock_ledger()
            for line in r.line_ids.filtered(lambda l: not l.rate and r.movement_type != 'purchase'):
                line.rate = self.env['ew.tool.ledger']._last_purchase_rate(line.product_id)
            rows = r._ledger_rows()
            taken = {}
            for holder, worker, product, qty, _rate in rows:
                if qty < 0:
                    key = (holder, worker, product)
                    taken[key] = taken.get(key, 0) - qty
            for (holder, worker, product), wanted in taken.items():
                have = r._holder_balance(holder, worker, product)
                if have + 0.0001 < wanted:
                    raise UserError(_('%(who)s holds only %(have)s of %(item)s, not %(wanted)s.',
                                      who=r._holder_name(holder, worker), have=have,
                                      item=product.display_name, wanted=wanted))
            self.env['ew.tool.ledger'].sudo().create([{
                'posting_date': r.posting_date, 'movement_id': r.id, 'movement_type': r.movement_type,
                'store_id': r.store_id.id, 'company_id': r.company_id.id, 'holder_type': holder,
                'worker_id': worker, 'product_id': product.id, 'qty': qty, 'rate': rate, 'value': qty * rate,
            } for holder, worker, product, qty, rate in rows])
            r.sudo().write({'state': 'done'})

    def action_cancel(self):
        self.check_access('write')
        for r in self:
            if r.state != 'done':
                r.sudo().write({'state': 'cancelled'})
                continue
            # money first: a purchase cannot vanish under its own bill
            if r.sudo().bill_id and r.sudo().bill_id.state != 'cancel':
                raise UserError(_('Cancel or delete the vendor bill first.'))
            r._lock_ledger()
            mine = self.env['ew.tool.ledger'].sudo().search([('movement_id', '=', r.id)])
            net = {}
            for row in mine.filtered(lambda x: x.holder_type != 'lost'):
                key = (row.holder_type, row.worker_id.id, row.product_id)
                net[key] = net.get(key, 0) + row.qty
            for (holder, worker, product), qty in net.items():
                if r._holder_balance(holder, worker, product) - qty < -0.0001:
                    raise UserError(_('Cancelling this would leave %(who)s below zero for %(item)s. Cancel the later '
                                      'movements of this tool first.', who=r._holder_name(holder, worker),
                                      item=product.display_name))
            mine.unlink()
            r.sudo().write({'state': 'cancelled'})

    def action_draft(self):
        self.check_access('write')
        if any(r.state != 'cancelled' for r in self):
            raise UserError(_('Only a cancelled document can be reset.'))
        self.sudo().write({'state': 'draft'})

    def action_create_bill(self):
        """A draft vendor bill for a confirmed purchase."""
        self.ensure_one()
        self.check_access('write')
        if not self.env.user.has_group('electrical_works.group_manager'):
            raise UserError(_('Only an Electrical Works manager can raise the vendor bill.'))
        record = self.sudo()
        if record.state != 'done' or record.movement_type != 'purchase':
            raise UserError(_('Only a confirmed purchase is paid for.'))
        if record.total_amount <= 0:
            raise UserError(_('Put the prices on the tools first.'))
        if record.bill_id and record.bill_id.state != 'cancel':
            raise UserError(_('A vendor bill already exists for this purchase.'))
        if not record.supplier_id:
            raise UserError(_('Set the supplier on this purchase first.'))
        settings = self.env['ew.settings']._get()
        lines = []
        for l in record.line_ids:
            vals = {'product_id': l.product_id.id, 'quantity': l.qty, 'price_unit': l.rate,
                    'name': _('%(tool)s received into store %(store)s', tool=l.product_id.display_name,
                              store=record.store_id.name)}
            if settings.tool_expense_account_id and settings.tool_expense_account_id.company_ids & record.company_id:
                vals['account_id'] = settings.tool_expense_account_id.id
            if settings.purchase_tax_ids.filtered(lambda t: t.company_id == record.company_id):
                vals['tax_ids'] = [fields.Command.set(
                    settings.purchase_tax_ids.filtered(lambda t: t.company_id == record.company_id).ids)]
            lines.append(fields.Command.create(vals))
        bill = self.env['account.move'].sudo().with_company(record.company_id).create({
            'move_type': 'in_invoice', 'partner_id': record.supplier_id.id, 'company_id': record.company_id.id,
            'invoice_date': record.supplier_invoice_date or record.posting_date,
            'ref': record.supplier_invoice_no, 'invoice_origin': record.name, 'invoice_line_ids': lines})
        record.write({'bill_id': bill.id})
        return True


class ToolMovementLine(models.Model):
    _name = 'ew.tool.movement.line'
    _description = 'Tool Movement Line'

    movement_id = fields.Many2one('ew.tool.movement', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='movement_id.company_id', store=True)
    currency_id = fields.Many2one(related='movement_id.currency_id')
    product_id = fields.Many2one('product.product', string='Tool', required=True)
    qty = fields.Float(string='Qty', required=True, default=1.0)
    rate = fields.Monetary()
    amount = fields.Monetary(compute='_compute_amount', store=True)

    @api.depends('qty', 'rate')
    def _compute_amount(self):
        for l in self:
            l.amount = l.qty * l.rate

    @api.onchange('product_id')
    def _onchange_product(self):
        if self.product_id and self.movement_id.movement_type != 'purchase':
            self.rate = self.env['ew.tool.ledger']._last_purchase_rate(self.product_id)

    def _check_draft(self):
        if not self.env.su and any(l.movement_id.state != 'draft' for l in self):
            raise UserError(_('Only a draft movement can be edited.'))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._check_draft()
        return lines

    def write(self, vals):
        self._check_draft()
        return super().write(vals)

    def unlink(self):
        self._check_draft()
        return super().unlink()


class ToolLedger(models.Model):
    _name = 'ew.tool.ledger'
    _description = 'Tool Ledger Entry'
    _order = 'posting_date desc, id desc'

    posting_date = fields.Date(string='Date', index=True)
    movement_id = fields.Many2one('ew.tool.movement', string='Movement', index=True, ondelete='cascade')
    movement_type = fields.Selection(
        [('handover', 'Hand Over'), ('return', 'Return'), ('purchase', 'Purchase'), ('lost', 'Lost')])
    company_id = fields.Many2one('res.company')
    currency_id = fields.Many2one(related='company_id.currency_id')
    store_id = fields.Many2one('ew.tool.store', string='Store', index=True)
    holder_type = fields.Selection([('store', 'Store'), ('worker', 'Worker'), ('lost', 'Lost')], string='Held By')
    worker_id = fields.Many2one('hr.employee', string='Worker', index=True)
    product_id = fields.Many2one('product.product', string='Tool', index=True)
    qty = fields.Float(string='Qty Change')
    rate = fields.Monetary()
    value = fields.Monetary()

    @api.model
    def _last_purchase_rate(self, product):
        row = self.sudo().search([('product_id', '=', product.id), ('movement_type', '=', 'purchase'),
                                  ('rate', '>', 0)], order='posting_date desc, id desc', limit=1)
        return row.rate

    @api.model
    def _worker_holdings(self, worker, upto=None):
        domain = [('holder_type', '=', 'worker'), ('worker_id', '=', worker.id)]
        if upto:
            domain.append(('posting_date', '<=', upto))
        rows = []
        for product, qty in self.sudo()._read_group(domain, ['product_id'], ['qty:sum']):
            if qty > 0.0001:
                rate = self._last_purchase_rate(product)
                rows.append({'product': product, 'qty': qty, 'rate': rate, 'value': qty * rate})
        return rows
