# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    curso_registration_ids = fields.One2many(
        'curso.management.registration',
        'partner_id',
        string='Inscripciones (cursos)',
    )
    curso_registration_count = fields.Integer(
        string='Nº inscripciones',
        compute='_compute_curso_registration_count',
    )

    @api.depends('curso_registration_ids')
    def _compute_curso_registration_count(self):
        for partner in self:
            partner.curso_registration_count = len(partner.curso_registration_ids)
