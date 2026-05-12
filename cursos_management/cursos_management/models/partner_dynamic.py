# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class PartnerDynamicField(models.Model):
    """Definición global de un campo reutilizable (contacto/empresa + formularios)."""
    _name = 'curso.partner.dynamic.field'
    _description = 'Campo dinámico de contacto'
    _order = 'sequence, name'

    name = fields.Char(
        string='Código técnico',
        required=True,
        help='Único, sin espacios. Ej: nivel_estudios, jubilado',
    )
    label = fields.Char(string='Etiqueta', required=True, translate=True)
    field_type = fields.Selection(
        [
            ('char', 'Texto corto'),
            ('text', 'Texto largo'),
            ('boolean', 'Sí / No'),
            ('date', 'Fecha'),
            ('selection', 'Lista de opciones'),
        ],
        string='Tipo',
        default='char',
        required=True,
    )
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    available_contact = fields.Boolean(
        string='Personas',
        default=True,
        help='Mostrar en contactos (no empresa).',
    )
    available_company = fields.Boolean(
        string='Empresas',
        default=False,
        help='Mostrar también en empresas.',
    )
    option_ids = fields.One2many(
        'curso.partner.dynamic.field.option',
        'field_id',
        string='Opciones',
    )
    course_count = fields.Integer(
        string='Cursos que lo usan',
        compute='_compute_course_count',
        store=False,
    )

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'Ya existe un campo con este código. Reutilízalo en lugar de duplicar.'),
    ]

    @api.constrains('field_type', 'option_ids')
    def _check_selection_options(self):
        for rec in self:
            if rec.field_type == 'selection' and not rec.option_ids:
                raise ValidationError(
                    'Los campos de tipo "Lista de opciones" deben tener al menos una opción.'
                )

    @api.constrains('available_contact', 'available_company')
    def _check_target_audience(self):
        for rec in self:
            if not rec.available_contact and not rec.available_company:
                raise ValidationError('Indica al menos un destino: Personas o Empresas.')

    @api.depends()
    def _compute_course_count(self):
        ExtraField = self.env['curso.management.extra_field']
        Course = self.env['curso.management.course']
        for rec in self:
            via_extra = ExtraField.search(
                [('linked_partner_field_id', '=', rec.id)]
            ).mapped('course_id').ids
            via_m2m = Course.search(
                [('partner_dynamic_field_ids', 'in', [rec.id])]
            ).ids
            rec.course_count = len(set(via_extra + via_m2m))

    def action_view_courses(self):
        """Abre los cursos que utilizan este campo (por extra_field o M2M)."""
        self.ensure_one()
        ExtraField = self.env['curso.management.extra_field']
        Course = self.env['curso.management.course']
        via_extra_ids = ExtraField.search(
            [('linked_partner_field_id', '=', self.id)]
        ).mapped('course_id').ids
        via_m2m_ids = Course.search(
            [('partner_dynamic_field_ids', 'in', [self.id])]
        ).ids
        course_ids = list(set(via_extra_ids + via_m2m_ids))
        return {
            'name': 'Cursos',
            'type': 'ir.actions.act_window',
            'res_model': 'curso.management.course',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', course_ids)],
        }


class PartnerDynamicFieldOption(models.Model):
    _name = 'curso.partner.dynamic.field.option'
    _description = 'Opción de campo dinámico'
    _order = 'sequence, id'

    field_id = fields.Many2one(
        'curso.partner.dynamic.field',
        required=True,
        ondelete='cascade',
    )
    name = fields.Char(string='Etiqueta', required=True, translate=True)
    sequence = fields.Integer(default=10)


