from odoo import models, fields, api
from odoo.exceptions import UserError


class StaffAttendanceReportWizard(models.TransientModel):
    _name = "staff.attendance.report.wizard"
    _description = "Staff Attendance Report Wizard"

    month = fields.Selection([
        ("1", "January"),
        ("2", "February"),
        ("3", "March"),
        ("4", "April"),
        ("5", "May"),
        ("6", "June"),
        ("7", "July"),
        ("8", "August"),
        ("9", "September"),
        ("10", "October"),
        ("11", "November"),
        ("12", "December"),
    ], string="Month", required=True)

    year = fields.Integer(string="Year", required=True, default=lambda self: fields.Date.today().year)

    staff_type = fields.Selection([
        ("teacher", "Teacher"),
        ("driver", "Driver"),
        ("librarian", "Librarian"),
        ("lab_assistant", "Lab Assistant"),
        ("sports_trainer", "Sports Trainer"),
        ("counsellor", "Counsellor"),
        ("accountant", "Accountant"),
        ("receptionist", "Receptionist"),
        ("office_staff", "Office Staff"),
        ("warden", "Hostel Warden"),
        ("security", "Security"),
        ("cleaner", "Cleaner"),
    ], string="Staff Type")

    teacher_id = fields.Many2one("school.teacher", string="Staff")

    def action_print_report(self):
        return self.env.ref(
            "ais_school_management_system.action_report_staff_attendance_monthly"
        ).report_action(self)


class ReportStaffAttendanceMonthly(models.AbstractModel):
    _name = "report.ais_school_management_system.staff_attendance_monthly"
    _description = "Monthly Staff Attendance Report"

    @api.model
    def _get_report_values(self, docids, data=None):
        wizard = self.env["staff.attendance.report.wizard"].browse(docids)

        month = int(wizard.month)
        year = wizard.year

        date_from = fields.Date.to_date(f"{year}-{month:02d}-01")
        date_to = fields.Date.to_date(
            f"{year + 1}-01-01" if month == 12 else f"{year}-{month + 1:02d}-01"
        )

        attendance_domain = [
            ("date", ">=", date_from),
            ("date", "<", date_to),
        ]

        staff_domain = [("active", "=", True)]

        if wizard.staff_type:
            staff_domain.append(("staff_type", "=", wizard.staff_type))
            attendance_domain.append(("staff_type", "=", wizard.staff_type))

        if wizard.teacher_id:
            staff_domain.append(("id", "=", wizard.teacher_id.id))
            attendance_domain.append(("teacher_id", "=", wizard.teacher_id.id))

        staffs = self.env["school.teacher"].search(
            staff_domain,
            order="staff_type, employee_id"
        )

        attendances = self.env["school.teacher.attendance"].search(
            attendance_domain,
            order="teacher_id,date"
        )

        staff_type_groups = {}

        for staff in staffs:
            staff_lines = attendances.filtered(lambda a: a.teacher_id.id == staff.id)

            present_count = len(staff_lines.filtered(lambda l: l.status == "present"))
            absent_count = len(staff_lines.filtered(lambda l: l.status == "absent"))

            staff_type = staff.staff_type or "other"

            if staff_type not in staff_type_groups:
                staff_type_groups[staff_type] = []

            staff_type_groups[staff_type].append({
                "staff": staff,
                "staff_type": staff_type,
                "present": present_count,
                "absent": absent_count,
                "total_marked": present_count + absent_count,
            })

        return {
            "doc_ids": docids,
            "doc_model": "staff.attendance.report.wizard",
            "docs": wizard,
            "attendances": attendances,
            "staff_type_groups": staff_type_groups,
            "month": dict(wizard._fields["month"].selection).get(wizard.month),
            "year": year,
        }