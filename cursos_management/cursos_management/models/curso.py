# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class Curso(models.Model):
    _name = 'curso.management.course'
    # Añadimos website.published.mixin para tener el campo website_published
    _inherit = ['mail.thread', 'mail.activity.mixin', 'website.published.mixin']
    _description = 'Curso de Formación'

    # También necesitas este campo si vas a filtrar por 'formacion' o 'emprendimiento'
    website_page = fields.Selection([
        ('formacion', 'Formación'),
        ('emprendimiento', 'Emprendimiento')
    ], string="Página Web", help="Define en qué sección de la web aparecerá")

    name = fields.Char(string='Nombre del curso', required=True, tracking=True)
    subtitle = fields.Char(string='Subtítulo / Lema', help="Ej: Enfoque práctico por áreas de negocio...")
    active = fields.Boolean(default=True)
    
    # --- Imágenes y Relaciones ---
    image = fields.Binary(string="Portada del Curso")
    docente_id = fields.Many2one('res.partner', string='Docente', tracking=True)
    boss_email = fields.Char(string='Email del responsable')
    responsable_email = fields.Char(string='Email del responsable del curso')
    crm_team_id = fields.Many2one('crm.team', string='Equipo de Ventas (CRM)')
    
    tag_ids = fields.Many2many(
        'curso.management.tag', 
        'curso_tag_final_rel',
        'course_id', 
        'tag_id', 
        string='Etiquetas'
    )

    # --- Ficha Técnica (Barra Lateral Web) ---
    modality = fields.Selection([
        ('presencial', 'Presencial'),
        ('online', 'Online'),
        ('mixta', 'Mixta')
    ], string='Modalidad', default='presencial')
    location = fields.Char(string='Dirección completa')
    city = fields.Char(string='Ciudad', default='Mahón')
    price_info = fields.Char(string='Info de Precio', default='Gratuita')
    schedule = fields.Char(string='Horario', default='9:00h a 13:00h')
    seats_limit_info = fields.Char(string='Info de Plazas', default='Limitadas')

    date_start = fields.Date(string='Fecha de inicio', tracking=True)
    date_end = fields.Date(string='Fecha de fin', tracking=True)
    seats_limit = fields.Integer(string='Capacidad Numérica Total', default=20, tracking=True)
    seats_available = fields.Integer(string='Plazas Disponibles', compute='_compute_seats_available', store=True)

    # --- Contenidos Web Editables ---
    description = fields.Html(string='Descripción principal (Presentación)')
    target_audience = fields.Html(string='A quién va dirigido')
    how_it_works = fields.Html(string='Cómo funciona')

    # --- Relaciones One2many ---
    registration_ids = fields.One2many('curso.management.registration', 'course_id', string='Inscripciones')
    session_ids = fields.One2many('curso.management.session', 'course_id', string='Calendario de Sesiones')
    extra_field_ids = fields.One2many('curso.management.extra_field', 'course_id', string='Preguntas Personalizadas')
    
    # --- Configuraciones extra ---
    signature_required = fields.Boolean(
        string='Requerir firma en inscripción',
        default=False,
        help='Si está marcado, el formulario web no se podrá enviar sin firma.',
    )
    
    partner_dynamic_field_ids = fields.Many2many(
        'curso.partner.dynamic.field',
        'curso_course_partner_dyn_field_rel',
        'course_id',
        'field_id',
        string='Campos de contacto (inscripción)',
    )

    @api.depends('seats_limit', 'registration_ids.state')
    def _compute_seats_available(self):
        for record in self:
            confirmed = len(record.registration_ids.filtered(lambda r: r.state == 'confirmed'))
            record.seats_available = record.seats_limit - confirmed

# (Las clases CursoSession, CursoExtraField y CursoExtraFieldOption se mantienen exactamente igual que en tu código original)
class CursoSession(models.Model):
    _name = 'curso.management.session'
    _description = 'Sesión específica de curso'
    _order = 'start asc'
    
    name = fields.Char(string='Nombre de la sesión', required=True)
    course_id = fields.Many2one('curso.management.course', string='Curso', ondelete='cascade', required=True)
    start = fields.Datetime(string='Fecha Inicio', required=True)
    stop = fields.Datetime(string='Fecha Fin', required=True)

class CursoExtraField(models.Model):
    _name = 'curso.management.extra_field'
    _description = 'Campos adicionales por curso'
    course_id = fields.Many2one('curso.management.course', ondelete='cascade', required=True)
    linked_partner_field_id = fields.Many2one(
        'curso.partner.dynamic.field',
        string='Reutilizar campo global',
        ondelete='set null',
    )
    name = fields.Char(string='Pregunta', required=True)
    field_type = fields.Selection([
        ('char', 'Texto corto'),
        ('text', 'Texto largo'),
        ('boolean', 'Casilla (Sí/No)'),
        ('date', 'Fecha'),
        ('selection', 'Varias Opciones'),
    ], string='Tipo de respuesta', default='char', required=True)
    is_required = fields.Boolean(string='¿Obligatorio?', default=False)
    option_ids = fields.One2many('curso.management.extra_field.option', 'field_id', string='Opciones de Respuesta')

    @api.onchange('linked_partner_field_id')
    def _onchange_linked_partner_field(self):
        lf = self.linked_partner_field_id
        if not lf: return
        self.name = lf.label
        mapping = {'char': 'char', 'text': 'text', 'boolean': 'boolean', 'date': 'date', 'selection': 'selection'}
        self.field_type = mapping.get(lf.field_type, 'char')

    @api.constrains('field_type', 'option_ids', 'linked_partner_field_id')
    def _check_selection_options_extra(self):
        for rec in self:
            if rec.field_type == 'selection' and not rec.linked_partner_field_id and not rec.option_ids:
                raise ValidationError('Las preguntas de tipo «Lista» deben tener opciones.')

    def action_configure_options(self):
        self.ensure_one()
        view_id = self.env.ref('cursos_management.view_curso_extra_field_options_only_form').id
        return {
            'name': 'Configurar Opciones',
            'type': 'ir.actions.act_window',
            'res_model': 'curso.management.extra_field',
            'view_mode': 'form',
            'res_id': self.id,
            'view_id': view_id,
            'target': 'new',
            'context': {'dialog_size': 'medium'},
        }

class CursoExtraFieldOption(models.Model):
    _name = 'curso.management.extra_field.option'
    _description = 'Opciones de selección'
    field_id = fields.Many2one('curso.management.extra_field', ondelete='cascade', string="Pregunta")
    name = fields.Char(string='Nombre de la opción', required=True)