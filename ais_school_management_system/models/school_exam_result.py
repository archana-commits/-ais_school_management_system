from odoo import models, fields, api


class SchoolExamResult(models.Model):
    _name = "school.exam.result"
    _description = "Exam Result"

    exam_schedule_id = fields.Many2one(
        "school.exam.schedule",
        string="Exam Schedule",
        required=True
    )

    course_id = fields.Many2one(
        related="exam_schedule_id.course_id",
        store=True
    )

    subject_id = fields.Many2one(
        related="exam_schedule_id.subject_id",
        store=True
    )

    exam_date = fields.Date(
        related="exam_schedule_id.exam_date",
        store=True
    )

    line_ids = fields.One2many(
        "school.exam.result.line",
        "result_id",
        string="Student Marks"
    )

    state = fields.Selection([
        ("draft", "Draft"),
        ("published", "Published"),
    ], default="draft")

    grade_system_id = fields.Many2one(
        "school.grade.system",
        string="Grading System",
        required=True,
        default=lambda self: self.env["school.grade.system"].search([], limit=1)
    )

    students_generated = fields.Boolean(default=False)


    def action_generate_students(self):
        self.line_ids.unlink()

        students = self.env["school.student"].search([
            ("course_id", "=", self.course_id.id)
        ])

        lines = []

        for student in students:
            lines.append((0, 0, {
                "student_id": student.id,
            }))


        self.line_ids = lines
        self.students_generated = True

    def action_publish(self):
        self.state = "published"


class SchoolExamResultLine(models.Model):
    _name = "school.exam.result.line"
    _description = "Exam Result Line"

    result_id = fields.Many2one("school.exam.result", ondelete="cascade")

    student_id = fields.Many2one(
        "school.student",
        string="Student",
        required=True
    )

    marks = fields.Float(string="Marks")

    max_marks = fields.Float(
        related="result_id.exam_schedule_id.max_marks",
        store=True
    )

    pass_marks = fields.Float(
        related="result_id.exam_schedule_id.pass_marks",
        store=True
    )

    percentage = fields.Float(
        string="Percentage",
        compute="_compute_grade",
        store=True
    )

    grade = fields.Char(
        string="Grade",
        compute="_compute_grade",
        store=True
    )

    grade_point = fields.Float(
        string="CGPA",
        compute="_compute_grade",
        store=True
    )

    status = fields.Selection([
        ("pass", "Pass"),
        ("fail", "Fail"),
    ], compute="_compute_grade", store=True)

    exam_schedule_id = fields.Many2one(
        related="result_id.exam_schedule_id",
        string="Exam Schedule",
        store=True
    )

    subject_id = fields.Many2one(
        related="result_id.subject_id",
        string="Subject",
        store=True
    )

    exam_date = fields.Date(
        related="result_id.exam_date",
        string="Exam Date",
        store=True
    )

    course_id = fields.Many2one(
        related="result_id.course_id",
        string="Class",
        store=True
    )


    grade_system_id = fields.Many2one(
        related="result_id.grade_system_id",
        string="Grading System",
        store=True,
        readonly=True
    )

    assignment_mark = fields.Float(
        string="Assignment Mark",
        compute="_compute_assignment_mark",
        store=True
    )

    assignment_id = fields.Many2one(
        "school.assignment",
        string="Assignment",
        compute="_compute_assignment_mark",
        store=True
    )


    @api.depends(
        "marks",
        "max_marks",
        "pass_marks",
        "result_id.grade_system_id",
        "result_id.grade_system_id.line_ids",
        "result_id.grade_system_id.line_ids.min_percentage",
        "result_id.grade_system_id.line_ids.max_percentage",
        "result_id.grade_system_id.line_ids.grade",
        "result_id.grade_system_id.line_ids.grade_point",
        "result_id.grade_system_id.line_ids.is_fail",
    )
    def _compute_grade(self):
        for rec in self:
            rec.percentage = 0.0
            rec.grade = "F"
            rec.grade_point = 0.0
            rec.status = "fail"

            if not rec.max_marks:
                continue

            rec.percentage = (rec.marks / rec.max_marks) * 100

            grade_system = rec.result_id.grade_system_id

            if not grade_system:
                continue

            grade_line = grade_system.line_ids.filtered(
                lambda line: line.min_percentage <= rec.percentage <= line.max_percentage
            )[:1]

            if grade_line:
                rec.grade = grade_line.grade
                rec.grade_point = grade_line.grade_point

                if rec.marks < rec.pass_marks or grade_line.is_fail:
                    rec.status = "fail"
                else:
                    rec.status = "pass"

    @api.onchange("marks")
    def _onchange_marks_update_grade(self):
        self._compute_grade()

    @api.depends("student_id", "subject_id", "course_id")
    def _compute_assignment_mark(self):
        for rec in self:
            rec.assignment_mark = 0.0
            rec.assignment_id = False

            submission = self.env["school.assignment.submission"].search([
                ("student_id", "=", rec.student_id.id),
                ("assignment_id.subject_id", "=", rec.subject_id.id),
                ("assignment_id.course_id", "=", rec.course_id.id),
                ("state", "=", "evaluated"),
            ], limit=1, order="id desc")

            if submission:
                rec.assignment_mark = submission.marks
                rec.assignment_id = submission.assignment_id.id

