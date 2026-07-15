from odoo import models, fields
from odoo.exceptions import UserError


class AttendanceMonthlyReportWizard(models.TransientModel):
    _name = "attendance.monthly.report.wizard"
    _description = "Monthly Attendance Report Wizard"

    date_from = fields.Date(required=True)
    date_to = fields.Date(required=True)
    course_id = fields.Many2one("school.course", string="Class")
    batch_id = fields.Many2one("school.batch", string="Batch")

    def action_print_monthly_report(self):
        domain = [
            ("date", ">=", self.date_from),
            ("date", "<=", self.date_to),
            ("state", "=", "confirmed"),
        ]

        if self.course_id:
            domain.append(("course_id", "=", self.course_id.id))

        if self.batch_id:
            domain.append(("batch_id", "=", self.batch_id.id))

        records = self.env["school.student.attendance"].search(domain)

        if not records:
            raise UserError("No attendance records found for selected period.")

        return self.env.ref(
            "ais_school_management_system.action_report_student_attendance"
        ).report_action(records)