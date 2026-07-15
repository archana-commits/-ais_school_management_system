# -*- coding: utf-8 -*-
#################################################################################
# Author      : AVERIANS (<https://www.averians.com/>)
# Copyright(c): 2017-Present AVERIANS.
# All Rights Reserved.
#
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# If not, see <https://www.averians.com/>
#################################################################################

{
    "name": " Ais School Management System ",
    "summary": """
        Complete School Management System
    """,
    "version": "19.1",
    "description": """

    """,
    "author": "AVERIANS",
    "maintainer": "AVERIANS",
    "license": "Other proprietary",
    "website": "https://www.averians.com",
    "images": ["images/.png"],
    "category": "Education",
    "depends": [
        "base",
        "mail",
        "contacts",
        "account",
        "hr",
        "product",
        "stock",
        'purchase',
        "website",
        "portal",
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",

        "data/sequence.xml",
        "data/student_absent_mail.xml",
        "data/payment_remainder.xml",
        "data/payment_due_reminder_cron.xml",

        "reports/student_report.xml",
        # "reports/student_report_card.xml",
        "reports/faculty_id_card_report.xml",
        "reports/student_id_card_report.xml",
        "reports/student_attendence_report.xml",
        'reports/staff_attendance_report.xml',

        # master/config views
        "views/school_academic_views.xml",
        "views/teacher_views.xml",

        # main records
        "views/student.xml",
        "views/admission_views.xml",
        "views/student_promotion_wizard_views.xml",

        "views/school_attendance_views.xml",
        "views/school_fees.xml",
        "views/school_time_table.xml",
        "views/exam_schedule_views.xml",
        "views/school_exam_result.xml",
        "views/student_report_card_wizard_views.xml",
        "views/school_grade_system.xml",
        "views/library_category_views.xml",
        "views/school_library_book_views.xml",
        "views/school_assignment_views.xml",
        "views/library_issue_views.xml",
        "views/school_transport_views.xml",
        # "views/school_bus_driver.xml",
        "views/school_hostel_views.xml",
        "views/attendance_monthly_report_wizard.xml",
        "views/school_expense.xml",
        "views/school_salary_payment_views.xml",
        "views/school_assets.xml",
        "views/parent_teacher_communication_views.xml",
        "views/school_homework.xml",
        "views/staff_attendance_report_wizard_views.xml",
        "views/menu.xml",
        "views/dashboard_menu.xml",
        "views/portal_templates.xml",
        "views/online_admission_template.xml",

    ],

    'assets': {
        'web.assets_backend': [
            'ais_school_management_system/static/src/js/school_dashboard.js',
            'ais_school_management_system/static/src/xml/school_dashboard.xml',
            'ais_school_management_system/static/src/scss/school_dashboard.scss',
        ],
        "web.assets_frontend": [

        ],
    },

    "installable": True,
    "application": True,
}
