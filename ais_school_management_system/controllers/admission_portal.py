from odoo import http
from odoo.http import request
import base64


class SchoolAdmissionWebsite(http.Controller):

    @http.route('/online/admission', type='http', auth='public', website=True)
    def online_admission_form(self, **kw):
        academic_years = request.env['school.academic.year'].sudo().search([])
        courses = request.env['school.course'].sudo().search([])
        batches = request.env['school.batch'].sudo().search([])

        return request.render('ais_school_management_system.online_admission_form', {
            'academic_years': academic_years,
            'courses': courses,
            'batches': batches,
        })

    @http.route('/online/admission/submit', type='http', auth='public', website=True, csrf=True)
    def online_admission_submit(self, **post):
        applicant_name = post.get('name')

        if not applicant_name:
            return request.render('ais_school_management_system.online_admission_form', {
                'academic_years': request.env['school.academic.year'].sudo().search([]),
                'courses': request.env['school.course'].sudo().search([]),
                'batches': request.env['school.batch'].sudo().search([]),
                'error': 'Applicant Name is required.',
            })

        document = post.get('document')
        document_data = False
        document_filename = False

        if document:
            document_data = base64.b64encode(document.read())
            document_filename = document.filename

        request.env['school.admission'].sudo().create({
            'name': applicant_name,
            'date_of_birth': post.get('date_of_birth') or False,
            'gender': post.get('gender'),
            'phone': post.get('phone'),
            'email': post.get('email'),
            'address': post.get('address'),

            'academic_year_id': int(post.get('academic_year_id')) if post.get('academic_year_id') else False,
            'course_id': int(post.get('course_id')) if post.get('course_id') else False,
            'batch_id': int(post.get('batch_id')) if post.get('batch_id') else False,

            'previous_school': post.get('previous_school'),
            'academic_history': post.get('academic_history'),

            'guardian_name': post.get('guardian_name'),
            'guardian_relation': post.get('guardian_relation'),
            'guardian_phone': post.get('guardian_phone'),
            'guardian_email': post.get('guardian_email'),
            'guardian_occupation': post.get('guardian_occupation'),
            'guardian_address': post.get('guardian_address'),

            'document': document_data,
            'document_filename': document_filename,
            'state': 'submitted',
        })

        return request.render('ais_school_management_system.online_admission_thankyou')