from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError


class SchoolStudentAttendance(models.Model):
    _name = "school.student.attendance"
    _description = "Student Attendance"
    _rec_name = "date"

    date = fields.Date(default=fields.Date.context_today, required=True)
    academic_year_id = fields.Many2one("school.academic.year")
    course_id = fields.Many2one("school.course", string="Academic Class", required=True)
    batch_id = fields.Many2one("school.batch")
    faculty_id = fields.Many2one("school.teacher", string="Faculty")

    attendance_type = fields.Selection([
        ("daily", "Daily"),
        ("subject", "Subject Wise"),
    ], default="daily", required=True)

    subject_id = fields.Many2one(
        "school.subject",
        string="Subject",
        domain="[('course_id', '=', course_id)]"
    )

    line_ids = fields.One2many(
        "school.student.attendance.line",
        "attendance_id",
        string="Attendance Lines"
    )

    total_students = fields.Integer(compute="_compute_attendance_count")
    present_students = fields.Integer(compute="_compute_attendance_count")
    absent_students = fields.Integer(compute="_compute_attendance_count")

    state = fields.Selection([
        ("draft", "Draft"),
        ("confirmed", "Confirmed"),
    ], default="draft")

    available_subject_ids = fields.Many2many(
        "school.subject",
        compute="_compute_available_subjects",
        string="Available Subjects"
    )

    students_loaded = fields.Boolean(default=False)

    def action_load_students(self):
        for rec in self:
            if not rec.course_id:
                raise UserError("Please select Academic Class.")

            if rec.attendance_type == "subject":
                if not rec.subject_id:
                    raise UserError("Please select Subject.")
                if not rec.faculty_id:
                    raise UserError("Please select Faculty.")

            domain = [("course_id", "=", rec.course_id.id)]

            if rec.batch_id:
                domain.append(("batch_id", "=", rec.batch_id.id))

            students = self.env["school.student"].search(domain)

            if not students:
                raise UserError("No students found for selected class/batch.")

            rec.line_ids = [(5, 0, 0)]

            lines = []
            for student in students:
                lines.append((0, 0, {
                    "student_id": student.id,
                    "roll_no": student.roll_no,
                    "present": True,
                    "absent": False,
                    "status": "present",
                }))

            rec.line_ids = lines
            rec.students_loaded = True

    @api.depends("line_ids.present", "line_ids.absent")
    def _compute_attendance_count(self):
        for rec in self:
            rec.total_students = len(rec.line_ids)
            rec.present_students = len(rec.line_ids.filtered(lambda l: l.present))
            rec.absent_students = len(rec.line_ids.filtered(lambda l: l.absent))

    def action_confirm(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError("Please generate students before confirming.")

            if rec.attendance_type == "subject":
                if not rec.subject_id:
                    raise UserError("Please select Subject.")
                if not rec.faculty_id:
                    raise UserError("Please select Faculty.")

            rec.state = "confirmed"
            rec.action_send_absent_mail()

    @api.onchange("attendance_type")
    def _onchange_attendance_type(self):
        for rec in self:
            if rec.attendance_type == "daily":
                rec.subject_id = False
                rec.faculty_id = False

    @api.depends("faculty_id")
    def _compute_available_subjects(self):
        for rec in self:
            rec.available_subject_ids = rec.faculty_id.subject_ids if rec.faculty_id else False

    @api.onchange("faculty_id")
    def _onchange_faculty_id(self):
        for rec in self:
            rec.subject_id = False

    def action_send_absent_mail(self):
        template = self.env.ref(
            "ais_school_management_system.email_template_student_absent_alert"
        )

        for rec in self:
            absent_lines = rec.line_ids.filtered(
                lambda l: l.absent or l.status == "absent"
            )

            sent_count = 0

            for line in absent_lines:
                if line.student_id.guardian_email:
                    template.send_mail(line.id, force_send=True)
                    sent_count += 1

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Success",
                "message": "Absent mail sent successfully.",
                "type": "success",
                "sticky": False,
            }
        }

    def action_print_attendance_report(self):
        self.ensure_one()
        return self.env.ref(
            "ais_school_management_system.action_report_student_attendance"
        ).report_action(self)


