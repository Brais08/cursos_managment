# -*- coding: utf-8 -*-
from odoo import models, fields

class CursoTag(models.Model):
    _name = 'curso.management.tag'
    _description = 'Etiquetas de Cursos'

    name = fields.Char(string='Nombre', required=True)
    color = fields.Integer(string='Color Index')
    
    # IMPORTANTE: Mismo nombre de tabla 'curso_tag_final_rel'
    course_ids = fields.Many2many(
        'curso.management.course', 
        'curso_tag_final_rel', 
        'tag_id', 
        'course_id', 
        string='Cursos Relacionados'
    )
    
    partner_ids = fields.Many2many(
        'res.partner',
        'curso_tag_partner_rel',
        'tag_id',
        'partner_id',
        string='Contactos/Estudiantes'
    )