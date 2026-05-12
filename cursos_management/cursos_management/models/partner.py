# -*- coding: utf-8 -*-
from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Relacionamos al contacto con todas sus respuestas históricas
    curso_answer_ids = fields.One2many('curso.management.partner.answer', 'partner_id', string='Datos de Formularios')
    curso_dynamic_value_ids = fields.One2many(
        'curso.partner.dynamic.value',
        'partner_id',
        string='Campos personalizados',
    )
    curso_tag_ids = fields.Many2many(
        'curso.management.tag',
        'curso_tag_partner_rel',
        'partner_id',
        'tag_id',
        string='Etiquetas de Curso'
    )

class PartnerAnswer(models.Model):
    _name = 'curso.management.partner.answer'
    _description = 'Respuestas de Contacto'

    partner_id = fields.Many2one('res.partner', ondelete='cascade')
    question_name = fields.Char(string='Pregunta/Campo', required=True)
    value = fields.Char(string='Valor/Respuesta')