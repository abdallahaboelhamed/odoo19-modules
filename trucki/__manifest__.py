{
    'name': 'Trucki - Heavy Truck Transportation',
    'version': '19.0.1.3.0',
    'category': 'Services/Fleet',
    'summary': 'Heavy truck transport management: trips, routes, contracts, trailers, fuel, weighbridge, claims',
    'description': 'Port of the ERPNext "Trucki" app to Odoo 19 (phase 1: core operations).',
    'author': 'Ported from Trucki (ERPNext)',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'fleet', 'contacts', 'account'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'data/cron_data.xml',
        'views/master_views.xml',
        'views/trip_views.xml',
        'views/operations_views.xml',
        'views/settings_views.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'trucki/static/src/dashboard/**/*',
        ],
    },
    'application': True,
    'installable': True,
}
