from odoo import models, fields, api
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta
from urllib.parse import quote
import requests



class SchoolStudent(models.Model):
    _name = "school.student"
    _description = "School Student"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Student Name", required=True)
    admission_no = fields.Char(string="Admission No")
    roll_no = fields.Char(string="Roll No")
    date_of_birth = fields.Date(
        string="Date of Birth"
    )
    age = fields.Integer(
        string="Age",
        compute="_compute_age",
        store=True
    )

    image_1920 = fields.Image(string="Student Photo")

    gender = fields.Selection([
        ("male", "Male"),
        ("female", "Female"),
        ("other", "Other"),
    ], string="Gender")

    admission_date = fields.Date(string="Admission Date")
    phone = fields.Char(string="Phone")
    email = fields.Char(string="Email")

    address = fields.Text(string="Address")

    document = fields.Binary(string="Student Document")
    document_filename = fields.Char(string="Document Filename")

    academic_history_ids = fields.One2many(
        "school.student.academic.history",
        "student_id",
        string="Academic History"
    )
    state = fields.Selection([
        ("draft", "Draft"),
        ("admitted", "Admitted"),
        ("active", "Active"),
        ("graduated", "Graduated"),
    ], string="Status", default="draft")

    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")
    course_id = fields.Many2one("school.course", string="Course / Class")
    batch_id = fields.Many2one("school.batch", string="Batch / Division")

    partner_id = fields.Many2one(
        "res.partner",
        string="Related Partner"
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
    fee_generated = fields.Boolean(string="Fee Generated", default=False)
    student_fee_line_ids = fields.One2many(
        "school.student.fee.line",
        "student_id",
        string="Fee Lines"
    )
    fee_structure_id = fields.Many2one(
        "school.fee.structure",
        string="Fee Structure"
    )
    total_fee_amount = fields.Float(
        string="Total Fee",
        compute="_compute_total_fee_amount",
        store=True
    )

    invoice_id = fields.Many2one(
        "account.move",
        string="Invoice",
        readonly=True
    )

    fee_ids = fields.One2many(
        "school.fee",
        "student_id",
        string="Fees"
    )

    fee_count = fields.Integer(
        string="Fees Count",
        compute="_compute_fee_count"
    )

    invoice_count = fields.Integer(
        string="Invoice Count",
        compute="_compute_invoice_count"
    )

    payment_frequency = fields.Selection([
        ("monthly", "Monthly"),
        ("quarterly", "Quarterly"),
        ("yearly", "Yearly"),
    ], string="Payment Frequency", default="yearly", required=True)

    payment_line_ids = fields.One2many(
        "school.student.payment.line",
        "student_id",
        string="Payment Lines"
    )

    exam_result_line_ids = fields.One2many(
        "school.exam.result.line",
        "student_id",
        string="Exam Results"
    )

    exam_schedule_id = fields.Many2one(
        "school.exam.schedule",
        string="Exam Schedule"
    )

    filtered_exam_result_line_ids = fields.One2many(
        "school.exam.result.line",
        compute="_compute_filtered_exam_results",
        string="Exam Results"
    )

    assignment_submission_ids = fields.One2many(
        "school.assignment.submission",
        "student_id",
        string="Assignment Results"
    )

    use_transport = fields.Boolean(string="Use Transport")

    transport_route_id = fields.Many2one(
        "school.transport.route",
        string="Bus Route"
    )
    transport_stop_id = fields.Many2one(
        "school.transport.stop",
        string="Bus Stop"
    )
    transport_bus_id = fields.Many2one(
        "school.transport.bus",
        string="Bus"
    )
    transport_fee = fields.Float(
        string="Transport Fee",
        related="transport_stop_id.fee_amount",
        readonly=True

    )

    use_hostel = fields.Boolean(string="Use Hostel")

    hostel_allocation_ids = fields.One2many(
        "school.hostel.allocation",
        "student_id",
        string="Hostel Allocations"
    )

    active_hostel_allocation_id = fields.Many2one(
        "school.hostel.allocation",
        string="Active Hostel Allocation"
    )

    hostel_id = fields.Many2one(
        related="active_hostel_allocation_id.hostel_id",
        string="Hostel",
        readonly=True
    )

    hostel_room_id = fields.Many2one(
        related="active_hostel_allocation_id.room_id",
        string="Room",
        readonly=True
    )

    hostel_fee = fields.Float(
        related="active_hostel_allocation_id.fee_amount",
        string="Hostel Fee",
        readonly=True
    )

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

    admission_id = fields.Many2one(
        "school.admission",
        string="Admission",
        readonly=True
    )

    student_user_id = fields.Many2one("res.users", string="Student Portal User")
    parent_user_id = fields.Many2one("res.users", string="Parent Portal User")

    document_ids = fields.One2many(
        "school.student.document",
        "student_id",
        string="Documents"
    )
    attendance_line_ids = fields.One2many(
        "school.student.attendance.line",
        "student_id",
        string="Attendance"
    )

    document_count = fields.Integer(
        string="Documents",
        compute="_compute_document_count"
    )



    def _compute_document_count(self):
        for rec in self:
            rec.document_count = len(rec.document_ids)

    @api.depends("date_of_birth")
    def _compute_age(self):
        for rec in self:
            rec.age = 0
            if rec.date_of_birth:
                today = fields.Date.today()
                rec.age = (
                        today.year - rec.date_of_birth.year
                )

    @api.depends("donation_fee_id.state")
    def _compute_donation_paid(self):
        for rec in self:
            rec.donation_paid = rec.donation_fee_id.state == "paid"

    def action_create_donation_fee(self):
        for rec in self:
            if rec.donation_fee_id:
                continue

            fee = self.env["school.fee"].create({
                "student_id": rec.id,
                "academic_year_id": rec.academic_year_id.id,
                "course_id": rec.course_id.id,
                "batch_id": rec.batch_id.id,
                "fee_type": "donation",
                "amount": 10000,
                "paid_amount": 0,
                "state": "draft",
            })

            rec.donation_fee_id = fee.id

    @api.onchange("use_transport", "use_hostel", "academic_year_id", "course_id")
    def _onchange_optional_fees(self):
        self._onchange_course_fee_structure()

    def _compute_fee_count(self):
        for rec in self:
            rec.fee_count = len(rec.fee_ids)

    def _compute_invoice_count(self):
        for rec in self:
            rec.invoice_count = self.env["account.move"].search_count([
                ("partner_id", "=", rec.partner_id.id),
                ("move_type", "=", "out_invoice"),
            ]) if rec.partner_id else 0

    @api.model_create_multi
    def create(self, vals_list):
        students = super().create(vals_list)

        
        if self.env.context.get("from_admission"):
            return students

        for student in students:
            admission = self.env["school.admission"].create({
                "name": student.name,
                "student_id": student.id,
                "age": student.age,
                "gender": student.gender,
                "phone": student.phone,
                "email": student.email,
                "address": student.address,
                "academic_year_id": student.academic_year_id.id,
                "course_id": student.course_id.id,
                "batch_id": student.batch_id.id,
                "guardian_name": student.guardian_name,
                "guardian_relation": student.guardian_relation,
                "guardian_phone": student.guardian_phone,
                "guardian_email": student.guardian_email,
                "guardian_occupation": student.guardian_occupation,
                "guardian_address": student.guardian_address,
                "state": "enrolled",
                "seat_allocated": True,
            })

            student.admission_id = admission.id

        return students

    def action_admit(self):
        for rec in self:
            if not rec.donation_fee_id:
                raise UserError("Please create donation fee before admission.")

            if rec.donation_fee_id.state != "paid":
                raise UserError("Donation fee must be paid before admission.")

            rec.state = "admitted"

    def action_active(self):
        for rec in self:
            if rec.state != "admitted":
                raise UserError("Only admitted students can be activated.")
            rec.state = "active"

    def action_promote(self):
        self.ensure_one()

        if self.state != "active":
            raise UserError("Only active students can be promoted.")

        return {
            "type": "ir.actions.act_window",
            "name": "Promote Student",
            "res_model": "school.student.promotion.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_student_id": self.id,
            },
        }

    def action_open_promotion_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Promote Student",
            "res_model": "school.student.promotion.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_student_id": self.id,
            },
        }

    def action_graduate(self):
        for rec in self:
            if rec.state != "active":
                raise UserError("Only active students can be graduated.")

            rec.academic_history_ids = [(0, 0, {
                "academic_year_id": rec.academic_year_id.id,
                "course_id": rec.course_id.id,
                "batch_id": rec.batch_id.id,
                "roll_no": rec.roll_no,
                "result": "passed",
                "remarks": "Student graduated successfully.",
            })]

            rec.state = "graduated"

    def action_view_documents(self):
        self.ensure_one()

        return {
            "type": "ir.actions.act_window",
            "name": "Student Documents",
            "res_model": "school.student.document",
            "view_mode": "list,form",
            "domain": [("student_id", "=", self.id)],
            "context": {
                "default_student_id": self.id,
            },
        }


    @api.onchange("academic_year_id", "course_id")
    def _onchange_course_fee_structure(self):
        for rec in self:
            rec.fee_structure_id = False
            rec.student_fee_line_ids = [(5, 0, 0)]

            if not rec.academic_year_id or not rec.course_id:
                return

            fee_structure = self.env["school.fee.structure"].search([
                ("academic_year_id", "=", rec.academic_year_id.id),
                ("course_id", "=", rec.course_id.id),
                ("active", "=", True),
            ], limit=1)

            if fee_structure:
                rec.fee_structure_id = fee_structure.id

                lines = []
                for line in fee_structure.line_ids:
                    if line.fee_type == "donation":
                        continue

                    if line.fee_type == "bus" and not rec.use_transport:
                        continue

                    if line.fee_type == "hostel" and not rec.use_hostel:
                        continue

                    lines.append((0, 0, {
                        "fee_type": line.fee_type,
                        "amount": line.amount,
                        "optional_fee": line.optional_fee,
                        "payment_frequency": line.payment_frequency,
                    }))

                rec.student_fee_line_ids = lines

    @api.depends("student_fee_line_ids.amount")
    def _compute_total_fee_amount(self):
        for rec in self:
            rec.total_fee_amount = sum(rec.student_fee_line_ids.mapped("amount"))

    @api.depends("exam_schedule_id", "exam_result_line_ids")
    def _compute_filtered_exam_results(self):
        for rec in self:
            if rec.exam_schedule_id:
                rec.filtered_exam_result_line_ids = rec.exam_result_line_ids.filtered(
                    lambda l: l.exam_schedule_id.id == rec.exam_schedule_id.id
                )
            else:
                rec.filtered_exam_result_line_ids = rec.exam_result_line_ids

    def action_generate_fee_lines(self):
        for rec in self:
            if not rec.academic_year_id or not rec.course_id:
                raise UserError("Please select Academic Year and Course/Class first.")

            fee_structure = self.env["school.fee.structure"].search([
                ("academic_year_id", "=", rec.academic_year_id.id),
                ("course_id", "=", rec.course_id.id),
                ("active", "=", True),
            ], limit=1)

            if not fee_structure:
                raise UserError("No fee structure found for this Academic Year and Class.")

            rec.fee_structure_id = fee_structure.id

            fee_lines = [(5, 0, 0)]

            for line in fee_structure.line_ids:
                if line.fee_type == "donation":
                    continue

                if line.fee_type == "bus" and not rec.use_transport:
                    continue

                if line.fee_type == "hostel" and not rec.use_hostel:
                    continue

                fee_lines.append((0, 0, {
                    "fee_type": line.fee_type,
                    "amount": line.amount,
                    "optional_fee": line.optional_fee,
                    "payment_frequency": line.payment_frequency,
                }))

            rec.student_fee_line_ids = fee_lines
            total_amount = sum(rec.student_fee_line_ids.mapped("amount"))

            rec.payment_line_ids = [(5, 0, 0)]

            if rec.payment_frequency == "monthly":
                count = 12
                label = "Month"
                gap = 1
            elif rec.payment_frequency == "quarterly":
                count = 4
                label = "Quarter"
                gap = 3
            else:
                count = 1
                label = "Year"
                gap = 12

            installment_amount = total_amount / count
            start_date = rec.admission_date or fields.Date.context_today(rec)

            payment_lines = []
            for i in range(count):
                payment_lines.append((0, 0, {
                    "name": "%s %s" % (label, i + 1),
                    "due_date": start_date + relativedelta(months=i * gap),
                    "amount": installment_amount,
                    "state": "draft",
                }))

            rec.payment_line_ids = payment_lines
            rec.fee_generated = True

    def action_view_student_invoices(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Invoices",
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [
                ("partner_id", "=", self.partner_id.id),
                ("move_type", "=", "out_invoice"),
            ],
            "context": {"default_move_type": "out_invoice"},
        }

    def action_print_report_card(self):
        self.ensure_one()

        result_lines = self.env["school.exam.result.line"].search([
            ("student_id", "=", self.id),
            ("result_id.state", "=", "published"),
            ("result_id.exam_schedule_id.exam_type", "=", self.exam_type),
        ])

        if not result_lines:
            raise UserError("No published exam result found.")

        return self.env.ref(
            "ais_school_management_system.action_report_student_report_card"
        ).report_action(self)

    def action_create_portal_user(self):
        for student in self:
            if student.student_user_id or student.parent_user_id:
                raise UserError("Portal users already created for this student.")

            if not student.email:
                raise UserError("Please set student email before creating student portal user.")

            if not student.guardian_email:
                raise UserError("Please set guardian email before creating parent portal user.")

            student_group = self.env.ref("ais_school_management_system.group_school_student")
            parent_group = self.env.ref("ais_school_management_system.group_school_parent")

            # Student Partner
            if not student.partner_id:
                student_partner = self.env["res.partner"].sudo().create({
                    "name": student.name,
                    "email": student.email,
                    "phone": student.phone,
                })
                student.partner_id = student_partner.id
            else:
                student_partner = student.partner_id
                student_partner.sudo().write({
                    "email": student.email,
                    "phone": student.phone,
                })

            # Parent Partner
            parent_partner = self.env["res.partner"].sudo().search([
                ("email", "=", student.guardian_email)
            ], limit=1)

            if not parent_partner:
                parent_partner = self.env["res.partner"].sudo().create({
                    "name": student.guardian_name or "Parent of %s" % student.name,
                    "email": student.guardian_email,
                    "phone": student.guardian_phone,
                    "street": student.guardian_address,
                })

            # Parent User
            parent_user = self.env["res.users"].sudo().search([
                ("login", "=", student.guardian_email)
            ], limit=1)

            if not parent_user:
                parent_user = self.env["res.users"].sudo().create({
                    "name": parent_partner.name,
                    "login": student.guardian_email,
                    "email": student.guardian_email,
                    "partner_id": parent_partner.id,
                    "group_ids": [(6, 0, [parent_group.id])],
                })

            student.parent_user_id = parent_user.id

            # Student User
            student_user = self.env["res.users"].sudo().search([
                ("login", "=", student.email)
            ], limit=1)

            if not student_user:
                student_user = self.env["res.users"].sudo().create({
                    "name": student.name,
                    "login": student.email,
                    "email": student.email,
                    "partner_id": student_partner.id,
                    "group_ids": [(6, 0, [student_group.id])],
                })

            student.student_user_id = student_user.id





