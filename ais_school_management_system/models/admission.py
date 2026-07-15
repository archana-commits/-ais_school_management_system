from odoo import models, fields, api
from odoo.exceptions import UserError


class SchoolAdmission(models.Model):
    _name = "school.admission"
    _description = "School Admission"

    name = fields.Char(string="Applicant Name", required=True)
    application_no = fields.Char(string="Application No", readonly=True, copy=False)
    admission_date = fields.Date(string="Application Date", default=fields.Date.context_today)

    age = fields.Integer(
        string="Age",
        compute="_compute_age",
        store=True
    )
    gender = fields.Selection([
        ("male", "Male"),
        ("female", "Female"),
        ("other", "Other"),
    ], string="Gender")

    phone = fields.Char(string="Phone")
    email = fields.Char(string="Email")
    address = fields.Text(string="Address")

    previous_school = fields.Char(string="Previous School")
    academic_history = fields.Text(string="Academic History")

    document = fields.Binary(string="Document")
    document_filename = fields.Char(string="Document Filename")

    seat_allocated = fields.Boolean(string="Seat Allocated")

    student_id = fields.Many2one(
        "school.student",
        string="Student",
    )

    state = fields.Selection([
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("waiting", "Waiting List"),
        ("enrolled", "Enrolled"),
    ], string="Status", default="draft")

    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")
    course_id = fields.Many2one("school.course", string="Course / Class")
    batch_id = fields.Many2one("school.batch", string="Batch / Division")

    donation_fee_id = fields.Many2one(
        "school.fee",
        string="Donation Fee",
        readonly=True
    )

    donation_paid = fields.Boolean(
        string="Donation Paid",
        compute="_compute_donation_paid",
        store=True
    )

    guardian_name = fields.Char(string="Guardian Name")
    guardian_relation = fields.Selection([
        ("father", "Father"),
        ("mother", "Mother"),
        ("brother", "Brother"),
        ("sister", "Sister"),
        ("other", "Other"),
    ], string="Relation")
    guardian_phone = fields.Char(string="Guardian Phone")
    guardian_email = fields.Char(string="Guardian Email")
    guardian_occupation = fields.Char(string="Guardian Occupation")
    guardian_address = fields.Text(string="Guardian Address")
    fee_generated = fields.Boolean(string="Fees Generated")

    date_of_birth = fields.Date(
        string="Date of Birth"
    )

    fee_ids = fields.One2many(
        "school.fee",
        "admission_id",
        string="Fee Details"
    )

    fee_count = fields.Integer(
        string="Fees",
        compute="_compute_fee_count"
    )

    api.depends("date_of_birth")

    @api.depends("date_of_birth")
    def _compute_age(self):
        for rec in self:
            rec.age = 0
            if rec.date_of_birth:
                today = fields.Date.today()
                rec.age = (
                        today.year
                        - rec.date_of_birth.year
                        - (
                                (today.month, today.day)
                                < (rec.date_of_birth.month, rec.date_of_birth.day)
                        )
                )

    def _compute_fee_count(self):
        for rec in self:
            rec.fee_count = len(rec.fee_ids)

    def action_view_admission_fees(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Donation Fee",
            "res_model": "school.fee",
            "view_mode": "list,form",
            "domain": [("admission_id", "=", self.id)],
            "context": {
                "default_admission_id": self.id,
                "default_fee_type": "donation",
                "default_academic_year_id": self.academic_year_id.id,
                "default_course_id": self.course_id.id,
                "default_batch_id": self.batch_id.id,
            },
        }

    @api.depends("donation_fee_id.state")
    def _compute_donation_paid(self):
        for rec in self:
            rec.donation_paid = rec.donation_fee_id.state == "paid"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["application_no"] = self.env["ir.sequence"].next_by_code("school.admission") or "New"

            if vals.get("student_id"):
                student = self.env["school.student"].browse(vals["student_id"])
                if not student.exists():
                    vals["student_id"] = False

        return super().create(vals_list)


    def action_submit(self):
        self.state = "submitted"

    def action_approve(self):
        self.state = "approved"
        self.seat_allocated = True

    def action_reject(self):
        self.state = "rejected"

    def action_waiting(self):
        self.state = "waiting"

    def action_enroll(self):
        for rec in self:

            if rec.state == "enrolled":
                raise UserError("Student is already enrolled.")


            if not rec.donation_fee_id:
                raise UserError("Please create donation fee before enrollment.")

            if rec.donation_fee_id.state != "paid":
                raise UserError("Donation fee must be paid before student enrollment.")

            if not rec.name:
                raise UserError("Applicant name is required before enrollment.")

            partner = self.env["res.partner"].create({
                "name": rec.name,
                "phone": rec.phone or False,
                "email": rec.email or False,
                "street": rec.address or False,
            })

            student = self.env["school.student"].with_context(
                from_admission=True
            ).create({
                "name": rec.name,
                "admission_no": rec.application_no,
                "age": rec.age,
                "gender": rec.gender,
                "admission_date": fields.Date.context_today(rec),
                "phone": rec.phone,
                "email": rec.email,
                "address": rec.address,
                "document": rec.document,
                "document_filename": rec.document_filename,

                "academic_year_id": rec.academic_year_id.id,
                "course_id": rec.course_id.id,
                "batch_id": rec.batch_id.id,

                "guardian_name": rec.guardian_name,
                "guardian_relation": rec.guardian_relation,
                "guardian_phone": rec.guardian_phone,
                "guardian_email": rec.guardian_email,
                "guardian_occupation": rec.guardian_occupation,
                "guardian_address": rec.guardian_address,

                "partner_id": partner.id,
                "admission_id": rec.id,
                "state": "admitted",
            })

            rec.student_id = student.id
            rec.donation_fee_id.student_id = student.id
            student.donation_fee_id = rec.donation_fee_id.id
            rec.state = "enrolled"

    def action_create_donation_fee(self):
        for rec in self:
            if rec.donation_fee_id:
                continue

            fee_structure = self.env["school.fee.structure"].search([
                ("academic_year_id", "=", rec.academic_year_id.id),
                ("course_id", "=", rec.course_id.id),
                ("active", "=", True),
            ], limit=1)

            if not fee_structure:
                raise UserError("No fee structure found for this Academic Year and Class.")

            donation_line = fee_structure.line_ids.filtered(
                lambda line: line.fee_type == "donation"
            )[:1]

            if not donation_line:
                raise UserError("Donation fee is not configured in fee structure.")

            fee = self.env["school.fee"].create({
                "student_id": rec.student_id.id if rec.student_id else False,
                "admission_id": rec.id,
                "academic_year_id": rec.academic_year_id.id,
                "course_id": rec.course_id.id,
                "batch_id": rec.batch_id.id,
                "fee_type": "donation",
                "amount": donation_line.amount,
                "paid_amount": 0,
                "payment_frequency": donation_line.payment_frequency or "yearly",
                "state": "draft",
            })

            rec.donation_fee_id = fee.id
            rec.state = "approved"
