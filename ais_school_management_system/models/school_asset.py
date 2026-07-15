from odoo import models, fields, api
from odoo.exceptions import UserError


class SchoolInventoryItem(models.Model):
    _name = "school.inventory.item"
    _description = "School Inventory Item"

    name = fields.Char(string="Item Name", required=True)

    item_type = fields.Selection([
        ("stationery", "Stationery"),
        ("classroom", "Classroom Asset"),
        ("lab", "Lab Equipment"),
        ("sports", "Sports Item"),
        ("other", "Other"),
    ], string="Item Type", required=True)

    quantity = fields.Float(string="Available Quantity", default=0)
    minimum_quantity = fields.Float(string="Minimum Quantity", default=0)
    unit = fields.Char(string="Unit", default="Nos")
    location = fields.Char(string="Location")
    responsible_id = fields.Many2one("school.teacher", string="Responsible Person")

    state = fields.Selection([
        ("available", "Available"),
        ("low_stock", "Low Stock"),
        ("out_of_stock", "Out of Stock"),
    ], compute="_compute_state", store=True)

    issue_ids = fields.One2many(
        "school.inventory.issue",
        "item_id",
        string="Issue History"
    )

    product_id = fields.Many2one(
        "product.product",
        string="Product",
        readonly=True
    )

    @api.depends("quantity", "minimum_quantity")
    def _compute_state(self):
        for rec in self:
            if rec.quantity <= 0:
                rec.state = "out_of_stock"
            elif rec.quantity <= rec.minimum_quantity:
                rec.state = "low_stock"
            else:
                rec.state = "available"


class SchoolMaintenanceRequest(models.Model):
    _name = "school.maintenance.request"
    _description = "School Maintenance Request"

    name = fields.Char(string="Request Title", required=True)

    asset_id = fields.Many2one("school.asset", string="Asset")
    inventory_item_id = fields.Many2one("school.inventory.item", string="Inventory Item")

    request_date = fields.Date(string="Request Date", default=fields.Date.context_today)
    requested_by = fields.Many2one("school.teacher", string="Requested By")

    problem_description = fields.Text(string="Problem Description")
    repair_cost = fields.Float(string="Repair Cost")

    expense_id = fields.Many2one("school.expense", string="Expense", readonly=True)

    state = fields.Selection([
        ("draft", "Draft"),
        ("approved", "Approved"),
        ("in_progress", "In Progress"),
        ("done", "Done"),
        ("cancelled", "Cancelled"),
    ], default="draft")

    def action_approve(self):
        self.state = "approved"

    def action_start(self):
        self.state = "in_progress"

    def action_done(self):
        for rec in self:
            if rec.repair_cost > 0:
                expense = self.env["school.expense"].create({
                    "name": "Maintenance - %s" % rec.name,
                    "expense_type": "maintenance",
                    "amount": rec.repair_cost,
                    "date": fields.Date.today(),
                    "state": "paid",
                })
                rec.expense_id = expense.id

            rec.state = "done"

    def action_cancel(self):
        self.state = "cancelled"



class SchoolInventoryIssue(models.Model):
    _name = "school.inventory.issue"
    _description = "School Inventory Issue"

    item_id = fields.Many2one("school.inventory.item", string="Inventory Item", required=True)

    issue_type = fields.Selection([
        ("teacher", "Teacher / Staff"),
        ("class", "Class / Batch"),
    ], string="Issue Type", required=True, default="teacher")

    teacher_id = fields.Many2one("school.teacher", string="Issued To")
    course_id = fields.Many2one("school.course", string="Class")
    batch_id = fields.Many2one("school.batch", string="Batch")

    quantity = fields.Float(string="Quantity", required=True)
    issue_date = fields.Date(string="Issue Date", default=fields.Date.today)
    purpose = fields.Char(string="Purpose")

    state = fields.Selection([
        ("draft", "Draft"),
        ("issued", "Issued"),
    ], default="draft")

    def action_issue(self):
        for rec in self:
            if rec.state == "issued":
                raise UserError("This item is already issued.")

            if rec.quantity <= 0:
                raise UserError("Quantity must be greater than zero.")

            if rec.item_id.quantity < rec.quantity:
                raise UserError("Not enough stock available.")

            if rec.issue_type == "teacher" and not rec.teacher_id:
                raise UserError("Please select Teacher / Staff.")

            if rec.issue_type == "class" and not rec.course_id:
                raise UserError("Please select Class.")

            rec.item_id.quantity -= rec.quantity
            rec.state = "issued"