class SchoolStudentFeeLine(models.Model):
    _name = "school.student.fee.line"
    _description = "Student Fee Line"

    student_id = fields.Many2one("school.student", ondelete="cascade")

    fee_type = fields.Selection([
        ("tuition", "Tuition"),
        ("bus", "Bus"),
        ("hostel", "Hostel"),
        ("library", "Library"),
        ("sports", "Sports"),
        ("annual", "Annual Day"),
        ("lab", "Lab"),
        ("other", "Other"),
    ], string="Fee Type", required=True)

    amount = fields.Float(string="Amount")

    optional_fee = fields.Boolean(string="Optional Fee")

    payment_frequency = fields.Selection([
        ("monthly", "Monthly"),
        ("quarterly", "Quarterly"),
        ("yearly", "Yearly"),
    ], string="Payment Frequency")


class SchoolStudentPaymentLine(models.Model):
    _name = "school.student.payment.line"
    _description = "Student Payment Line"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    student_id = fields.Many2one("school.student", ondelete="cascade")
    name = fields.Char(string="Installment")
    due_date = fields.Date(string="Due Date")
    amount = fields.Float(string="Amount")
    invoice_id = fields.Many2one("account.move", string="Invoice", readonly=True)

    state = fields.Selection([
        ("draft", "Draft"),
        ("invoiced", "Invoiced"),
        ("paid", "Paid"),
    ], default="draft")


    def action_create_invoice(self):
        for rec in self:
            if rec.invoice_id:
                raise UserError("Invoice already created for this payment line.")

            student = rec.student_id

            if not student.admission_id:
                raise UserError("Admission is missing for this student.")

            if not student.partner_id:
                partner = self.env["res.partner"].create({
                    "name": student.name,
                    "phone": student.phone,
                    "email": student.email,
                })
                student.partner_id = partner.id

            income_account = self.env["account.account"].search([
                ("account_type", "=", "income")
            ], limit=1)

            if not income_account:
                raise UserError("Please configure an income account.")

            invoice = self.env["account.move"].create({
                "move_type": "out_invoice",
                "partner_id": student.partner_id.id,
                "invoice_date": fields.Date.context_today(self),
                "invoice_date_due": rec.due_date,
                "invoice_line_ids": [(0, 0, {
                    "name": "%s - %s" % (student.name, rec.name),
                    "quantity": 1,
                    "price_unit": rec.amount,
                    "account_id": income_account.id,
                })],
            })

            rec.invoice_id = invoice.id
            rec.state = "invoiced"

            self.env["school.fee"].create({
                "student_id": student.id,
                "admission_id": student.admission_id.id,
                "academic_year_id": student.academic_year_id.id,
                "course_id": student.course_id.id,
                "batch_id": student.batch_id.id,
                "fee_date": fields.Date.context_today(self),
                "amount": rec.amount,
                "paid_amount": 0.0,
                "due_date": rec.due_date,
                "payment_frequency": student.payment_frequency,
                "invoice_id": invoice.id,
                "state": "draft",
            })


            return {
                "type": "ir.actions.act_window",
                "name": "Invoice",
                "res_model": "account.move",
                "view_mode": "form",
                "res_id": invoice.id,
                "target": "current",
            }

    def action_send_due_reminder(self):
        template = self.env.ref(
            "ais_school_management_system.email_template_payment_due_reminder",
            raise_if_not_found=False
        )

        if not template:
            print("Payment due reminder template not found")
            return False

        for line in self:
            if not line.student_id:
                continue

            email_to = line.student_id.email or line.student_id.guardian_email

            if not email_to:
                print("No email found for student:", line.student_id.name)
                continue

            template.send_mail(line.id, force_send=True)

        return True

    @api.model
    def cron_send_payment_due_reminder(self):
        today = fields.Date.context_today(self)

        overdue_lines = self.search([
            ("due_date", "<=", today),
            ("state", "!=", "paid"),
        ])

        overdue_lines.action_send_due_reminder()
        return True

    def action_send_whatsapp_reminder(self):
        for rec in self:
            if rec.state == "paid":
                continue

            student = rec.student_id
            if not student:
                continue

            phone = student.guardian_phone or student.phone
            if not phone:
                raise UserError("Guardian / Student phone number not found.")

            message = (
                          "Dear Parent, fee payment is pending for %s. "
                          "Installment: %s, Amount: %.2f, Due Date: %s. "
                          "Please complete the payment at the earliest."
                      ) % (
                          student.name,
                          rec.name or "",
                          rec.amount,
                          rec.due_date or "",
                      )

            rec.message_post(body="WhatsApp Reminder: %s" % message)

        return True

    def action_open_whatsapp_reminder(self):
        self.ensure_one()

        student = self.student_id
        phone = student.guardian_phone or student.phone

        if not phone:
            raise UserError("Guardian / Student phone number not found.")

        phone = phone.replace(" ", "").replace("+", "").replace("-", "")

        if len(phone) == 10:
            phone = "91" + phone

        message = (
                      "Dear Parent, fee payment is pending for %s. "
                      "Installment: %s, Amount: %.2f, Due Date: %s. "
                      "Please complete the payment at the earliest."
                  ) % (
                      student.name,
                      self.name or "",
                      self.amount,
                      self.due_date or "",
                  )

        url = "https://wa.me/%s?text=%s" % (
            phone,
            quote(message)
        )

        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "new",
        }



