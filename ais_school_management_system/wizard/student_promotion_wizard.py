from odoo import models, fields
from odoo.exceptions import UserError


class SchoolStudentPromotionWizard(models.TransientModel):
    _name = "school.student.promotion.wizard"
    _description = "Student Promotion Wizard"

    student_id = fields.Many2one(
        "school.student",
        string="Student",
        required=True
    )

    current_academic_year_id = fields.Many2one(
        "school.academic.year",
        string="Current Academic Year",
        related="student_id.academic_year_id",
        readonly=True
    )

    current_course_id = fields.Many2one(
        "school.course",
        string="Current Class",
        related="student_id.course_id",
        readonly=True
    )

    current_batch_id = fields.Many2one(
        "school.batch",
        string="Current Batch",
        related="student_id.batch_id",
        readonly=True
    )

    next_academic_year_id = fields.Many2one(
        "school.academic.year",
        string="Next Academic Year",

    )

    next_course_id = fields.Many2one(
        "school.course",
        string="Next Class",

    )

    next_batch_id = fields.Many2one(
        "school.batch",
        string="Next Batch"
    )

    new_roll_no = fields.Char(string="New Roll No")

    result = fields.Selection([
        ("promoted", "Promoted"),
        ("failed", "Failed"),
    ], string="Result", default="promoted", required=True)

    remarks = fields.Text(string="Remarks")

    def action_promote_student(self):
        self.ensure_one()
        student = self.student_id

        if student.state != "active":
            raise UserError("Only active students can be promoted.")

        if not student.academic_year_id or not student.course_id:
            raise UserError("Current academic year and class are required.")

        exam_lines = self.env["school.exam.result.line"].search([
            ("student_id", "=", student.id),
            ("course_id", "=", student.course_id.id),
            ("result_id.state", "=", "published"),
        ])

        if not exam_lines:
            raise UserError("No published exam marks found for this student.")

        failed_lines = exam_lines.filtered(lambda l: l.status == "fail")
        if failed_lines:
            failed_subjects = ", ".join(failed_lines.mapped("subject_id.name"))
            raise UserError(
                "This student failed in: %s. Promotion is not allowed." % failed_subjects
            )

        total_marks = sum(exam_lines.mapped("marks"))
        max_marks = sum(exam_lines.mapped("max_marks"))
        percentage = (total_marks / max_marks * 100) if max_marks else 0.0

        grade_system = self.env["school.grade.system"].search([], limit=1)
        if not grade_system:
            raise UserError("Please configure Grade System first.")

        grade_line = self.env["school.grade.line"].search([
            ("grade_system_id", "=", grade_system.id),
            ("min_percentage", "<=", percentage),
            ("max_percentage", ">=", percentage),
        ], limit=1)

        if not grade_line:
            raise UserError("No grade configured for %.2f percentage." % percentage)

        result_status = self.result
        if grade_line.is_fail:
            result_status = "failed"

        self.env["school.student.academic.history"].create({
            "student_id": student.id,
            "academic_year_id": student.academic_year_id.id,
            "course_id": student.course_id.id,
            "batch_id": student.batch_id.id,
            "roll_no": student.roll_no,
            "result": result_status,
            "total_marks": total_marks,
            "max_marks": max_marks,
            "percentage": percentage,
            "grade": grade_line.grade,
            "grade_point": grade_line.grade_point,
            "remarks": self.remarks or "Student %s" % result_status,
        })

        if result_status == "promoted":
            if not self.next_academic_year_id or not self.next_course_id:
                raise UserError("Next Academic Year and Next Class are required.")

            student.write({
                "academic_year_id": self.next_academic_year_id.id,
                "course_id": self.next_course_id.id,
                "batch_id": self.next_batch_id.id if self.next_batch_id else False,
                "roll_no": self.new_roll_no or student.roll_no,
                "state": "active",

                # old fee lines clear
                "fee_generated": False,
                "fee_structure_id": False,
                "student_fee_line_ids": [(5, 0, 0)],
                "payment_line_ids": [(5, 0, 0)],
            })

            student.action_generate_fee_lines()

        else:
            student.write({
                "state": "active",
            })

        return {"type": "ir.actions.act_window_close"}