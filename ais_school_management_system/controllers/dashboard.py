from odoo import http
from odoo.http import request


class SchoolDashboardController(http.Controller):

    @http.route('/school/dashboard/data', type='jsonrpc', auth='user')
    def get_dashboard_data(self):
        return {
            "students": request.env["school.student"].search_count([]),
            "teachers": request.env["school.teacher"].search_count([]),
            "admissions": request.env["school.admission"].search_count([]),

            "fees": sum(request.env["school.fee"].search([
                ("state", "=", "paid")
            ]).mapped("paid_amount")),

            "expenses": sum(request.env["school.expense"].search([
                ("state", "=", "paid")
            ]).mapped("amount")),

            "pending_assignments": request.env["school.assignment.submission"].search_count([
                ("state", "=", "pending")
            ]),
        }