class SchoolStudentAcademicHistory(models.Model):
    _name = "school.student.academic.history"
    _description = "Student Academic History"

    student_id = fields.Many2one("school.student", ondelete="cascade")
    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")
    course_id = fields.Many2one("school.course", string="Class")
    batch_id = fields.Many2one("school.batch", string="Batch")
    roll_no = fields.Char(string="Roll No")

    result = fields.Selection([
        ("passed", "Passed"),
        ("failed", "Failed"),
        ("promoted", "Promoted"),
    ], string="Result")

    total_marks = fields.Float(string="Total Marks")
    max_marks = fields.Float(string="Max Marks")
    percentage = fields.Float(string="Percentage")
    grade = fields.Char(string="Grade")
    grade_point = fields.Float(string="Grade Point")
    remarks = fields.Text(string="Remarks")



class SchoolStudentDocument(models.Model):
    _name = "school.student.document"
    _description = "Student Documents"

    student_id = fields.Many2one(
        "school.student",
        required=True,
        ondelete="cascade"
    )

    document_type = fields.Selection([
        ("birth", "Birth Certificate"),
        ("tc", "Transfer Certificate"),
        ("aadhaar", "Aadhaar"),
        ("photo", "Photo"),
        ("marklist", "Mark List"),
        ("medical", "Medical Certificate"),
        ("other", "Other"),
    ], required=True)

    name = fields.Char("Document Name")

    file = fields.Binary("File")
    filename = fields.Char("Filename")

    remarks = fields.Text("Remarks")