class SchoolStudentAttendanceLine(models.Model):
    _name = "school.student.attendance.line"
    _description = "Student Attendance Line"

    attendance_id = fields.Many2one("school.student.attendance", ondelete="cascade")
    student_id = fields.Many2one("school.student", required=True)
    roll_no = fields.Char(string="Enrollment No")

    present = fields.Boolean(string="Present", default=True)
    absent = fields.Boolean(string="Absent", default=False)

    status = fields.Selection([
        ("present", "Present"),
        ("absent", "Absent"),
    ], default="present", required=True)

    attendance_date = fields.Date(
        string="Attendance Date",
        related="attendance_id.date",
        store=True,
        readonly=True
    )

    attendance_type = fields.Selection(
        related="attendance_id.attendance_type",
        string="Type",
        store=True,
        readonly=True
    )

    subject_id = fields.Many2one(
        related="attendance_id.subject_id",
        string="Subject",
        store=True,
        readonly=True
    )

    faculty_id = fields.Many2one(
        related="attendance_id.faculty_id",
        string="Faculty",
        store=True,
        readonly=True
    )

    remarks = fields.Char()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("absent"):
                vals["present"] = False
                vals["status"] = "absent"
            elif vals.get("present"):
                vals["absent"] = False
                vals["status"] = "present"
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("absent"):
            vals["present"] = False
            vals["status"] = "absent"

        elif vals.get("present"):
            vals["absent"] = False
            vals["status"] = "present"

        return super().write(vals)

    @api.onchange("present")
    def _onchange_present(self):
        for rec in self:
            if rec.present:
                rec.absent = False
                rec.status = "present"

    @api.onchange("absent")
    def _onchange_absent(self):
        for rec in self:
            if rec.absent:
                rec.present = False
                rec.status = "absent"

    @api.depends("present", "absent")
    def _compute_status(self):
        for rec in self:
            if rec.absent:
                rec.status = "absent"
            else:
                rec.status = "present"


class SchoolTeacherAttendance(models.Model):
    _name = "school.teacher.attendance"
    _description = "Teacher Attendance"
    _rec_name = "teacher_id"
    _order = "date desc"

    teacher_id = fields.Many2one(
        "school.teacher",
        string="Staff",
        required=True
    )

    date = fields.Date(
        string="Date",
        default=fields.Date.context_today,
        required=True
    )

    staff_type = fields.Selection(
        related="teacher_id.staff_type",
        string="Staff Type",
        store=True,
        readonly=True
    )

    check_in = fields.Datetime(string="Check In")
    check_out = fields.Datetime(string="Check Out")

    status = fields.Selection([
        ("present", "Present"),
        ("absent", "Absent"),
    ], string="Status", default="present", required=True)

    remarks = fields.Char(string="Remarks")

    _sql_constraints = [
        (
            "unique_teacher_attendance",
            "unique(teacher_id, date)",
            "Attendance already marked for this staff on this date!"
        )
    ]

    def action_check_in(self):
        for rec in self:
            rec.check_in = fields.Datetime.now()
            rec.status = "present"

    def action_check_out(self):
        for rec in self:
            if not rec.check_in:
                raise UserError("Please check in first.")
            rec.check_out = fields.Datetime.now()

    @api.constrains("check_in", "check_out")
    def _check_time(self):
        for rec in self:
            if rec.check_in and rec.check_out and rec.check_out < rec.check_in:
                raise ValidationError("Check Out time cannot be before Check In time.")


class SchoolLeaveRequest(models.Model):
    _name = "school.leave.request"
    _description = "School Leave Request"
    _rec_name = "name"

    name = fields.Char(string="Reason", required=True)

    leave_type = fields.Selection([
        ("student", "Student"),
        ("teacher", "Teacher"),
    ], required=True, default="student")

    student_id = fields.Many2one("school.student", string="Student")
    teacher_id = fields.Many2one("school.teacher", string="Teacher")

    date_from = fields.Date(string="Start Date", required=True)
    date_to = fields.Date(string="End Date", required=True)

    total_days = fields.Integer(
        string="Total Days",
        compute="_compute_total_days",
        store=True
    )

    description = fields.Text(string="Description")

    state = fields.Selection([
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ], default="draft", tracking=True)

    approved_by = fields.Many2one(
        "res.users",
        string="Approved By",
        readonly=True
    )

    approved_date = fields.Datetime(
        string="Approved Date",
        readonly=True
    )

    @api.depends("date_from", "date_to")
    def _compute_total_days(self):
        for rec in self:
            if rec.date_from and rec.date_to:
                rec.total_days = (rec.date_to - rec.date_from).days + 1
            else:
                rec.total_days = 0

    @api.constrains("date_from", "date_to")
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_to < rec.date_from:
                raise ValidationError("End Date cannot be before Start Date.")

    @api.constrains("leave_type", "student_id", "teacher_id")
    def _check_applicant(self):
        for rec in self:
            if rec.leave_type == "student" and not rec.student_id:
                raise ValidationError("Please select a student.")

            if rec.leave_type == "teacher" and not rec.teacher_id:
                raise ValidationError("Please select a teacher.")

    @api.onchange("leave_type")
    def _onchange_leave_type(self):
        self.student_id = False
        self.teacher_id = False

    def action_submit(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError("Only draft leave requests can be submitted.")
            rec.state = "submitted"

    def action_approve(self):
        for rec in self:
            if rec.state != "submitted":
                raise UserError("Only submitted leave requests can be approved.")

            rec.state = "approved"
            rec.approved_by = self.env.user.id
            rec.approved_date = fields.Datetime.now()

    def action_reject(self):
        for rec in self:
            if rec.state != "submitted":
                raise UserError("Only submitted leave requests can be rejected.")

            rec.state = "rejected"
