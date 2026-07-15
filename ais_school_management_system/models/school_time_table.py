from odoo import models, fields, api
from odoo.exceptions import ValidationError


class SchoolTimetable(models.Model):
    _name = "school.timetable"
    _description = "School Timetable"

    name = fields.Char(string="Timetable Name", required=True)
    academic_year_id = fields.Many2one("school.academic.year", required=True)
    course_id = fields.Many2one("school.course", string="Class", required=True)
    batch_id = fields.Many2one("school.batch", string="Batch / Division")
    line_ids = fields.One2many(
        "school.timetable.line",
        "timetable_id",
        string="Periods"
    )


class SchoolTimetableLine(models.Model):
    _name = "school.timetable.line"
    _description = "Timetable Period"
    _order = "day, start_time"

    timetable_id = fields.Many2one(
        "school.timetable",
        required=True,
        ondelete="cascade"
    )

    day = fields.Selection([
        ("monday", "Monday"),
        ("tuesday", "Tuesday"),
        ("wednesday", "Wednesday"),
        ("thursday", "Thursday"),
        ("friday", "Friday"),
        ("saturday", "Saturday"),
    ], required=True)

    subject_id = fields.Many2one("school.subject", string="Subject", required=True)
    teacher_id = fields.Many2one("school.teacher", string="Teacher")

    start_time = fields.Float(string="Start Time", required=True)
    end_time = fields.Float(string="End Time", required=True)

    room_no = fields.Char(string="Room No")

    @api.constrains("start_time", "end_time")
    def _check_time(self):
        for rec in self:
            if rec.end_time <= rec.start_time:
                raise ValidationError("End Time must be greater than Start Time.")

    @api.constrains("day", "start_time", "end_time", "timetable_id")
    def _check_period_overlap(self):
        for rec in self:
            domain = [
                ("id", "!=", rec.id),
                ("timetable_id", "=", rec.timetable_id.id),
                ("day", "=", rec.day),
                ("start_time", "<", rec.end_time),
                ("end_time", ">", rec.start_time),
            ]
            if self.search_count(domain):
                raise ValidationError(
                    "Another period already exists in this time slot."
                )