from odoo import models, fields, api
from odoo.exceptions import UserError


class SchoolHostel(models.Model):
    _name = "school.hostel"
    _description = "School Hostel"

    name = fields.Char(string="Hostel Name", required=True)
    hostel_type = fields.Selection([
        ("boys", "Boys Hostel"),
        ("girls", "Girls Hostel"),
        ("staff", "Staff Hostel"),
    ], string="Hostel Type", required=True)

    warden_id = fields.Many2one("school.teacher", string="Warden")
    phone = fields.Char(string="Phone")
    address = fields.Text(string="Address")

    room_ids = fields.One2many("school.hostel.room", "hostel_id", string="Rooms")


class SchoolHostelRoom(models.Model):
    _name = "school.hostel.room"
    _description = "Hostel Room"

    name = fields.Char(string="Room No", required=True)
    hostel_id = fields.Many2one("school.hostel", string="Hostel", required=True)
    capacity = fields.Integer(string="Capacity", required=True)
    fee_amount = fields.Float(string="Hostel Fee")

    allocation_ids = fields.One2many("school.hostel.allocation", "room_id")
    occupied_count = fields.Integer(compute="_compute_occupied_count", store=True)
    available_beds = fields.Integer(compute="_compute_occupied_count", store=True)

    @api.depends("allocation_ids.state")
    def _compute_occupied_count(self):
        for rec in self:
            active_allocations = rec.allocation_ids.filtered(lambda a: a.state == "active")
            rec.occupied_count = len(active_allocations)
            rec.available_beds = rec.capacity - rec.occupied_count


class SchoolHostelAllocation(models.Model):
    _name = "school.hostel.allocation"
    _description = "Hostel Allocation"

    student_id = fields.Many2one("school.student", string="Student", required=True)
    hostel_id = fields.Many2one("school.hostel", string="Hostel", required=True)
    room_id = fields.Many2one("school.hostel.room", string="Room", required=True)

    allocation_date = fields.Date(default=fields.Date.context_today)
    leave_date = fields.Date(string="Leave Date")
    fee_amount = fields.Float(related="room_id.fee_amount", string="Hostel Fee", readonly=True)

    state = fields.Selection([
        ("draft", "Draft"),
        ("active", "Active"),
        ("vacated", "Vacated"),
    ], default="draft")

    def action_allocate(self):
        for rec in self:
            if rec.room_id.available_beds <= 0:
                raise UserError("No beds available in this room.")
            rec.state = "active"

    def action_vacate(self):
        for rec in self:
            rec.state = "vacated"
            rec.leave_date = fields.Date.context_today(self)


class SchoolHostelVisitor(models.Model):
    _name = "school.hostel.visitor"
    _description = "Hostel Visitor"

    name = fields.Char(string="Visitor Name", required=True)
    student_id = fields.Many2one("school.student", string="Student", required=True)
    relation = fields.Char(string="Relation")
    phone = fields.Char(string="Phone")
    visit_date = fields.Datetime(default=fields.Datetime.now)
    purpose = fields.Text(string="Purpose")


