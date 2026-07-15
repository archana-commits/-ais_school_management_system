from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError


class SchoolSalaryPayment(models.Model):
    _name = "school.salary.payment"
    _description = "Salary Payment"

    _sql_constraints = [
        (
            "unique_teacher_month_year",
            "unique(teacher_id, month, year)",
            "Salary payment already created for this faculty in this month/year."
        )
    ]

    teacher_id = fields.Many2one("school.teacher", string="Faculty", required=True)

    month = fields.Selection([
        ("1", "January"), ("2", "February"), ("3", "March"),
        ("4", "April"), ("5", "May"), ("6", "June"),
        ("7", "July"), ("8", "August"), ("9", "September"),
        ("10", "October"), ("11", "November"), ("12", "December"),
    ], string="Month", required=True)

    year = fields.Char(string="Year", required=True)
    amount = fields.Float(string="Salary Amount", required=True)
    payment_date = fields.Date(string="Payment Date")

    expense_id = fields.Many2one("school.expense", string="Expense", readonly=True)

    state = fields.Selection([
        ("draft", "Draft"),
        ("approved", "Approved"),
        ("paid", "Paid"),
    ], default="draft")

    @api.onchange("teacher_id")
    def _onchange_teacher_id(self):
        if self.teacher_id:
            self.amount = self.teacher_id.salary

    def action_approve(self):
        for rec in self:
            if rec.amount <= 0:
                raise UserError("Salary amount must be greater than zero.")
            rec.state = "approved"

    def action_paid(self):
        for rec in self:
            if rec.state != "approved":
                raise UserError("Please approve salary before payment.")

            if rec.expense_id:
                raise UserError("Expense already created for this salary payment.")

            payment_date = rec.payment_date or fields.Date.today()

            expense = self.env["school.expense"].create({
                "name": "Salary Payment - %s - %s/%s" % (
                    rec.teacher_id.employee_id.name,
                    rec.month,
                    rec.year
                ),
                "expense_type": "salary",
                "teacher_id": rec.teacher_id.id,
                "amount": rec.amount,
                "date": payment_date,
                "state": "paid",
            })

            rec.expense_id = expense.id
            rec.payment_date = payment_date
            rec.state = "paid"