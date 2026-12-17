"""The monthly statement (mustakhlas) sent to the client.

Every line is rebuilt from approved work orders while the statement is a draft;
nothing is typed by hand."""
import hashlib

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .common import day_bounds, local_date

# (key, timestamp field, label) in order; the first four must be done before submit
WORKFLOW = [
    ('photos', 'photos_time', 'Photos'),
    ('review', 'reviewed_time', 'Internal Review'),
    ('upload', 'uploaded_time', 'Upload to Client'),
    ('approval', 'approved_time', 'Client Approval'),
    ('payment', 'paid_time', 'Payment Received'),
]
BEFORE_SUBMIT = 4
WORKFLOW_FIELDS = [w[1] for w in WORKFLOW] + ['uploaded_file', 'uploaded_filename', 'reviewed_by_id',
                                               'approved_by_name', 'payment_id']
STAGES = [('photos', 'Verify Photos'), ('review', 'Internal Review'), ('upload', 'Upload to Client'),
          ('approval', 'Client Approval'), ('payment', 'Payment Received')]


class Statement(models.Model):
    _name = 'ew.statement'
    _description = 'Work Statement'
    _inherit = ['ew.sequenced.mixin', 'ew.guard.mixin', 'mail.thread', 'mail.activity.mixin']
    _sequence_code = 'ew.statement'
    _order = 'posting_date desc, id desc'
    _protected_fields = tuple(WORKFLOW_FIELDS) + ('state', 'invoice_id', 'partner_share_percent', 'workflow_sig')

    title = fields.Char(string='Statement Title', compute='_compute_title', store=True, readonly=False, precompute=True)
    contract_id = fields.Many2one('ew.contract', string='Contract', required=True, tracking=True)
    partner_id = fields.Many2one(related='contract_id.partner_id', string='Customer', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    from_date = fields.Date()
    to_date = fields.Date()
    posting_date = fields.Date(default=fields.Date.context_today)
    selection_mode = fields.Selection(
        [('period', 'By Period'), ('contract', 'By Contract'), ('feeder', 'By Feeder'), ('orders', 'By Work Orders')],
        string='Collect By', required=True, default='period')
    feeder_ids = fields.Many2many('ew.feeder', string='Feeders')
    selected_order_ids = fields.Many2many('ew.work.order', 'ew_statement_selection_rel', string='Selected Work Orders',
                                          copy=False)
    line_ids = fields.One2many('ew.statement.line', 'statement_id', string='Items', readonly=True)
    task_ids = fields.One2many('ew.statement.task', 'statement_id', string='Tasks', readonly=True)
    reversal_ids = fields.One2many('ew.statement.reversal', 'statement_id', string='Reversals', readonly=True)
    state = fields.Selection([('draft', 'Draft'), ('submitted', 'Submitted'), ('cancelled', 'Cancelled')],
                             string='Status', default='draft', copy=False, tracking=True)
    task_count = fields.Integer(string='Tasks Billed', readonly=True, copy=False)
    gross_amount = fields.Monetary(readonly=True, copy=False)
    rejected_count = fields.Integer(string='Rejected Tasks', readonly=True, copy=False)
    rejected_amount = fields.Monetary(string='Rejected Value', readonly=True, copy=False)
    late_count = fields.Integer(string='Late Tasks', readonly=True, copy=False)
    penalty_amount = fields.Monetary(string='Late Penalty', readonly=True, copy=False)
    other_deduction = fields.Monetary(copy=False)
    deduction_note = fields.Text()
    reversal_count = fields.Integer(string='Reversed Tasks', readonly=True, copy=False)
    reversal_amount = fields.Monetary(readonly=True, copy=False)
    total_deduction = fields.Monetary(string='Total Deductions', readonly=True, copy=False)
    net_amount = fields.Monetary(readonly=True, copy=False, tracking=True)
    partner_share_percent = fields.Float(string='Partner Share %', readonly=True, copy=False)
    partner_share_amount = fields.Monetary(string='Partner Share', readonly=True, copy=False)
    our_share_amount = fields.Monetary(string='Our Share', readonly=True, copy=False)
    total_cost = fields.Monetary(string='Cost of these Tasks', readonly=True, copy=False)
    margin = fields.Monetary(readonly=True, copy=False)
    margin_percent = fields.Float(string='Margin %', readonly=True, copy=False)
    invoice_id = fields.Many2one('account.move', string='Customer Invoice', readonly=True, copy=False)
    invoice_name = fields.Char(string='Invoice', compute='_compute_invoice_name', compute_sudo=True)

    photos_time = fields.Datetime(string='Photos Verified At', readonly=True, copy=False)
    reviewed_time = fields.Datetime(string='Reviewed At', readonly=True, copy=False)
    reviewed_by_id = fields.Many2one('res.users', string='Reviewed By', readonly=True, copy=False)
    uploaded_time = fields.Datetime(string='Uploaded At', readonly=True, copy=False)
    uploaded_file = fields.Binary(string='Uploaded Statement', readonly=True, copy=False, attachment=True)
    uploaded_filename = fields.Char(readonly=True, copy=False)
    approved_time = fields.Datetime(string='Client Approved At', readonly=True, copy=False)
    approved_by_name = fields.Char(string='Approved By (Client)', readonly=True, copy=False)
    paid_time = fields.Datetime(string='Paid At', readonly=True, copy=False)
    payment_id = fields.Many2one('account.payment', string='Payment', readonly=True, copy=False)
    workflow_sig = fields.Char(string='Workflow Signature', readonly=True, copy=False)

    @api.depends('contract_id', 'from_date', 'to_date')
    def _compute_title(self):
        for r in self:
            contract = r.contract_id.title or r.contract_id.name or ''
            if r.from_date and r.to_date:
                r.title = '%s %s → %s' % (contract, r.from_date, r.to_date)
            else:
                r.title = '%s %s' % (contract, r.posting_date or '')

    @api.depends('invoice_id.name', 'invoice_id.state')
    def _compute_invoice_name(self):
        for r in self:
            name = r.invoice_id.name
            r.invoice_name = (name if name and name != '/' else _('Draft Invoice')) if r.invoice_id else False

    # ------------------------------------------------------------ ORM
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            record._check_draft()
            record._collect()
        return records

    def write(self, vals):
        allowed_after_submit = {'message_main_attachment_id'}
        if not self.env.su and set(vals) - allowed_after_submit and any(r.state != 'draft' for r in self):
            raise UserError(_('Only a draft statement can be edited.'))
        res = super().write(vals)
        if set(vals) & {'contract_id', 'from_date', 'to_date', 'selection_mode', 'feeder_ids', 'selected_order_ids',
                        'other_deduction', 'deduction_note', 'posting_date'}:
            for record in self.filtered(lambda r: r.state == 'draft'):
                record._check_draft()
                record._collect()
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_except_submitted(self):
        if any(r.state == 'submitted' for r in self):
            raise UserError(_('Cancel the statement before deleting it.'))

    def _check_draft(self):
        """Say plainly what cannot be billed rather than silently dropping it."""
        self.ensure_one()
        if self.from_date and self.to_date and self.to_date < self.from_date:
            raise ValidationError(_('To Date cannot be before From Date.'))
        if self.selection_mode == 'feeder' and not self.feeder_ids:
            raise ValidationError(_('Add at least one feeder.'))
        if self.selection_mode != 'orders':
            return
        if not self.selected_order_ids:
            raise ValidationError(_('Add at least one work order.'))
        for order in self.selected_order_ids.sudo():
            if order.contract_id != self.contract_id:
                raise ValidationError(_('%s belongs to another contract.', order.name))
            if order.state != 'approved':
                raise ValidationError(_('%s is not Approved.', order.name))
            if order.statement_id and order.statement_id != self:
                raise ValidationError(_('%(order)s is already on %(statement)s.',
                                        order=order.name, statement=order.statement_id.name))

    # ------------------------------------------------------------ gathering
    def _task_domain(self, state='approved'):
        domain = [('contract_id', '=', self.contract_id.id), ('state', '=', state)]
        if self.selection_mode == 'orders':
            return domain + [('id', 'in', self.selected_order_ids.ids)]
        if self.selection_mode == 'feeder':
            domain.append(('feeder_id', 'in', self.feeder_ids.ids))
        if self.from_date and self.to_date:
            start, end = day_bounds(self.env, self.from_date, self.to_date)
            domain += [('completed_at', '>=', start), ('completed_at', '<=', end)]
        return domain

    def _approved_tasks(self):
        return self.env['ew.work.order'].sudo().search(
            self._task_domain() + ['|', ('statement_id', '=', False), ('statement_id', '=', self.id)],
            order='completed_at, id')

    def _billed_then_rejected(self):
        """Tasks a submitted statement already billed, rejected since, and not yet taken back.
        A hand-picked statement is not the month's settlement, so only period statements do this."""
        if self.selection_mode != 'period':
            return self.env['ew.work.order']
        return self.env['ew.work.order'].sudo().search([
            ('contract_id', '=', self.contract_id.id), ('state', '=', 'rejected'),
            ('statement_id.state', '=', 'submitted'), ('statement_id', '!=', self.id),
            '|', ('reversed_statement_id', '=', False), ('reversed_statement_id', '=', self.id)],
            order='completed_at, id')

    def _billed_amount(self, order):
        """What the original statement billed for this task."""
        line = order.statement_id.sudo().task_ids.filtered(lambda t: t.work_order_id == order)[:1]
        return line.amount if line else order.amount

    def _signature(self, tasks):
        rows = sorted('%s:%.2f' % (t.id, t.amount) for t in tasks)
        return hashlib.sha256('|'.join(rows).encode()).hexdigest()

    def _collect(self):
        """Rebuild lines and totals from the work orders."""
        self.ensure_one()
        record = self.sudo()
        tasks = self._approved_tasks()
        settings = self.env['ew.settings']._get()
        vals = {}
        if self.selection_mode != 'period' and tasks:
            days = [local_date(self.env, t.completed_at) for t in tasks if t.completed_at]
            if days and self.selection_mode == 'orders':
                vals.update(from_date=min(days), to_date=max(days))
            elif days:
                vals.update(from_date=self.from_date or min(days), to_date=self.to_date or max(days))
        # one line per (task type, rate): a rate change mid-month stays visible
        grouped = {}
        for t in tasks:
            row = grouped.setdefault((t.task_type_id, t.rate), [0.0, 0.0, 0])
            row[0] += t.qty
            row[1] += t.amount
            row[2] += 1
        lines = [fields.Command.create({
            'task_type_id': key[0].id, 'rate': key[1], 'qty': qty, 'amount': amount, 'task_count': count,
        }) for key, (qty, amount, count) in sorted(grouped.items(), key=lambda kv: (kv[0][0].name, kv[0][1]))]
        task_lines = [fields.Command.create({'work_order_id': t.id, 'task_type_id': t.task_type_id.id,
                                             'platform_task_no': t.platform_task_no, 'feeder_id': t.feeder_id.id,
                                             'completed_at': t.completed_at, 'qty': t.qty, 'rate': t.rate,
                                             'amount': t.amount}) for t in tasks]
        reversals = self._billed_then_rejected()
        reversal_lines = [fields.Command.create({
            'work_order_id': r.id, 'task_type_id': r.task_type_id.id, 'original_statement_id': r.statement_id.id,
            'amount': self._billed_amount(r), 'rejection_reason': r.rejection_reason}) for r in reversals]
        rejected = self.env['ew.work.order'].sudo().search(self._task_domain('rejected'))
        reversal_amount = sum(self._billed_amount(r) for r in reversals)
        late = len(tasks.filtered(lambda t: not t.within_sla))
        round_ = self.currency_id.round
        gross = round_(sum(tasks.mapped('amount')))
        cost = round_(sum(tasks.mapped('total_cost')))
        penalty = round_(late * self.contract_id.sudo().penalty_per_late_task) if settings.enable_penalties else 0.0
        deduction = round_(penalty + self.other_deduction + reversal_amount)
        net = round_(gross - deduction)
        share = self.contract_id.sudo().partner_share_percent
        partner_amount = round_(net * share / 100.0)
        ours = round_(net - partner_amount)
        margin = round_(ours - cost)
        vals.update(
            line_ids=[fields.Command.clear()] + lines,
            task_ids=[fields.Command.clear()] + task_lines,
            reversal_ids=[fields.Command.clear()] + reversal_lines,
            task_count=len(tasks), gross_amount=gross, total_cost=cost, late_count=late, penalty_amount=penalty,
            rejected_count=len(rejected), rejected_amount=sum(rejected.mapped('amount')),
            reversal_count=len(reversals), reversal_amount=reversal_amount, total_deduction=deduction,
            net_amount=net, partner_share_percent=share, partner_share_amount=partner_amount,
            our_share_amount=ours, margin=margin, margin_percent=(margin / ours * 100.0) if ours else 0.0)
        # review and approval are about *these* tasks: a changed set resets the steps
        signature = self._signature(tasks)
        if any(record[f] for _k, f, _l in WORKFLOW) and record.workflow_sig and record.workflow_sig != signature:
            vals.update({f: False for f in WORKFLOW_FIELDS})
            record.message_post(body=_('The tasks of this statement changed, so the workflow steps were reset.'))
        vals['workflow_sig'] = signature
        super(Statement, record).write(vals)

    def action_reload(self):
        self.check_access('write')
        for r in self.filtered(lambda r: r.state == 'draft'):
            r._check_draft()
            r._collect()

    def action_add_unbilled(self):
        """By Work Orders: every approved, unbilled task of the contract (inside the period if set)."""
        self.ensure_one()
        self.check_access('write')
        domain = [('contract_id', '=', self.contract_id.id), ('state', '=', 'approved'), ('statement_id', '=', False)]
        if self.from_date and self.to_date:
            start, end = day_bounds(self.env, self.from_date, self.to_date)
            domain += [('completed_at', '>=', start), ('completed_at', '<=', end)]
        orders = self.env['ew.work.order'].search(domain)
        if not orders:
            raise UserError(_('There is no approved, unbilled task to add.'))
        self.write({'selected_order_ids': [fields.Command.link(o.id) for o in orders]})

    # ------------------------------------------------------------ workflow
    def _photo_gaps(self):
        gaps = []
        for order in self.sudo().task_ids.work_order_id.with_context(bin_size=True):
            missing = [label for label, value in ((_('before'), order.before_photo), (_('after'), order.after_photo))
                       if not value]
            if missing:
                gaps.append('%s - %s: %s' % (order.platform_task_no or order.name, _('missing'), ', '.join(missing)))
        return gaps

    def _require_photos(self):
        gaps = self._photo_gaps()
        if gaps:
            raise UserError(_('%s work order(s) still need before / after photos:', len(gaps))
                            + '\n' + '\n'.join(gaps[:30]) + ('\n... +%s' % (len(gaps) - 30) if len(gaps) > 30 else ''))

    def _mark_stage(self, stage, when=None, approver=None, file=None, filename=None, payment=None):
        """Tick one workflow step, with the moment it really happened."""
        self.ensure_one()
        self.check_access('write')
        if self.state == 'cancelled':
            raise UserError(_('A cancelled statement has no workflow.'))
        keys = [w[0] for w in WORKFLOW]
        index = keys.index(stage)
        field = WORKFLOW[index][1]
        labels = dict(self.env['ew.statement.stage.wizard']._fields['stage']._description_selection(self.env))
        if self[field]:
            raise UserError(_('%s is already done.', labels[stage]))
        for key, f, _label in WORKFLOW[:index]:
            if not self[f]:
                raise UserError(_('Complete %s first.', labels[key]))
        stamp = when or fields.Datetime.now()
        earlier = [self[f] for _k, f, _l in WORKFLOW[:index] if self[f]]
        if earlier and stamp < max(earlier):
            raise UserError(_('This step cannot be earlier than the previous one (%s).',
                              fields.Datetime.context_timestamp(self, max(earlier)).strftime('%Y-%m-%d %H:%M:%S')))
        vals = {field: stamp}
        if stage == 'photos' and not self.task_ids:
            raise UserError(_('This statement has no tasks.'))
        if stage != 'payment':
            self._require_photos()
        if stage == 'review':
            vals['reviewed_by_id'] = self.env.uid
        elif stage == 'upload':
            if not file:
                raise UserError(_('Attach the statement file you uploaded.'))
            vals.update(uploaded_file=file, uploaded_filename=filename)
        elif stage == 'approval':
            if not (approver or '').strip():
                raise UserError(_('Enter the name of the client supervisor who approved.'))
            vals['approved_by_name'] = approver.strip()
        elif stage == 'payment':
            if self.state != 'submitted':
                raise UserError(_('Submit the statement before recording its payment.'))
            if payment:
                vals['payment_id'] = payment.id
        self.sudo().write(vals)

    def action_stage(self):
        self.ensure_one()
        stage = next((k for k, f, _l in WORKFLOW if not self[f]), None)
        if not stage:
            raise UserError(_('All workflow steps are done.'))
        return {'type': 'ir.actions.act_window', 'name': _('Statement Workflow'),
                'res_model': 'ew.statement.stage.wizard', 'view_mode': 'form', 'target': 'new',
                'context': {'default_statement_id': self.id, 'default_stage': stage}}

    def action_submit(self):
        self.check_access('write')
        for r in self:
            if r.state != 'draft':
                raise UserError(_('Only a draft statement can be submitted.'))
            r._check_draft()
            tasks = r._approved_tasks()
            if not tasks and not r._billed_then_rejected():
                raise UserError(_('There is no approved work in this statement to bill.'))
            if r._signature(tasks) != r.sudo().workflow_sig or set(r._billed_then_rejected().ids) != set(
                    r.sudo().reversal_ids.work_order_id.ids):
                raise UserError(_('The work orders changed since this statement was prepared. Reload the approved tasks first.'))
            r._require_photos()
            labels = dict(r.env['ew.statement.stage.wizard']._fields['stage']._description_selection(r.env))
            todo = [labels[k] for k, f, _l in WORKFLOW[:BEFORE_SUBMIT] if not r[f]]
            if todo:
                raise UserError(_('Finish the statement workflow before submitting. Still to do: %s', ', '.join(todo)))
            tasks.write({'statement_id': r.id})
            r.sudo().reversal_ids.work_order_id.write({'reversed_statement_id': r.id})
            r.sudo().write({'state': 'submitted'})

    def action_cancel(self):
        self.check_access('write')
        for r in self:
            if r.state == 'cancelled':
                continue
            if r.sudo().invoice_id and r.sudo().invoice_id.state != 'cancel':
                raise UserError(_('Cancel or delete the customer invoice first.'))
            Order = self.env['ew.work.order'].sudo()
            later = Order.search([('statement_id', '=', r.id), ('reversed_statement_id', 'not in', [False, r.id])], limit=1)
            if later:
                raise UserError(_('Cancel %s first: it takes back tasks billed by this statement.',
                                  later.reversed_statement_id.name))
            Order.search([('statement_id', '=', r.id)]).write({'statement_id': False})
            Order.search([('reversed_statement_id', '=', r.id)]).write({'reversed_statement_id': False})
            r.sudo().write({'state': 'cancelled'})

    def action_draft(self):
        self.check_access('write')
        for r in self:
            if r.state != 'cancelled':
                raise UserError(_('Only a cancelled statement can be reset.'))
            r.sudo().write(dict({f: False for f in WORKFLOW_FIELDS}, state='draft', invoice_id=False))
            r._collect()

    def action_create_invoice(self):
        """A draft customer invoice (credit note when the net is negative)."""
        self.ensure_one()
        self.check_access('write')
        if self.state != 'submitted':
            raise UserError(_('Submit the statement before invoicing it.'))
        record = self.sudo()
        if record.invoice_id and record.invoice_id.state != 'cancel':
            raise UserError(_('An invoice already exists for this statement.'))
        if not record.line_ids and not record.reversal_ids:
            raise UserError(_('This statement has no lines.'))
        settings = self.env['ew.settings']._get()
        sign = -1 if record.net_amount < 0 else 1
        analytic = record.contract_id.analytic_account_id or settings.analytic_account_id

        def line(name, qty, price):
            vals = {'name': name, 'quantity': qty, 'price_unit': sign * price}
            if settings.income_account_id and settings.income_account_id.company_ids & record.company_id:
                vals['account_id'] = settings.income_account_id.id
            if analytic:
                vals['analytic_distribution'] = {str(analytic.id): 100}
            return fields.Command.create(vals)

        lines = [line(_('%(task)s - %(count)s task(s), %(start)s to %(end)s', task=l.task_type_id.name,
                        count=l.task_count, start=record.from_date or '-', end=record.to_date or '-'),
                      l.qty, l.rate) for l in record.line_ids]
        if record.reversal_amount:
            lines.append(line(_('Reversal of %(count)s task(s) rejected after billing: %(tasks)s',
                                count=record.reversal_count,
                                tasks=', '.join(record.reversal_ids.work_order_id.mapped('name'))),
                              1, -record.reversal_amount))
        other = record.currency_id.round(record.total_deduction - record.reversal_amount)
        if other:
            lines.append(line(record.deduction_note or _('Deductions: late penalty %s task(s)', record.late_count), 1, -other))
        if record.partner_share_amount:
            lines.append(line(_('Partner share (%s%%) kept by the contract holder', record.partner_share_percent),
                              1, -record.partner_share_amount))
        move = self.env['account.move'].sudo().with_company(record.company_id).create({
            'move_type': 'out_refund' if sign < 0 else 'out_invoice',
            'partner_id': record.partner_id.id,
            'company_id': record.company_id.id,
            'invoice_date': record.posting_date or fields.Date.context_today(self),
            'invoice_origin': record.name,
            'invoice_line_ids': lines,
        })
        record.write({'invoice_id': move.id})
        record.message_post(body=_('Draft customer invoice created.'))
        return True


class StatementLine(models.Model):
    _name = 'ew.statement.line'
    _description = 'Work Statement Item'

    statement_id = fields.Many2one('ew.statement', required=True, ondelete='cascade', index=True)
    currency_id = fields.Many2one(related='statement_id.currency_id')
    task_type_id = fields.Many2one('ew.task.type', string='Task Type', required=True)
    qty = fields.Float(string='Qty')
    rate = fields.Monetary()
    amount = fields.Monetary()
    task_count = fields.Integer(string='Tasks')


class StatementTask(models.Model):
    _name = 'ew.statement.task'
    _description = 'Work Statement Task'

    statement_id = fields.Many2one('ew.statement', required=True, ondelete='cascade', index=True)
    currency_id = fields.Many2one(related='statement_id.currency_id')
    work_order_id = fields.Many2one('ew.work.order', string='Work Order', required=True, index=True)
    platform_task_no = fields.Char(string='Task No')
    feeder_id = fields.Many2one('ew.feeder', string='Feeder')
    task_type_id = fields.Many2one('ew.task.type', string='Task Type')
    completed_at = fields.Datetime()
    qty = fields.Float(string='Qty')
    rate = fields.Monetary()
    amount = fields.Monetary()


class StatementReversal(models.Model):
    _name = 'ew.statement.reversal'
    _description = 'Work Statement Reversal'

    statement_id = fields.Many2one('ew.statement', required=True, ondelete='cascade', index=True)
    currency_id = fields.Many2one(related='statement_id.currency_id')
    work_order_id = fields.Many2one('ew.work.order', string='Work Order', required=True)
    task_type_id = fields.Many2one('ew.task.type', string='Task Type')
    original_statement_id = fields.Many2one('ew.statement', string='Billed In')
    amount = fields.Monetary()
    rejection_reason = fields.Text()


class StageWizard(models.TransientModel):
    _name = 'ew.statement.stage.wizard'
    _description = 'Statement Workflow Step'

    statement_id = fields.Many2one('ew.statement', required=True)
    stage = fields.Selection(STAGES, required=True, readonly=True)
    when = fields.Datetime(string='Date & Time', required=True, default=fields.Datetime.now)
    approver = fields.Char(string='Approved By (Client Supervisor)')
    file = fields.Binary(string='Uploaded Statement File')
    filename = fields.Char()
    payment_id = fields.Many2one('account.payment', string='Payment')

    def action_confirm(self):
        self.ensure_one()
        self.statement_id._mark_stage(self.stage, when=self.when, approver=self.approver, file=self.file,
                                      filename=self.filename, payment=self.payment_id)
        return {'type': 'ir.actions.act_window_close'}
