from odoo import models, fields, api
from odoo.exceptions import UserError


class SchoolExpense(models.Model):
    _name = "school.expense"
    _description = "School Expense"

    name = fields.Char(string="Description", required=True)

    expense_type = fields.Selection([
        ("salary", "Salary"),
        ("electricity", "Electricity"),
        ("maintenance", "Maintenance"),
        ("purchase", "Purchase"),
        ("transport", "Transport"),
        ("asset", "Asset"),
        ("other", "Other"),
    ], string="Expense Type", required=True)

    teacher_id = fields.Many2one("school.teacher", string="Teacher")
    amount = fields.Float(string="Amount", required=True)
    date = fields.Date(string="Date", default=fields.Date.today)

    state = fields.Selection([
        ("draft", "Draft"),
        ("approved", "Approved"),
        ("paid", "Paid"),
    ], default="draft")

    def action_approve(self):
        self.state = "approved"

    def action_paid(self):
        self.state = "paid"


class SchoolBudget(models.Model):
    _name = "school.budget"
    _description = "School Budget"

    name = fields.Char(string="Budget Name", required=True)
    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")

    budget_type = fields.Selection([
        ("all", "All Expenses"),
        ("salary", "Salary"),
        ("electricity", "Electricity"),
        ("maintenance", "Maintenance"),
        ("purchase", "Purchase"),
        ("transport", "Transport"),
        ("asset", "Asset"),
        ("other", "Other"),
    ], string="Budget Type", required=True, default="all")

    planned_amount = fields.Float(string="Planned Amount", required=True)

    spent_amount = fields.Float(
        string="Spent Amount",
        compute="_compute_spent_amount"
    )

    remaining_amount = fields.Float(
        string="Remaining Amount",
        compute="_compute_spent_amount"
    )

    def _compute_spent_amount(self):
        Expense = self.env["school.expense"]

        for rec in self:
            domain = [("state", "=", "paid")]

            if rec.budget_type != "all":
                domain.append(("expense_type", "=", rec.budget_type))

            expenses = Expense.search(domain)
            total = sum(expenses.mapped("amount"))

            rec.spent_amount = total
            rec.remaining_amount = rec.planned_amount - total


class SchoolProcurement(models.Model):
    _name = "school.procurement"
    _description = "School Procurement"

    name = fields.Char(string="Item Name", required=True)

    product_id = fields.Many2one(
        "product.product",
        string="Product",
        required=True
    )

    vendor_id = fields.Many2one(
        "res.partner",
        string="Vendor",
        required=True,
    )

    quantity = fields.Float(string="Quantity", default=1)
    unit_price = fields.Float(string="Unit Price")

    total_amount = fields.Float(
        string="Total Amount",
        compute="_compute_total_amount",
        store=True
    )

    request_date = fields.Date(
        string="Request Date",
        default=fields.Date.context_today
    )

    state = fields.Selection([
        ("draft", "Draft"),
        ("approved", "Approved"),
        ("purchased", "Purchased"),
    ], default="draft")

    purchase_order_id = fields.Many2one(
        "purchase.order",
        string="Purchase Order",
        readonly=True
    )

    inventory_item_id = fields.Many2one(
        "school.inventory.item",
        string="Inventory Item"
    )

    @api.depends("quantity", "unit_price")
    def _compute_total_amount(self):
        for rec in self:
            rec.total_amount = rec.quantity * rec.unit_price

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for rec in self:
            if rec.product_id:
                rec.name = rec.product_id.display_name
                rec.unit_price = rec.product_id.standard_price or 0.0

    def action_approve(self):
        for rec in self:
            rec.state = "approved"

    def action_create_purchase_order(self):
        for rec in self:
            if not rec.vendor_id:
                raise UserError("Please select Vendor.")

            if not rec.product_id:
                raise UserError("Please select Product.")

            po = self.env["purchase.order"].create({
                "partner_id": rec.vendor_id.id,
                "order_line": [(0, 0, {
                    "product_id": rec.product_id.id,
                    "name": rec.product_id.display_name or rec.name,
                    "product_qty": rec.quantity or 1,
                    "product_uom_id": rec.product_id.uom_id.id,
                    "price_unit": rec.unit_price,
                    "date_planned": fields.Datetime.now(),
                })],
            })

            rec.purchase_order_id = po.id
            rec.state = "purchased"

            inventory_item = self.env["school.inventory.item"].search([
                ("product_id", "=", rec.product_id.id)
            ], limit=1)

            if inventory_item:
                inventory_item.quantity += rec.quantity
            else:
                inventory_item = self.env["school.inventory.item"].create({
                    "name": rec.product_id.display_name,
                    "product_id": rec.product_id.id,
                    "item_type": "other",
                    "quantity": rec.quantity,
                    "minimum_quantity": 0,
                    "unit": rec.product_id.uom_id.name or "Nos",
                })

            rec.inventory_item_id = inventory_item.id
            self.env["school.expense"].create({
                "name": "Purchase - %s" % rec.name,
                "expense_type": "purchase",
                "amount": rec.total_amount,
                "date": fields.Date.context_today(self),
                "state": "paid",
            })

            return {
                "type": "ir.actions.act_window",
                "name": "Purchase Order",
                "res_model": "purchase.order",
                "view_mode": "form",
                "res_id": po.id,
                "target": "current",
            }


class SchoolAsset(models.Model):
    _name = "school.asset"
    _description = "School Asset"

    name = fields.Char(string="Asset Name", required=True)

    asset_type = fields.Selection([
        ("computer", "Computer"),
        ("furniture", "Furniture"),
        ("vehicle", "Vehicle"),
        ("lab_equipment", "Lab Equipment"),
        ("library", "Library"),
        ("other", "Other"),
    ], string="Asset Type", required=True)

    purchase_date = fields.Date(string="Purchase Date")
    purchase_amount = fields.Float(string="Purchase Amount")
    location = fields.Char(string="Location")
    responsible_id = fields.Many2one("school.teacher", string="Responsible Person")

    state = fields.Selection([
        ("active", "Active"),
        ("damaged", "Damaged"),
        ("disposed", "Disposed"),
    ], default="active")
