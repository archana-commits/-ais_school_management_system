from odoo import models, fields, api
from odoo.exceptions import ValidationError


class SchoolExamSchedule(models.Model):
    _name = "school.exam.schedule"
    _description = "Exam Schedule"
    _rec_name = "exam_type"

    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")
    exam_type = fields.Selection([
        ("unit_test", "Unit Test"),
        ("mid_term", "Mid Term"),
        ("final", "Final Exam"),
    ], string="Exam Type", required=True)

    course_id = fields.Many2one("school.course", string="Class", required=True)
    batch_id = fields.Many2one("school.batch", string="Batch")
    subject_id = fields.Many2one("school.subject", string="Subject", required=True)

    exam_date = fields.Date(string="Exam Date", required=True)
    start_time = fields.Float(string="Start Time", required=True)
    end_time = fields.Float(string="End Time", required=True)

    room_no = fields.Char(string="Room No")
    invigilator_id = fields.Many2one("school.teacher", string="Invigilator")

    max_marks = fields.Float(string="Maximum Marks", default=100)
    pass_marks = fields.Float(string="Pass Marks", default=35)

    state = fields.Selection([
        ("draft", "Draft"),
        ("confirmed", "Confirmed"),
        ("done", "Done"),
        ("cancelled", "Cancelled"),
    ], default="draft")

    def action_confirm(self):
        self.state = "confirmed"

    def action_done(self):
        self.state = "done"

    def action_cancel(self):
        self.state = "cancelled"

    @api.constrains("start_time", "end_time")
    def _check_exam_time(self):
        for rec in self:
            if rec.end_time <= rec.start_time:
                raise ValidationError("End time must be greater than start time.")