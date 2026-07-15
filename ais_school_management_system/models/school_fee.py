from odoo import models, fields, api
from odoo.exceptions import UserError



class SchoolFee(models.Model):
    _name = "school.fee"
    _description = "School Fee"
    _rec_name = "name"

    name = fields.Char(
        string="Fee Number",
        readonly=True,
        copy=False,
        default="New"
    )

    student_id = fields.Many2one(
        "school.student",
        string="Student",
    )

    admission_id = fields.Many2one(
        "school.admission",
        string="Admission"
    )
    application_no = fields.Char(
        string="Application No",
        related="admission_id.application_no",
        store=True,
        readonly=True
    )

    applicant_name = fields.Char(
        string="Applicant Name",
        related="admission_id.name",
        store=True,
        readonly=True
    )

    academic_year_id = fields.Many2one(
        "school.academic.year",
        string="Academic Year"
    )

    course_id = fields.Many2one(
        "school.course",
        string="Course / Class"
    )

    batch_id = fields.Many2one(
        "school.batch",
        string="Batch / Division"
    )

    fee_date = fields.Date(
        string="Fee Date",
        default=fields.Date.context_today
    )

    amount = fields.Float(string="Total Fee", required=True)
    paid_amount = fields.Float(
        compute="_compute_paid_amount",
        store=True
    )

    balance_amount = fields.Float(
        string="Balance Amount",
        compute="_compute_balance_amount",
        store=True
    )

    state = fields.Selection([
        ("draft", "Draft"),
        ("partial", "Partial"),
        ("paid", "Paid"),
        ("cancelled", "Cancelled"),
    ], default="draft", string="Status")

    fee_type = fields.Selection([
        ("donation", "Donation"),
        ("tuition", "Tuition"),
        ("bus", "Bus"),
        ("sports", "Sports"),
        ("annual", "Annual Day"),
        ("lab", "Lab"),
        ("other", "Other"),
    ], string="Fee Type")

    invoice_id = fields.Many2one(
        "account.move",
        string="Invoice",
        readonly=True
    )

    due_date = fields.Date(string="Due Date")

    installment_no = fields.Integer(string="Installment No")

    payment_frequency = fields.Selection([
        ("monthly", "Monthly"),
        ("quarterly", "Quarterly"),
        ("yearly", "Yearly"),
    ], string="Payment Frequency", default="yearly")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("school.fee") or "New"
        return super().create(vals_list)

    @api.depends("amount", "paid_amount")
    def _compute_balance_amount(self):
        for rec in self:
            rec.balance_amount = rec.amount - rec.paid_amount

    def action_confirm_payment(self):
        for rec in self:
            if rec.invoice_id:
                raise UserError("Invoice already created.")

            partner = False

            # If student exists
            if rec.student_id:
                if not rec.student_id.partner_id:
                    partner = self.env["res.partner"].create({
                        "name": rec.student_id.name,
                        "phone": rec.student_id.phone,
                        "email": rec.student_id.email,
                        "street": rec.student_id.address,
                    })
                    rec.student_id.partner_id = partner.id
                else:
                    partner = rec.student_id.partner_id

            elif rec.admission_id:
                partner = self.env["res.partner"].create({
                    "name": rec.admission_id.name,
                    "phone": rec.admission_id.phone,
                    "email": rec.admission_id.email,
                    "street": rec.admission_id.address,
                })

            else:
                raise UserError("Student or Admission is required to create invoice.")

            income_account = self.env["account.account"].search([
                ("account_type", "=", "income")
            ], limit=1)

            if not income_account:
                raise UserError("Please configure an income account.")

            invoice = self.env["account.move"].create({
                "move_type": "out_invoice",
                "partner_id": partner.id,
                "invoice_date": rec.fee_date,
                "invoice_line_ids": [(0, 0, {
                    "name": dict(rec._fields["fee_type"].selection).get(rec.fee_type),
                    "quantity": 1,
                    "price_unit": rec.amount,
                    "account_id": income_account.id,
                })],
            })

            invoice.action_post()

            rec.invoice_id = invoice.id

            rec.paid_amount = rec.amount
            rec.state = "paid"

            return {
                "type": "ir.actions.act_window",
                "name": "Customer Invoice",
                "res_model": "account.move",
                "view_mode": "form",
                "res_id": invoice.id,
                "target": "current",
            }

    @api.depends("invoice_id.payment_state", "amount")
    def _compute_paid_amount(self):
        for rec in self:

            if rec.invoice_id:
                if rec.invoice_id.payment_state == "paid":
                    rec.paid_amount = rec.amount
                    rec.state = "paid"

                elif rec.invoice_id.payment_state in ["partial", "in_payment"]:
                    rec.paid_amount = rec.amount - rec.invoice_id.amount_residual
                    rec.state = "partial"

                else:
                    rec.paid_amount = 0.0
                    rec.state = "draft"


    def action_cancel(self):
        self.state = "cancelled"

class SchoolFeeStructure(models.Model):
    _name = "school.fee.structure"
    _description = "School Fee Structure"

    name = fields.Char(required=True)

    academic_year_id = fields.Many2one(
        "school.academic.year",
        string="Academic Year"
    )

    course_id = fields.Many2one(
        "school.course",
        string="Course / Class"
    )

    active = fields.Boolean(default=True)

    line_ids = fields.One2many(
        "school.fee.structure.line",
        "structure_id",
        string="Fee Lines"
    )

    total_fee = fields.Float(
        compute="_compute_total_fee",
        store=True
    )

    @api.depends("line_ids.amount")
    def _compute_total_fee(self):
        for rec in self:
            rec.total_fee = sum(rec.line_ids.mapped("amount"))


class SchoolFeeStructureLine(models.Model):
    _name = "school.fee.structure.line"
    _description = "School Fee Structure Line"

    structure_id = fields.Many2one(
        "school.fee.structure",
        ondelete="cascade"
    )

    fee_type = fields.Selection([
        ("donation", "Donation"),
        ("tuition", "Tuition"),
        ("bus", "Bus"),
        ("hostel", "Hostel"),
        ("library", "Library"),
        ("sports", "Sports"),
        ("annual", "Annual Day"),
        ("lab", "Lab"),
        ("other", "Other"),
    ], string="Fee Type",required=True)

    amount = fields.Float(string="Amount")
    optional_fee = fields.Boolean(string="Optional Fee")
    payment_frequency = fields.Selection([
        ("monthly", "Monthly"),
        ("quarterly", "Quarterly"),
        ("yearly", "Yearly"),
    ], string="Payment Frequency", default="yearly")