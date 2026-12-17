"""A team of technicians that can take a work order together.

Membership is dated: each member has a Start Date and, once he leaves, an End
Date. Rows are never removed. A technician is in one team at a time -- starting
him in a new team closes his open row in the old one.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class Team(models.Model):
    _name = 'ew.team'
    _description = 'Technician Team'
    _inherit = ['mail.thread']
    _order = 'name'

    name = fields.Char(string='Team Name', required=True)
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    region = fields.Char()
    leader_id = fields.Many2one('hr.employee', string='Team Leader', required=True, tracking=True)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle')
    active = fields.Boolean(default=True)
    member_ids = fields.One2many('ew.team.member', 'team_id', string='Members')
    member_count = fields.Integer(string='Members Count', compute='_compute_member_count', store=True)

    _name_uniq = models.Constraint('unique(name)', 'A team with this name already exists.')

    @api.depends('member_ids.to_date')
    def _compute_member_count(self):
        for team in self:
            team.member_count = len(team.member_ids.filtered(lambda m: not m.to_date))

    @api.model_create_multi
    def create(self, vals_list):
        teams = super().create(vals_list)
        teams._sync_members()
        return teams

    def write(self, vals):
        res = super().write(vals)
        if {'leader_id', 'member_ids', 'active'} & set(vals):
            self._sync_members()
        return res

    def _sync_members(self):
        Member = self.env['ew.team.member']
        for team in self:
            open_rows = team.member_ids.filtered(lambda m: not m.to_date)
            if team.leader_id and team.leader_id not in open_rows.employee_id:
                Member.create({'team_id': team.id, 'employee_id': team.leader_id.id})
                open_rows = team.member_ids.filtered(lambda m: not m.to_date)
            seen = set()
            for member in open_rows:
                if member.employee_id.id in seen:
                    raise ValidationError(_('%s is listed twice.', member.employee_id.name))
                seen.add(member.employee_id.id)
            if not team.active:
                continue
            for member in open_rows:
                for old in Member.search([('team_id', '!=', team.id), ('employee_id', '=', member.employee_id.id),
                                          ('to_date', '=', False)]):
                    if old.from_date > member.from_date:
                        raise ValidationError(_(
                            '%(name)s started in team %(team)s on %(old)s, after his Start Date here (%(new)s). '
                            'Fix one of the dates.', name=member.employee_id.name, team=old.team_id.name,
                            old=old.from_date, new=member.from_date))
                    old.to_date = member.from_date
                    old.team_id.message_post(body=_(
                        '%(name)s moved to team %(team)s - End Date set to %(date)s.',
                        name=member.employee_id.name, team=team.name, date=member.from_date))

    def _members_on(self, on_date=None):
        """Employees in the team on a day (default today), leader first. The
        End Date day already belongs to the next team."""
        self.ensure_one()

        def pick(day):
            return self.member_ids.filtered(
                lambda m: m.from_date <= day and (not m.to_date or m.to_date > day)).employee_id

        today = fields.Date.context_today(self)
        # a day before the team's first member started (old tasks): today's members
        found = pick(on_date or today) or pick(today)
        return found.sorted(lambda e: e != self.leader_id)


class TeamMember(models.Model):
    _name = 'ew.team.member'
    _description = 'Technician Team Member'
    _order = 'to_date desc, from_date, id'

    team_id = fields.Many2one('ew.team', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='team_id.company_id', store=True)
    employee_id = fields.Many2one('hr.employee', string='Technician', required=True)
    from_date = fields.Date(string='Start Date', required=True, default=fields.Date.context_today)
    to_date = fields.Date(string='End Date')

    @api.constrains('from_date', 'to_date')
    def _check_dates(self):
        for m in self:
            if m.to_date and m.to_date < m.from_date:
                raise ValidationError(_('End Date is before Start Date (%s).', m.employee_id.name))
