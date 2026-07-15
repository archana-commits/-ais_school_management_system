from odoo import models, fields

class SchoolParentTeacherCommunication(models.Model):
    _name = "school.parent.teacher.communication"
    _description = "Parent Teacher Communication"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    student_id = fields.Many2one("school.student")
    parent_id = fields.Many2one("res.partner", string="Parent", required=True)
    teacher_id = fields.Many2one("school.teacher", required=True)

    subject = fields.Char(required=True)
    message = fields.Text(required=True)

    reply = fields.Text(string="Teacher Reply")

    state = fields.Selection([
        ("sent", "Sent"),
        ("replied", "Replied"),
        ("closed", "Closed"),
    ], default="sent", tracking=True)

    def action_reply(self):
        for rec in self:
            if rec.reply:
                rec.state = "replied"

    def action_close(self):
        for rec in self:
            rec.state = "closed"