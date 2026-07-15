from odoo import models, fields


class SchoolLibraryCategory(models.Model):
    _name = "school.library.category"
    _description = "Library Book Category"
    _rec_name = "name"

    name = fields.Char(string="Category Name", required=True)
    code = fields.Char(string="Category Code")
    description = fields.Text(string="Description")

    book_ids = fields.One2many(
        "school.library.book",
        "category_id",
        string="Books"
    )

    active = fields.Boolean(default=True)