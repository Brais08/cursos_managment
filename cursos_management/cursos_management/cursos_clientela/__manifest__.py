# -*- coding: utf-8 -*-
{
    'name': 'Clientela (Cursos)',
    'version': '16.0.1.0.0',
    'category': 'Education',
    'summary': 'Vista unificada de contactos con actividad en cursos y datos guardados',
    'author': 'Camara Comerç',
    'depends': ['cursos_management', 'contacts'],
    'data': [
        'views/partner_clientela_views.xml',
        'views/clientela_menus.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
