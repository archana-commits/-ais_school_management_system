from odoo import models, fields, api
from odoo.exceptions import UserError


class SchoolAssignment(models.Model):
    _name = "school.assignment"
    _description = "School Assignment"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"

    name = fields.Char(string="Assignment Title", required=True, tracking=True)

    teacher_id = fields.Many2one(
        "school.teacher",
        string="Teacher",
        required=True
    )

    course_id = fields.Many2one(
        "school.course",
        string="Class",
        required=True
    )

    batch_id = fields.Many2one(
        "school.batch",
        string="Division / Batch"
    )

    subject_id = fields.Many2one(
        "school.subject",
        string="Subject",
        required=True
    )

    assign_date = fields.Date(
        string="Assigned Date",
        default=fields.Date.context_today
    )

    due_date = fields.Date(
        string="Due Date",
        required=True
    )

    description = fields.Html(string="Description")

    attachment = fields.Binary(string="Assignment File")
    attachment_filename = fields.Char(string="Filename")

    submission_ids = fields.One2many(
        "school.assignment.submission",
        "assignment_id",
        string="Submissions"
    )

    submission_count = fields.Integer(
        string="Submissions",
        compute="_compute_submission_count"
    )

    state = fields.Selection([
        ("draft", "Draft"),
        ("assigned", "Assigned"),
        ("closed", "Closed"),
    ], default="draft", tracking=True)

    total_mark = fields.Float(
        string="Total Mark",
        required=True,
    )



    def _compute_submission_count(self):
        for rec in self:
            rec.submission_count = len(rec.submission_ids)

    def action_assign(self):
        for rec in self:
            students = self.env["school.student"].search([
                ("course_id", "=", rec.course_id.id),
                ("batch_id", "=", rec.batch_id.id),
                ("state", "=", "active"),
            ])

            if not students:
                raise UserError("No active students found for this class/division.")

            for student in students:
                existing = self.env["school.assignment.submission"].search([
                    ("assignment_id", "=", rec.id),
                    ("student_id", "=", student.id),
                ], limit=1)

                if not existing:
                    self.env["school.assignment.submission"].create({
                        "assignment_id": rec.id,
                        "student_id": student.id,
                    })

            rec.state = "assigned"

    def action_close(self):
        self.state = "closed"

    def action_view_submissions(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Assignment Submissions",
            "res_model": "school.assignment.submission",
            "view_mode": "list,form",
            "domain": [("assignment_id", "=", self.id)],
            "context": {
                "default_assignment_id": self.id,
            },
        }


class SchoolAssignmentSubmission(models.Model):
    _name = "school.assignment.submission"
    _description = "Assignment Submission"
    _rec_name = "student_id"

    assignment_id = fields.Many2one(
        "school.assignment",
        string="Assignment",
        required=True,
        ondelete="cascade"
    )

    student_id = fields.Many2one(
        "school.student",
        string="Student",
        required=True
    )

    submitted_date = fields.Date(string="Submitted Date")

    submission_file = fields.Binary(string="Submitted File")
    submission_filename = fields.Char(string="Filename")

    marks = fields.Float(string="Obtained Mark")
    feedback = fields.Text(string="Feedback")

    state = fields.Selection([
        ("pending", "Pending"),
        ("submitted", "Submitted"),
        ("evaluated", "Evaluated"),
        ("late", "Late"),
    ], default="pending")

    is_late = fields.Boolean(
        string="Late Submission",
        compute="_compute_is_late",
        store=True
    )

    def action_submit(self):
        for rec in self:
            if not rec.submission_file:
                raise UserError("Please upload assignment file.")

            rec.submitted_date = fields.Date.context_today(rec)

            if rec.assignment_id.due_date and rec.submitted_date > rec.assignment_id.due_date:
                rec.state = "late"
            else:
                rec.state = "submitted"

    def action_evaluate(self):
        for rec in self:
            if rec.marks > rec.assignment_id.total_mark:
                raise UserError("Obtained mark cannot be greater than total mark.")

            rec.state = "evaluated"


    @api.depends("submitted_date", "assignment_id.due_date")
    def _compute_is_late(self):
        for rec in self:
            rec.is_late = False
            if rec.submitted_date and rec.assignment_id.due_date:
                rec.is_late = rec.submitted_date > rec.assignment_id.due_date