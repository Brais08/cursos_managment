# -*- coding: utf-8 -*-
from odoo import fields, http
from odoo.addons.http_routing.models.ir_http import slug
from odoo.http import request

class CursoController(http.Controller):

    def _get_public_courses_domain(self, page=None, section=None):
        course_model = request.env['curso.management.course'].sudo()
        visibility_field = 'website_visible' if 'website_visible' in course_model._fields else 'website_published'
        domain = [(visibility_field, '=', True)]
        
        if page and 'website_page' in course_model._fields:
            domain.append(('website_page', '=', page))
        return domain

    @http.route('/formacion', type='http', auth="public", website=True)
    def formacion_page(self, **kw):
        domain = self._get_public_courses_domain(page='formacion')
        cursos = request.env['curso.management.course'].sudo().search(domain, order='date_start asc, id desc')
        return request.render('cursos_management.formacion-1', {'cursos': cursos})

    @http.route('/emprendimiento', type='http', auth="public", website=True)
    def emprendimiento_page(self, **kw):
        domain = self._get_public_courses_domain(page='emprendimiento')
        cursos = request.env['curso.management.course'].sudo().search(domain, order='date_start asc, id desc')
        return request.render('website.emprendimiento', {'cursos': cursos})

    @http.route('/cursos', type='http', auth="public", website=True)
    def list_cursos(self, **kw):
        domain = self._get_public_courses_domain()
        courses = request.env['curso.management.course'].sudo().search(domain)
        return request.render('cursos_management.lista_cursos_page', {'cursos': courses})

    # Detalle del curso
    @http.route(['/curso/<string:curso_slug>', 
                 '/cursos/<string:curso_slug>'], 
                type='http', auth="public", website=True)
    def detalle_curso(self, curso_slug, **kw):
        curso = request.env['curso.management.course'].sudo().search([('name', '=ilike', curso_slug.replace('-', ' '))], limit=1)
        if not curso:
            curso = request.env['curso.management.course'].sudo().search([('name', '=', curso_slug)], limit=1)
        if not curso:
            return request.not_found()
            
        return request.render('cursos_management.detalle_curso_page', {
            'curso': curso,
            'slug': lambda c: c.name.replace(' ', '-').lower()
        })

    # Formulario de inscripción
    @http.route([
        '/curso/<string:curso_slug>/inscripcion',
        '/cursos/<string:curso_slug>/inscripcion',
    ], type='http', auth="public", website=True)
    def formulario_inscripcion(self, curso_slug, **kw):
        curso = request.env['curso.management.course'].sudo().search([('name', '=ilike', curso_slug.replace('-', ' '))], limit=1)
        if not curso:
            curso = request.env['curso.management.course'].sudo().search([('name', '=', curso_slug)], limit=1)
        if not curso:
            return request.not_found()
            
        return request.render('cursos_management.formulario_inscripcion_page', {
            'curso': curso,
            'slug': lambda c: c.name.replace(' ', '-').lower()
        })

    @http.route('/curso/save_inscripcion', type='http', auth="public", methods=['POST'], website=True, csrf=True)
    def save_inscripcion(self, **post):
        course_id = int(post.get('course_id'))
        email = post.get('email')
        course = request.env['curso.management.course'].sudo().browse(course_id)
        
        # Comprobar duplicados solo si hay email
        if email:
            existing_reg = request.env['curso.management.registration'].sudo().search([
                ('course_id', '=', course_id),
                ('email', '=', email)
            ], limit=1)

            if existing_reg:
                return request.render('cursos_management.inscripcion_duplicada_page', {
                    'curso': course, 
                    'slug': lambda c: c.name.replace(' ', '-').lower()
                })

        # Crear inscripción
        registration = request.env['curso.management.registration'].sudo().create({
            'course_id': course_id,
            'name': post.get('name'),
            'surname': post.get('surname'),
            'email': email,
            'phone': post.get('phone'),
            'state': 'pending',
        })

        # Firma
        signature_b64 = post.get('signature_b64')
        if course.signature_required and signature_b64:
            registration.sudo().write({
                'signature_image': signature_b64,
                'signature_signed_on': fields.Datetime.now(),
            })

        return request.render('cursos_management.inscripcion_ok_page', {
            'curso': course,
            'slug': lambda c: c.name.replace(' ', '-').lower()
        })

    @http.route('/course/get_courses', type='json', auth='public', website=True)
    def get_courses_for_snippet(self):
        courses = request.env['curso.management.course'].sudo().search([
            ('website_published', '=', True)
        ], order='name asc')
        return [{
            'id': course.id,
            'name': course.name,
            'info_url': '/cursos/%s' % course.name.replace(' ', '-').lower(),
            'form_url': '/cursos/%s/inscripcion' % course.name.replace(' ', '-').lower(),
        } for course in courses]