from odoo import models, fields


class SchoolTransportDriver(models.Model):
    _name = "school.transport.driver"
    _description = "Driver Details"


    name = fields.Char(string="Driver Name", required=True)
    phone = fields.Char(string="Phone")
    license_no = fields.Char(string="License Number")
    license_expiry = fields.Date(string="License Expiry Date")