class PartnerDynamicValue(models.Model):
    """Valor por contacto. Sin fila = sin valor (equivalente a NULL)."""
    _name = 'curso.partner.dynamic.value'
    _description = 'Valor de campo dinámico en contacto'
    _rec_name = 'display_value'

    partner_id = fields.Many2one(
        'res.partner',
        required=True,
        ondelete='cascade',
        index=True,
    )
    field_id = fields.Many2one(
        'curso.partner.dynamic.field',
        required=True,
        ondelete='restrict',
        index=True,
    )
    field_type = fields.Selection(
        related='field_id.field_type',
        store=True,
        readonly=True,
    )
    show_value_char = fields.Boolean(compute='_compute_show_inputs', store=False)
    show_value_text = fields.Boolean(compute='_compute_show_inputs', store=False)
    show_value_boolean = fields.Boolean(compute='_compute_show_inputs', store=False)
    show_value_date = fields.Boolean(compute='_compute_show_inputs', store=False)

    value_char = fields.Char(string='Texto')
    value_text = fields.Text(string='Texto largo')
    value_boolean = fields.Boolean(string='Sí/No')
    value_date = fields.Date(string='Fecha')
    value_selection = fields.Char(string='Opción (valor interno)')
    # Many2one para mostrar un desplegable nativo con las opciones del campo global
    value_option_id = fields.Many2one(
        'curso.partner.dynamic.field.option',
        string='Opción',
        domain="[('field_id', '=', field_id)]",
        ondelete='set null',
    )

    display_value = fields.Char(string='Valor', compute='_compute_display_value', store=False)

    _sql_constraints = [
        ('partner_field_unique', 'unique(partner_id, field_id)', 'Este campo ya está definido para el contacto.'),
    ]

    @api.depends('field_id', 'field_id.field_type')
    def _compute_show_inputs(self):
        for rec in self:
            t = rec.field_type
            rec.show_value_char = t in ('char', 'selection')
            rec.show_value_text = t == 'text'
            rec.show_value_boolean = t == 'boolean'
            rec.show_value_date = t == 'date'

    @api.onchange('field_id')
    def _onchange_field_id(self):
        self.value_char = False
        self.value_text = False
        self.value_boolean = False
        self.value_date = False
        self.value_selection = False
        self.value_option_id = False

    @api.onchange('value_option_id')
    def _onchange_value_option_id(self):
        """Sincroniza la opción seleccionada con value_char y value_selection."""
        if self.value_option_id:
            self.value_selection = self.value_option_id.name
            self.value_char = self.value_option_id.name

    @api.constrains('partner_id', 'field_id')
    def _check_field_for_partner_kind(self):
        for rec in self:
            f = rec.field_id
            if rec.partner_id.is_company and not f.available_company:
                raise ValidationError(
                    'El campo "%s" no está habilitado para empresas.' % f.label
                )
            if not rec.partner_id.is_company and not f.available_contact:
                raise ValidationError(
                    'El campo "%s" no está habilitado para personas.' % f.label
                )

    @api.depends(
        'field_type',
        'value_char',
        'value_text',
        'value_boolean',
        'value_date',
        'value_selection',
        'field_id',
    )
    def _compute_display_value(self):
        for rec in self:
            t = rec.field_type
            if t == 'boolean':
                if rec.value_boolean is True:
                    rec.display_value = 'Sí'
                elif rec.value_boolean is False:
                    rec.display_value = 'No'
                else:
                    rec.display_value = ''
            elif t == 'date' and rec.value_date:
                rec.display_value = str(rec.value_date)
            elif t in ('char', 'selection'):
                rec.display_value = rec.value_char or rec.value_selection or ''
            elif t == 'text':
                rec.display_value = (rec.value_text or '')[:200]
            else:
                rec.display_value = ''

    @api.model
    def set_partner_value(self, partner, field, raw_post_value):
        """Actualiza o elimina el valor desde un formulario web. raw puede ser None o ''."""
        self = self.sudo()
        if not partner or not field:
            return
        field = field.sudo()
        t = field.field_type
        # Sin dato: borrar línea si existía
        if raw_post_value is None or raw_post_value == '':
            existing = self.search([('partner_id', '=', partner.id), ('field_id', '=', field.id)])
            existing.unlink()
            return

        vals = {
            'partner_id': partner.id,
            'field_id': field.id,
            'value_char': False,
            'value_text': False,
            'value_boolean': False,
            'value_date': False,
            'value_selection': False,
        }
        if t == 'boolean':
            vals['value_boolean'] = raw_post_value in (True, 'on', '1', 'yes', 'sí', 'Sí', True)
        elif t == 'date':
            vals['value_date'] = raw_post_value or False
        elif t == 'text':
            vals['value_text'] = raw_post_value
        elif t == 'selection':
            vals['value_selection'] = raw_post_value
            vals['value_char'] = raw_post_value
        else:
            vals['value_char'] = raw_post_value

        existing = self.search([('partner_id', '=', partner.id), ('field_id', '=', field.id)], limit=1)
        if existing:
            existing.write(vals)
        else:
            self.create(vals)
