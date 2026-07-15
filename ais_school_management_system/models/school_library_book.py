from odoo import models, fields, api
from odoo.exceptions import ValidationError


class SchoolLibraryBook(models.Model):
    _name = "school.library.book"
    _description = "Library Book"
    _rec_name = "name"

    name = fields.Char(string="Book Title", required=True)

    book_code = fields.Char(
        string="Book Code",
        required=True,
        copy=False,
        readonly=True,
        default="New"
    )

    category_id = fields.Many2one(
        "school.library.category",
        string="Category",
        required=True
    )

    author = fields.Char(string="Author")
    publisher = fields.Char(string="Publisher")
    isbn = fields.Char(string="ISBN")
    edition = fields.Char(string="Edition")
    publication_year = fields.Char(string="Publication Year")

    total_copies = fields.Integer(string="Total Copies", default=1)
    available_copies = fields.Integer(
        string="Available Copies",
        compute="_compute_available_copies",
        store=True
    )

    issued_copies = fields.Integer(string="Issued Copies", default=0)

    shelf_location = fields.Char(string="Shelf Location")
    barcode = fields.Char(string="Barcode / RFID")

    state = fields.Selection([
        ("available", "Available"),
        ("not_available", "Not Available"),
    ], string="Status", compute="_compute_state", store=True)

    active = fields.Boolean(default=True)

    product_id = fields.Many2one(
        "product.product",
        string="Related Product",
        readonly=True,
        copy=False
    )

    @api.depends("total_copies", "issued_copies")
    def _compute_available_copies(self):
        for book in self:
            book.available_copies = book.total_copies - book.issued_copies

    @api.depends("available_copies")
    def _compute_state(self):
        for book in self:
            book.state = "available" if book.available_copies > 0 else "not_available"

    @api.constrains("total_copies", "issued_copies")
    def _check_copies(self):
        for book in self:
            if book.total_copies < 0:
                raise ValidationError("Total copies cannot be negative.")
            if book.issued_copies < 0:
                raise ValidationError("Issued copies cannot be negative.")
            if book.issued_copies > book.total_copies:
                raise ValidationError("Issued copies cannot be greater than total copies.")

    @api.model_create_multi
    def create(self, vals_list):
        books = super().create(vals_list)

        for book in books:
            if book.book_code == "New":
                book.book_code = self.env["ir.sequence"].next_by_code(
                    "school.library.book"
                ) or "New"

            product = self.env["product.product"].create({
                "name": book.name,
                "default_code": book.book_code,
                "type": "consu",
                "barcode": book.barcode,
                "list_price": 0.0,
                "sale_ok": False,
                "purchase_ok": True,
            })

            book.product_id = product.id

        return books