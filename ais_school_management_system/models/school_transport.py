from odoo import models, fields

class SchoolTransportRoute(models.Model):
    _name = "school.transport.route"
    _description = "Bus Route"

    name = fields.Char(string="Route Name", required=True)
    start_point = fields.Char(string="Start Point")
    end_point = fields.Char(string="End Point")
    stop_ids = fields.One2many(
        "school.transport.stop",
        "route_id",
        string="Stops"
    )



class SchoolTransportStop(models.Model):
    _name = "school.transport.stop"
    _description = "Bus Stop"

    name = fields.Char(string="Stop Name", required=True)
    route_id = fields.Many2one("school.transport.route", string="Route")
    pickup_time = fields.Float(string="Pickup Time")
    stop_order = fields.Integer(string="Stop Order")
    fee_amount = fields.Float(string="Transport Fee")


class SchoolTransportBus(models.Model):
    _name = "school.transport.bus"
    _description = "School Bus"

    name = fields.Char(string="Bus Name / Number", required=True)
    vehicle_no = fields.Char(string="Vehicle Number", required=True)
    capacity = fields.Integer(string="Capacity")
    route_id = fields.Many2one("school.transport.route", string="Route")

    driver_id = fields.Many2one(
        "school.teacher",
        string="Driver",
        domain="[('staff_type','=','driver')]"
    )
