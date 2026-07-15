from odoo import models, fields
from odoo import api



class SchoolAcademicYear(models.Model):
    _name = "school.academic.year"
    _description = "Academic Year"

    name = fields.Char(string="Academic Year", required=True)
    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)
    active = fields.Boolean(default=True)


class SchoolCourse(models.Model):
    _name = "school.course"
    _description = "Course / Class"

    name = fields.Char(string="Course / Class Name", required=True)
    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")

    class_teacher_id = fields.Many2one(
        "school.teacher",
        string="Class Teacher"
    )

    total_seats = fields.Integer(
        string="Total Seats"
    )

    student_ids = fields.Many2many(
        "school.student",
        string="Students"
    )

    total_students = fields.Integer(
        string="Total Students",
        compute="_compute_total_students",
        store=True
    )
    subject_ids = fields.One2many(
        "school.subject",
        "course_id",
        string="Subjects"
    )

    inventory_issue_ids = fields.One2many(
        "school.inventory.issue",
        "course_id",
        string="Inventory Items"
    )

    @api.depends("student_ids")
    def _compute_total_students(self):
        for rec in self:
            rec.total_students = len(rec.student_ids)


class SchoolSubject(models.Model):
    _name = "school.subject"
    _description = "Subject"

    name = fields.Char(string="Subject Name", required=True)
    course_id = fields.Many2one("school.course", string="Course / Class")


class SchoolBatch(models.Model):
    _name = "school.batch"
    _description = "Batch / Division"

    name = fields.Char(string="Batch / Division", required=True)
    course_id = fields.Many2one("school.course", string="Course / Class", required=True)
    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")


class SchoolLessonPlan(models.Model):
    _name = "school.lesson.plan"
    _description = "Lesson Plan"

    name = fields.Char(string="Lesson Title", required=True)
    academic_year_id = fields.Many2one("school.academic.year", string="Academic Year")
    course_id = fields.Many2one("school.course", string="Course / Class")
    batch_id = fields.Many2one("school.batch", string="Batch / Division")
    subject_id = fields.Many2one("school.subject", string="Subject")
    lesson_date = fields.Date(string="Lesson Date")
    topic = fields.Char(string="Topic")
    description = fields.Text(string="Description")