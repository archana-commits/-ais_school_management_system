from odoo import models, fields


class SchoolGradeSystem(models.Model):
    _name = "school.grade.system"
    _description = "Custom Grading System"

    name = fields.Char(required=True)
    line_ids = fields.One2many(
        "school.grade.line",
        "grade_system_id",
        string="Grade Rules"
    )


class SchoolGradeLine(models.Model):
    _name = "school.grade.line"
    _description = "Grade Rule"
    _order = "min_percentage desc"

    grade_system_id = fields.Many2one(
        "school.grade.system",
        required=True,
        ondelete="cascade"
    )

    min_percentage = fields.Float(string="Minimum %", required=True)
    max_percentage = fields.Float(string="Maximum %", required=True)

    grade = fields.Char(required=True)
    grade_point = fields.Float(required=True)

    is_fail = fields.Boolean(string="Fail Grade")