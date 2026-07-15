from odoo import models, fields


class StudentReportCardWizard(models.TransientModel):
    _name = "student.report.card.wizard"
    _description = "Student Report Card Wizard"

    exam_type = fields.Selection([
        ("unit_test", "Unit Test"),
        ("mid_term", "Mid Term"),
        ("final", "Final Exam"),
    ], required=True)

    student_id = fields.Many2one("school.student", required=True)
    course_id = fields.Many2one("school.course", string="Class")

    def action_print_report_card(self):
        return self.env.ref(
            "ais_school_management_system.action_report_student_report_card"
        ).report_action(self)