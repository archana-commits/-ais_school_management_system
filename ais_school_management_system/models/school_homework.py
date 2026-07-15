from odoo import models, fields



class SchoolHomework(models.Model):
    _name = "school.homework"
    _description = "School Homework"

    name = fields.Char("Title", required=True)
    teacher_id = fields.Many2one("school.teacher", required=True)
    course_id = fields.Many2one("school.course", string="Class", required=True)
    subject_id = fields.Many2one("school.subject")
    homework_date = fields.Date(default=fields.Date.today)
    due_date = fields.Date()
    description = fields.Html()
    state = fields.Selection([
        ("draft", "Draft"),
        ("published", "Published"),
    ], default="draft")

    def action_publish(self):
        self.state = "published"




class SchoolAnnouncement(models.Model):
    _name = "school.announcement"
    _description = "School Announcement"

    name = fields.Char("Title", required=True)
    teacher_id = fields.Many2one("school.teacher")
    course_id = fields.Many2one("school.course", string="Class", required=True)
    announcement_date = fields.Date(default=fields.Date.today)
    description = fields.Html(required=True)
    state = fields.Selection([
        ("draft", "Draft"),
        ("published", "Published"),
    ], default="draft")

    def action_publish(self):
        self.state = "published"