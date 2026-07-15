from odoo import http, _
from odoo.http import request
from itertools import groupby
from collections import OrderedDict
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
import logging

_logger = logging.getLogger(__name__)

from datetime import date


class SchoolPortal(CustomerPortal):

    def _get_student(self):
        user = request.env.user

        student = request.env["school.student"].sudo().search([
            "|", "|",
            ("partner_id", "=", user.partner_id.id),
            ("email", "=", user.partner_id.email),
            ("guardian_email", "=", user.partner_id.email),
        ], limit=1)

        return student

    def _is_school_admin(self):
        return request.env.user.has_group(
            "ais_school_management_system.group_school_admin"
        ) or request.env.user.has_group("base.group_system")

    def _get_current_students(self):
        user = request.env.user

        # Student login
        students = request.env["school.student"].sudo().search([
            ("student_user_id", "=", user.id)
        ])

        if students:
            return students

        # Parent login
        students = request.env["school.student"].sudo().search([
            ("parent_user_id", "=", user.id)
        ])

        if students:
            return students

        # School Admin
        if self._is_school_admin():
            return request.env["school.student"].sudo().search([])

        return request.env["school.student"]



    def _get_student_domain(self):
        user = request.env.user

        student = request.env["school.student"].sudo().search([
            ("student_user_id", "=", user.id)
        ])

        if student:
            return [("id", "=", student.id)]

        students = request.env["school.student"].sudo().search([
            ("parent_user_id", "=", user.id)
        ])

        if students:
            return [("id", "in", students.ids)]

        return []

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)

        if "school_count" in counters:
            Student = request.env["school.student"].sudo()

            if self._is_school_admin():
                values["school_count"] = Student.search_count([])
            else:
                values["school_count"] = Student.search_count(self._get_student_domain())

        return values

    @http.route("/my/school", type="http", auth="user", website=True)
    def school_portal_home(self, **kw):
        student = self._get_student()
        return request.render("ais_school_management_system.portal_school_home_page", {
            "student": student,
            "page_name": "school_home",
        })

    @http.route(
        ["/my/school/students", "/my/school/students/page/<int:page>"],
        type="http",
        auth="user",
        website=True
    )
    def portal_school_students(
            self, page=1, sortby=None, filterby=None,
            search=None, search_in="all", **kw
    ):
        values = self._prepare_portal_layout_values()
        student = self._get_student()
        student = self._get_current_students()

        if self._is_school_admin():
            domain = []
        else:
            domain = self._get_student_domain()

        sort_options = {
            "name": {
                "label": _("Name"),
                "order": "name asc",
            },
            "roll": {
                "label": _("Roll Number"),
                "order": "roll_no asc",
            },
            "course": {
                "label": _("Class"),
                "order": "course_id asc",
            },
        }

        sortby = sortby or "name"
        order = sort_options[sortby]["order"]

        filter_options = {
            "all": {
                "label": _("All"),
                "domain": [],
            },
            "active": {
                "label": _("Active"),
                "domain": [("state", "=", "active")],
            },
            "admitted": {
                "label": _("Admitted"),
                "domain": [("state", "=", "admitted")],
            },
        }

        filterby = filterby or "all"
        domain += filter_options[filterby]["domain"]

        if search:
            if search_in == "name":
                domain += [("name", "ilike", search)]

            elif search_in == "roll":
                domain += [("roll_no", "ilike", search)]

            elif search_in == "course":
                domain += [("course_id.name", "ilike", search)]

            else:
                domain += [
                    "|", "|",
                    ("name", "ilike", search),
                    ("roll_no", "ilike", search),
                    ("course_id.name", "ilike", search),
                ]

        Student = request.env["school.student"].sudo()

        total = Student.search_count(domain)

        pager = portal_pager(
            url="/my/school/students",
            url_args={
                "sortby": sortby,
                "filterby": filterby,
                "search": search,
                "search_in": search_in,
            },
            total=total,
            page=page,
            step=self._items_per_page,
        )

        students = Student.search(
            domain,
            order=order,
            limit=self._items_per_page,
            offset=pager["offset"],
        )

        student_groups = []
        for course, lines in groupby(students, key=lambda s: s.course_id):
            student_groups.append({
                "course": course,
                "students": Student.browse([s.id for s in lines]),
            })

        values.update({
            "student": student,
            "student_groups": student_groups,
            "page_name": "school_students",
            "pager": pager,

            "searchbar_sortings": sort_options,
            "searchbar_filters": OrderedDict(sorted(filter_options.items())),

            "searchbar_inputs": {
                "all": {"input": "all", "label": _("Search in All")},
                "name": {"input": "name", "label": _("Search in Name")},
                "roll": {"input": "roll", "label": _("Search in Roll No")},
                "course": {"input": "course", "label": _("Search in Class")},
            },

            "sortby": sortby,
            "filterby": filterby,
            "search": search,
            "search_in": search_in,
            "default_url": "/my/school/students",
        })

        return request.render(
            "ais_school_management_system.portal_school_students",
            values
        )

    @http.route("/my/school/student/<int:student_id>", type="http", auth="user", website=True)
    def portal_school_student_detail(self, student_id, **kw):
        values = self._prepare_portal_layout_values()

        Student = request.env["school.student"].sudo()

        if self._is_school_admin():
            student = Student.browse(student_id)
        else:
            allowed_students = Student.search(self._get_student_domain())
            student = allowed_students.filtered(lambda s: s.id == student_id)

        if not student or not student.exists():
            return request.redirect("/my/school/students")
        values.update({
            "student": student,
            "page_name": "school_student_detail",
        })

        return request.render(
            "ais_school_management_system.portal_school_student_detail",
            values
        )

    @http.route(
        "/my/school/student/<int:student_id>/report-card",
        type="http",
        auth="user",
        website=True
    )
    def portal_student_report_card_print(self, student_id, **kw):
        Student = request.env["school.student"].sudo()

        if self._is_school_admin():
            student = Student.browse(student_id)
        else:
            allowed_students = Student.search(self._get_student_domain())
            student = allowed_students.filtered(lambda s: s.id == student_id)

        if not student or not student.exists():
            return request.redirect("/my/school/students")

        pdf, _ = request.env["ir.actions.report"].sudo()._render_qweb_pdf(
            "ais_school_management_system.action_report_student_report_card",
            [student.id]
        )

        pdf_headers = [
            ("Content-Type", "application/pdf"),
            ("Content-Length", len(pdf)),
            (
                "Content-Disposition",
                "inline; filename=Report Card - %s.pdf" % student.name
            ),
        ]

        return request.make_response(pdf, headers=pdf_headers)

    @http.route(
        ["/my/school/attendance", "/my/school/attendance/page/<int:page>"],
        type="http",
        auth="user",
        website=True
    )
    def portal_school_attendance(
            self, page=1, sortby=None, filterby=None,
            search=None, search_in="all", **kw
    ):
        values = self._prepare_portal_layout_values()

        AttendanceLine = request.env["school.student.attendance.line"].sudo()

        if self._is_school_admin():
            students = request.env["school.student"].sudo().search([])
            domain = [
                ("attendance_id.state", "=", "confirmed"),
            ]
        else:
            students = request.env["school.student"].sudo().search(
                self._get_student_domain()
            )
            domain = [
                ("attendance_id.state", "=", "confirmed"),
                ("student_id", "in", students.ids),
            ]

        sort_options = {
            "date_desc": {
                "label": _("Newest"),
                "order": "attendance_date desc, id desc",
            },
            "date_asc": {
                "label": _("Oldest"),
                "order": "attendance_date asc, id asc",
            },
            "status": {
                "label": _("Status"),
                "order": "absent asc, id desc",
            },
        }

        sortby = sortby or "date_desc"
        order = sort_options[sortby]["order"]

        filter_options = {
            "all": {
                "label": _("All"),
                "domain": [],
            },
            "present": {
                "label": _("Present"),
                "domain": [("status", "=", "present")],
            },
            "absent": {
                "label": _("Absent"),
                "domain": [("status", "=", "absent")],
            },
            "late": {
                "label": _("Late"),
                "domain": [("status", "=", "late")],
            },
        }

        filterby = filterby or "all"
        domain += filter_options[filterby]["domain"]

        total = AttendanceLine.search_count(domain)

        pager = portal_pager(
            url="/my/school/attendance",
            url_args={
                "sortby": sortby,
                "filterby": filterby,
                "search": search,
                "search_in": search_in,
            },
            total=total,
            page=page,
            step=self._items_per_page,
        )

        attendance_lines = AttendanceLine.search(
            domain,
            order=order,
            limit=self._items_per_page,
            offset=pager["offset"],
        )

        attendance_groups = []
        for att_date, lines in groupby(attendance_lines, key=lambda l: l.attendance_id.date):
            attendance_groups.append({
                "date": att_date,
                "lines": AttendanceLine.browse([l.id for l in lines]),
            })

        values.update({
            "student": students[:1],
            "attendance_groups": attendance_groups,
            "page_name": "school_attendance",
            "pager": pager,
            "searchbar_sortings": sort_options,
            "searchbar_filters": OrderedDict(sorted(filter_options.items())),
            "sortby": sortby,
            "filterby": filterby,
            "default_url": "/my/school/attendance",
        })

        return request.render(
            "ais_school_management_system.portal_school_attendance",
            values
        )

    @http.route(
        ["/my/school/exam-results", "/my/school/exam-results/page/<int:page>"],
        type="http",
        auth="user",
        website=True
    )
    def school_exam_results(
            self, page=1, sortby=None, filterby=None,
            search=None, search_in="all", **kw
    ):
        values = self._prepare_portal_layout_values()
        student = self._get_student()

        domain = [("result_id.state", "=", "published")]

        if student:
            domain += [("student_id", "=", student.id)]

        sort_options = {
            "date_desc": {"label": _("Newest"), "order": "exam_date desc, id desc"},
            "date_asc": {"label": _("Oldest"), "order": "exam_date asc, id asc"},
            "subject": {"label": _("Subject"), "order": "subject_id asc"},
            "marks": {"label": _("Marks"), "order": "marks_obtained desc"},
        }

        sortby = sortby or "date_desc"
        order = sort_options[sortby]["order"]

        filter_options = {
            "all": {"label": _("All"), "domain": []},
            "pass": {"label": _("Pass"), "domain": [("status", "=", "pass")]},
            "fail": {"label": _("Fail"), "domain": [("status", "=", "fail")]},
        }

        filterby = filterby or "all"
        domain += filter_options[filterby]["domain"]

        if search:
            if search_in == "subject":
                domain += [("subject_id.name", "ilike", search)]
            elif search_in == "student":
                domain += [("student_id.name", "ilike", search)]
            else:
                domain += [
                    "|",
                    ("subject_id.name", "ilike", search),
                    ("student_id.name", "ilike", search),
                ]

        ResultLine = request.env["school.exam.result.line"].sudo()
        total = ResultLine.search_count(domain)

        pager = portal_pager(
            url="/my/school/exam-results",
            url_args={
                "sortby": sortby,
                "filterby": filterby,
                "search": search,
                "search_in": search_in,
            },
            total=total,
            page=page,
            step=self._items_per_page,
        )

        result_lines = ResultLine.search(
            domain,
            order=order,
            limit=self._items_per_page,
            offset=pager["offset"],
        )

        exam_groups = []
        for exam_date, lines in groupby(result_lines, key=lambda l: l.exam_date):
            exam_groups.append({
                "date": exam_date,
                "lines": ResultLine.browse([l.id for l in lines]),
            })

        values.update({
            "student": student,
            "exam_groups": exam_groups,
            "page_name": "school_exam_results",
            "pager": pager,

            "searchbar_sortings": sort_options,
            "searchbar_filters": OrderedDict(sorted(filter_options.items())),
            "searchbar_inputs": {
                "all": {"input": "all", "label": _("Search in All")},
                "subject": {"input": "subject", "label": _("Search in Subject")},
                "student": {"input": "student", "label": _("Search in Student")},
            },

            "sortby": sortby,
            "filterby": filterby,
            "search": search,
            "search_in": search_in,
            "default_url": "/my/school/exam-results",
        })

        return request.render(
            "ais_school_management_system.portal_school_exam_results",
            values
        )

    @http.route("/my/school/communication", type="http", auth="user", website=True)
    def portal_parent_teacher_communication(self, **kw):
        values = self._prepare_portal_layout_values()

        Student = request.env["school.student"].sudo()

        if self._is_school_admin():
            students = Student.search([])
        else:
            students = Student.search(self._get_student_domain())

        teachers = request.env["school.teacher"].sudo().search([])
        courses = request.env["school.course"].sudo().search([])

        communications = request.env["school.parent.teacher.communication"].sudo().search([
            ("student_id", "in", students.ids),
            ("parent_id", "=", request.env.user.partner_id.id),
        ], order="id desc")

        values.update({
            "students": students,
            "courses": courses,
            "teachers": teachers,
            "communications": communications,
            "page_name": "school_communication",
        })

        return request.render(
            "ais_school_management_system.portal_parent_teacher_communication",
            values
        )

    @http.route(
        "/my/school/communication/send",
        type="http",
        auth="user",
        website=True,
        methods=["POST"],
        csrf=True
    )
    def portal_send_parent_message(self, **post):
        partner = request.env.user.partner_id

        student_id = post.get("student_id")
        teacher_id = post.get("teacher_id")
        subject = post.get("subject")
        message = post.get("message")

        if not student_id or not teacher_id or not subject or not message:
            return request.redirect("/my/school/communication")

        Student = request.env["school.student"].sudo()

        if self._is_school_admin():
            student = Student.browse(int(student_id))
        else:
            allowed_students = Student.search(self._get_student_domain())
            student = allowed_students.filtered(lambda s: s.id == int(student_id))

        teacher = request.env["school.teacher"].sudo().browse(int(teacher_id))

        if not student or not student.exists() or not teacher.exists():
            return request.redirect("/my/school/communication")

        request.env["school.parent.teacher.communication"].sudo().create({
            "student_id": student.id,
            "parent_id": partner.id,
            "teacher_id": teacher.id,
            "subject": subject,
            "message": message,
            "state": "sent",
        })

        return request.redirect("/my/school/communication")


    @http.route("/my/school/homework", type="http", auth="user", website=True)
    def portal_school_homework(self, **kw):
        values = self._prepare_portal_layout_values()

        Student = request.env["school.student"].sudo()

        if self._is_school_admin():
            students = Student.search([])
        else:
            students = Student.search(self._get_student_domain())

        course_ids = students.mapped("course_id").ids
        # batch_ids = students.mapped("batch_id").ids

        homework_domain = [
            ("state", "=", "published"),
            ("course_id", "in", course_ids),

        ]

        assignment_domain = [
            ("state", "=", "assigned"),
            ("course_id", "in", course_ids),

        ]

        homeworks = request.env["school.homework"].sudo().search(
            homework_domain,
            order="homework_date desc"
        )

        assignments = request.env["school.assignment"].sudo().search(
            assignment_domain,
            order="assign_date desc"
        )

        values.update({
            "students": students,
            "homeworks": homeworks,
            "assignments": assignments,
            "page_name": "school_homework",
        })

        return request.render(
            "ais_school_management_system.portal_school_homework",
            values
        )

    @http.route("/my/school/announcements", type="http", auth="user", website=True)
    def portal_school_announcements(self, **kw):
        values = self._prepare_portal_layout_values()

        Student = request.env["school.student"].sudo()

        if self._is_school_admin():
            students = Student.search([])
            announcement_domain = [("state", "=", "published")]
        else:
            students = Student.search(self._get_student_domain())
            course_ids = students.mapped("course_id").ids

            announcement_domain = [
                ("state", "=", "published"),
                ("course_id", "in", course_ids),
            ]

        announcements = request.env["school.announcement"].sudo().search(
            announcement_domain,
            order="announcement_date desc"
        )

        values.update({
            "students": students,
            "announcements": announcements,
            "page_name": "school_announcements",
        })

        return request.render(
            "ais_school_management_system.portal_school_announcements",
            values
        )

    @http.route("/my/school/fees", type="http", auth="user", website=True)
    def portal_school_fees(self, **kw):
        Student = request.env["school.student"].sudo()

        if self._is_school_admin():
            students = Student.search([])
        else:
            students = Student.search(self._get_student_domain())

        payment_lines = request.env["school.student.payment.line"].sudo().search([
            ("student_id", "in", students.ids)
        ])

        return request.render("ais_school_management_system.portal_school_fees", {
            "payment_lines": payment_lines,
            "page_name": "school_fees",
            "payment_success": kw.get("payment_success"),
        })

    @http.route("/my/school/payment-line/<int:line_id>/pay",
                type="http", auth="user", website=True)
    def portal_school_pay_payment_line(self, line_id, **kw):

        line = request.env["school.student.payment.line"].sudo().browse(line_id)

        if not line.exists():
            return request.redirect("/my/school/fees")

        Student = request.env["school.student"].sudo()

        if not self._is_school_admin():
            allowed_students = Student.search(self._get_student_domain())
            if line.student_id.id not in allowed_students.ids:
                return request.redirect("/my/school/fees")

        if not line.invoice_id:
            line.action_create_invoice()

        invoice = line.invoice_id

        if invoice.state == "draft":
            invoice.action_post()

        return request.render(
            "ais_school_management_system.portal_school_payment_template",
            {
                "line": line,
                "invoice": invoice,
                "page_name": "school_fees",
            }
        )

    @http.route("/my/school/payment-line/<int:line_id>/success",
                type="http", auth="user", website=True,
                methods=["POST"], csrf=False)
    def portal_school_payment_success(self, line_id, **kw):

        line = request.env["school.student.payment.line"].sudo().browse(line_id)

        if not line.exists() or not line.invoice_id:
            return request.redirect("/my/school/fees")

        invoice = line.invoice_id

        try:
            if invoice.state == "draft":
                invoice.action_post()

            # only this corresponding invoice
            if invoice.payment_state != "paid":

                journal = request.env["account.journal"].sudo().search([
                    ("type", "in", ["bank", "cash"]),
                    ("company_id", "=", invoice.company_id.id),
                ], limit=1)

                if not journal:
                    return request.make_response("<h1>No Bank/Cash Journal Found</h1>")

                payment_method = journal.inbound_payment_method_line_ids[:1]

                if not payment_method:
                    return request.make_response("<h1>No Payment Method Found</h1>")

                payment_vals = {
                    "payment_type": "inbound",
                    "partner_type": "customer",
                    "partner_id": invoice.partner_id.id,
                    "amount": invoice.amount_residual,
                    "journal_id": journal.id,
                    "payment_method_line_id": payment_method.id,
                    "company_id": invoice.company_id.id,
                    "currency_id": invoice.currency_id.id,
                    "date": date.today(),
                }

                if "memo" in request.env["account.payment"]._fields:
                    payment_vals["memo"] = "School Fee Payment - %s" % line.student_id.name
                elif "communication" in request.env["account.payment"]._fields:
                    payment_vals["communication"] = "School Fee Payment - %s" % line.student_id.name

                payment = request.env["account.payment"].sudo().create(payment_vals)
                payment.action_post()

                receivable_line = payment.move_id.line_ids.filtered(
                    lambda l: l.account_id.account_type == "asset_receivable"
                )[:1]

                if receivable_line:
                    invoice.js_assign_outstanding_line(receivable_line.id)

                invoice.message_post(
                    body="School fee payment completed from portal."
                )

            if invoice.payment_state == "paid":
                line.state = "paid"

            return request.redirect(
                "/my/school/fees?payment_success=1"
            )

        except Exception as e:
            invoice.message_post(
                body="School portal payment error: %s" % str(e)
            )
            return request.make_response(
                "<h1>Payment Error</h1><pre>%s</pre>" % str(e)
            )
