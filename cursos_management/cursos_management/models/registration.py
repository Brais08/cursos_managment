# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class Registration(models.Model):
    _name = 'curso.management.registration'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Inscripción al curso'

    course_id = fields.Many2one('curso.management.course', string='Curso', required=True, tracking=True)
    
    # store=True es obligatorio para que el GroupBy funcione en gráficas
    tag_ids = fields.Many2many(
        'curso.management.tag',
        string="Etiquetas de Curso",
        compute='_compute_tag_ids',
        store=True
    )
    
    registration_count = fields.Integer(string="Cantidad", default=1, readonly=True)
    
    partner_id = fields.Many2one('res.partner', string='Contacto', tracking=True)
    name = fields.Char(string='Nombre')
    surname = fields.Char(string='Apellido')
    email = fields.Char(string='Email', required=True)
    phone = fields.Char(string='Teléfono')

    @api.constrains('email')
    def _check_email_format(self):
        for record in self:
            if record.email and not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', record.email):
                raise ValidationError("El formato del correo electrónico no es válido.")
    answer_ids = fields.One2many('curso.management.answer', 'registration_id', string='Respuestas')
    signature_image = fields.Binary(string='Firma', attachment=True)
    signature_signed_on = fields.Datetime(string='Fecha firma', readonly=True)
    # Valores dinámicos del contacto (lectura) — para mostrarlos en el form de inscripción
    partner_dynamic_value_ids = fields.One2many(
        related='partner_id.curso_dynamic_value_ids',
        string='Datos del contacto',
        readonly=True,
    )

    state = fields.Selection([
        ('pending', 'Pendiente'),
        ('confirmed', 'Confirmado'),
        ('rejected', 'Rechazado'),
    ], default='pending', tracking=True)

    @api.depends('course_id.tag_ids')
    def _compute_tag_ids(self):
        for reg in self:
            reg.tag_ids = reg.course_id.tag_ids

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') and vals.get('email'):
                vals['name'] = vals.get('email')
            # Estampamos la fecha de firma si se crea ya con firma
            if vals.get('signature_image') and not vals.get('signature_signed_on'):
                vals['signature_signed_on'] = fields.Datetime.now()
            email = vals.get('email')
            name_full = f"{vals.get('name', '')} {vals.get('surname', '')}".strip()
            
            partner = False
            if email:
                partner = self.env['res.partner'].sudo().search([('email', '=', email)], limit=1)
            elif name_full:
                partner = self.env['res.partner'].sudo().search([('name', '=', name_full)], limit=1)
                
            if not partner:
                partner = self.env['res.partner'].sudo().create({
                    'name': name_full or email,
                    'email': email or '',
                    'phone': vals.get('phone', ''),
                })
            vals['partner_id'] = partner.id
        
        records = super(Registration, self).create(vals_list)
        
        template = self.env.ref('cursos_management.email_template_registration_received', raise_if_not_found=False)
        
        for reg in records:
            if template:
                template.sudo().send_mail(reg.id, force_send=True)
                
            if reg.partner_id:
                if reg.course_id.tag_ids:
                    reg.partner_id.sudo().write({
                        'curso_tag_ids': [(4, tag.id) for tag in reg.course_id.tag_ids]
                    })
                if reg.course_id.crm_team_id:
                    self.env['crm.lead'].sudo().create({
                        'name': f"Inscripción: {reg.course_id.name}",
                        'partner_id': reg.partner_id.id,
                        'team_id': reg.course_id.crm_team_id.id,
                        'type': 'opportunity',
                    })
        return records

    def write(self, vals):
        # Actualizamos la fecha de firma automáticamente cuando se guarda la imagen
        if 'signature_image' in vals and vals['signature_image']:
            vals['signature_signed_on'] = fields.Datetime.now()
        return super(Registration, self).write(vals)

    def action_confirm(self):
        template = self.env.ref(
            'cursos_management.email_template_registration_confirmation_v2',
            raise_if_not_found=False,
        )
        for reg in self:
            reg.state = 'confirmed'
            if template:
                template.send_mail(reg.id, force_send=True)

    def action_reject(self):
        template = self.env.ref(
            'cursos_management.email_template_registration_rejection_v2',
            raise_if_not_found=False,
        )
        for reg in self:
            reg.state = 'rejected'
            if template:
                template.send_mail(reg.id, force_send=True)

    def action_hold(self):
        # Requisito: "Dejar en espera" no hace nada.
        return True

class RegistrationAnswer(models.Model):
    _name = 'curso.management.answer'
    _description = 'Respuesta'
    registration_id = fields.Many2one('curso.management.registration', ondelete='cascade')
    question_name = fields.Char(string='Pregunta')
    value = fields.Char(string='Respuesta')