{
    'name': 'Gestión de Cursos',
    'version': '1.0',
    'category': 'Education',
    'summary': 'Gestión de formaciones, inscripciones y análisis dinámico',
    'author': 'Camara Comerç',
    'depends': ['base', 'mail', 'website', 'calendar', 'mass_mailing', 'crm'],
    'assets': {
        'web.assets_frontend': [
            'cursos_management/static/src/js/signature.js',
        ],
    },
    'data': [
        'security/ir.model.access.csv',
        'data/mail_templates.xml',
        'views/curso_views.xml',    # <-- Vistas primero
        'views/curso_actions.xml',  # <-- Acciones después
        'views/partner_dynamic_views.xml',
        'views/tag_views.xml',
        'views/curso_menus.xml',
        'views/website_templates.xml',
        'views/partner_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}