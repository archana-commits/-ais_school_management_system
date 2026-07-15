from odoo import models, fields, api


class SchoolTeacher(models.Model):
    _name = "school.teacher"
    _description = "Teacher"
    _rec_name = "employee_id"


    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee"
    )

    image_1920 = fields.Image(string="Photo")

    staff_id = fields.Char(
        string="Staff ID",
        readonly=True,
        copy=False,
        default="New"
    )


    staff_type = fields.Selection([
        ("teacher", "Teacher"),
        ("driver", "Driver"),
        ("librarian", "Librarian"),
        ("lab_assistant", "Lab Assistant"),
        ("sports_trainer", "Sports Trainer"),
        ("counsellor", "Counsellor"),
        ("accountant", "Accountant"),
        ("receptionist", "Receptionist"),
        ("office_staff", "Office Staff"),
        ("warden", "Hostel Warden"),
        ("security", "Security"),
        ("cleaner", "Cleaner"),
    ], string="Staff Type", required=True)

    license_no = fields.Char(string="License Number")
    license_expiry = fields.Date(string="License Expiry Date")

    gender = fields.Selection([
        ("male", "Male"),
        ("female", "Female"),
        ("other", "Other"),
    ], string="Gender")


    date_of_birth = fields.Date(string="Date of Birth")

    age = fields.Integer(
        string="Age",
        compute="_compute_age",
        store=True
    )

    phone = fields.Char(string="Phone")
    mobile = fields.Char(string="Mobile")
    email = fields.Char(string="Email")

    address = fields.Text(string="Address")

    joining_date = fields.Date(string="Joining Date")

    qualification = fields.Char(string="Qualification")

    experience = fields.Float(string="Experience (Years)")

    subject_ids = fields.Many2many(
        "school.subject",
        string="Subjects"
    )

    course_ids = fields.Many2many(
        "school.course",
        string="Classes"
    )

    class_teacher_course_id = fields.Many2one(
        "school.course",
        string="Class Teacher Of"
    )

    timetable_line_ids = fields.One2many(
        "school.timetable.line",
        "teacher_id",
        string="Timetable"
    )

    salary = fields.Float(string="Salary")

    work_type = fields.Selection([
        ("full_time", "Full Time"),
        ("part_time", "Part Time"),
        ("temporary", "Temporary"),
    ], string="Work Type")

    blood_group = fields.Selection([
        ("a+", "A+"),
        ("a-", "A-"),
        ("b+", "B+"),
        ("b-", "B-"),
        ("o+", "O+"),
        ("o-", "O-"),
        ("ab+", "AB+"),
        ("ab-", "AB-"),
    ], string="Blood Group")

    emergency_contact = fields.Char(
        string="Emergency Contact"
    )

    active = fields.Boolean(default=True)

    notes = fields.Text(string="Notes")

    assignment_ids = fields.One2many(
        "school.assignment",
        "teacher_id",
        string="Assignments"
    )

    expense_ids = fields.One2many(
        "school.expense",
        "teacher_id",
        string="Expenses"
    )


    salary_payment_ids = fields.One2many(
        "school.salary.payment",
        "teacher_id",
        string="Salary Payments"
    )

    marital_status = fields.Selection([
        ("single", "Single"),
        ("married", "Married"),
    ], string="Marital Status")

    nationality = fields.Char(string="Nationality")
    id_proof_type = fields.Selection([
        ("aadhaar", "Aadhaar"),
        ("pan", "PAN"),
        ("passport", "Passport"),
        ("driving_license", "Driving License"),
        ("other", "Other"),
    ], string="ID Proof Type")

    id_proof_no = fields.Char(string="ID Proof Number")

    bank_name = fields.Char(string="Bank Name")
    bank_account_no = fields.Char(string="Account Number")
    ifsc_code = fields.Char(string="IFSC Code")

    experience_certificate = fields.Binary(string="Experience Certificate")
    experience_certificate_filename = fields.Char(string="Certificate Filename")

    joining_status = fields.Selection([
        ("probation", "Probation"),
        ("confirmed", "Confirmed"),
        ("resigned", "Resigned"),
        ("terminated", "Terminated"),
    ], string="Joining Status", default="probation")

    leaving_date = fields.Date(string="Leaving Date")

    class_student_ids = fields.One2many(
        "school.student",
        compute="_compute_class_students",
        string="Class Students"
    )

    class_student_count = fields.Integer(
        compute="_compute_class_students",
        string="Students"
    )

    @api.depends("class_teacher_course_id")
    def _compute_class_students(self):
        Student = self.env["school.student"]
        for rec in self:
            if rec.staff_type == "teacher" and rec.class_teacher_course_id:
                students = Student.search([
                    ("course_id", "=", rec.class_teacher_course_id.id),
                    ("state", "=", "active"),
                ])
                rec.class_student_ids = students
                rec.class_student_count = len(students)
            else:
                rec.class_student_ids = False
                rec.class_student_count = 0


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("staff_id", "New") == "New":
                vals["staff_id"] = self.env["ir.sequence"].next_by_code(
                    "school.teacher"
                ) or "New"

        return super().create(vals_list)


    @api.depends("date_of_birth")
    def _compute_age(self):
        for rec in self:
            rec.age = 0
            if rec.date_of_birth:
                today = fields.Date.today()
                rec.age = (
                    today.year - rec.date_of_birth.year
                )

