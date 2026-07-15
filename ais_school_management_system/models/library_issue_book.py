from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import timedelta


class SchoolLibraryIssue(models.Model):
    _name = "school.library.issue"
    _description = "Library Book Issue"
    _rec_name = "book_id"

    book_id = fields.Many2one(
        "school.library.book",
        string="Book",
        required=True
    )

    borrower_type = fields.Selection([
        ("student", "Student"),
        ("teacher", "Teacher"),
    ], string="Borrower Type", required=True, default="student")

    student_id = fields.Many2one(
        "school.student",
        string="Student"
    )

    teacher_id = fields.Many2one(
        "school.teacher",
        string="Teacher"
    )

    course_id = fields.Many2one(
        related="student_id.course_id",
        string="Class",
        readonly=True,
        store=True
    )

    batch_id = fields.Many2one(
        related="student_id.batch_id",
        string="Division",
        readonly=True,
        store=True
    )

    issue_date = fields.Date(
        string="Issue Date",
        default=fields.Date.today
    )
    due_date = fields.Date(string="Due Date")

    return_date = fields.Date(
        string="Return Date"
    )

    state = fields.Selection([
        ("draft", "Draft"),
        ("issued", "Issued"),
        ("returned", "Returned"),
        ("late", "Late"),
    ], default="draft")

    fine_amount = fields.Float(string="Fine", default=0.0)
    fine_paid = fields.Boolean(string="Fine Paid", default=False)

    @api.constrains("borrower_type", "student_id", "teacher_id")
    def _check_borrower(self):
        for rec in self:
            if rec.borrower_type == "student":
                if not rec.student_id:
                    raise ValidationError("Please select a student.")
                if rec.teacher_id:
                    raise ValidationError("Teacher should not be selected for student issue.")

            if rec.borrower_type == "teacher":
                if not rec.teacher_id:
                    raise ValidationError("Please select a teacher.")
                if rec.student_id:
                    raise ValidationError("Student should not be selected for teacher issue.")

    @api.onchange("borrower_type")
    def _onchange_borrower_type(self):
        if self.borrower_type == "student":
            self.teacher_id = False
        elif self.borrower_type == "teacher":
            self.student_id = False


    def action_issue_book(self):
        for rec in self:
            if rec.book_id.available_copies <= 0:
                raise ValidationError("No copies available.")

            if not rec.issue_date:
                raise ValidationError("Please enter Issue Date.")

            rec.book_id.issued_copies += 1

            # due date based on entered issue date
            rec.due_date = rec.issue_date + timedelta(days=7)

            rec.return_date = False
            rec.fine_amount = 0
            rec.fine_paid = False
            rec.state = "issued"


    def action_return_book(self):
        for rec in self:
            if not rec.return_date:
                raise ValidationError("Please enter Return Date first.")

            if rec.return_date < rec.issue_date:
                raise ValidationError("Return Date cannot be before Issue Date.")

            if rec.due_date and rec.return_date > rec.due_date:
                late_days = (rec.return_date - rec.due_date).days
                rec.fine_amount = late_days * 10
                rec.state = "late"
            else:
                rec.fine_amount = 0

                if rec.book_id.issued_copies > 0:
                    rec.book_id.issued_copies -= 1

                rec.state = "returned"

    def action_pay_fine_and_return(self):
        for rec in self:
            if rec.state != "late":
                raise ValidationError("This book is not in late state.")

            if not rec.return_date:
                raise ValidationError("Please enter Return Date first.")

            rec.fine_paid = True

            if rec.book_id.issued_copies > 0:
                rec.book_id.issued_copies -= 1

            rec.state = "returned"
