# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "All in one Hospital Management | Healthcare Management | Pharmacy Management",
    'description': """
        - Appointment Management
        - Case Management
        - Patient Management
        - Surgery Management
        - Patient Hospitalization
        - Pharmacy Management
        - Invoice Management
        - Disease Management
        - Medical Staffs Management
        - LabTest Management
        - Maintenance Management
    """,
    'summary': """
        Complete Hospital Management Solutions
    """,
    'version': "19.0.1.2",
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'category': "Medical",
    'depends': ['contacts', 'account', 'mail', 'sale_management', 'product', 'stock'],
    'data': [
        # security
        'security/ir.model.access.csv',
        'security/groups.xml',
        'security/ir_rules.xml',
        # wizard views
        'wizard/appointment_wizard_view.xml',
        'wizard/admit_wizard_view.xml',
        'wizard/appointment_details_wizrd_view.xml',
        'wizard/confirm_appointment_wizard_view.xml',
        # Views
        'data/sequence.xml',
        'data/data.xml',
        'data/ir_cron.xml',
        'data/hospital_product_data.xml',
        'views/assets.xml',
        'views/hospital_patient_view.xml',
        'views/hospital_appointment_view.xml',
        'views/hospital_room_view.xml',
        'views/hospital_staff_view.xml',
        'views/disease_details_views.xml',
        'views/hospital_surgery_details.xml',
        'views/medical_report_view.xml',
        'views/medicament_group_view.xml',
        'views/patient_report_view.xml',
        'views/room_manage_view.xml',
        'views/hospital_prescription_view.xml',
        'views/medicine_intake_view.xml',
        'views/surgery_details_view.xml',
        'views/patient_case_view.xml',
        'views/surgery_tag_view.xml',
        'views/hospital_maintenance_view.xml',
        'views/treatment_type_view.xml',
        'views/patient_vaccine_views.xml',
        # Inherit Views
        'views/contact_patient_inherit.xml',
        'views/patient_product_inherit_view.xml',
        'views/bill_inherit_view.xml',
        'views/res_config_view.xml',
        # Report views
        'report/patient_card_report_template.xml',
        'report/prescription_report_template.xml',
        'report/patient_information_report_template.xml',
        # Mail Templates
        'data/appointment_confirmed_mail_template.xml',
        # menus
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_hospital_management/static/src/scss/style.scss',
            'tk_hospital_management/static/src/js/lib/apexcharts.js',
            'tk_hospital_management/static/src/js/lib/index.js',
            'tk_hospital_management/static/src/js/lib/Animated.js',
            'tk_hospital_management/static/src/js/lib/Responsive.js',
            'tk_hospital_management/static/src/js/lib/percent.js',
            'tk_hospital_management/static/src/js/lib/xy.js',
            'tk_hospital_management/static/src/js/hospital_owl.js',
            'tk_hospital_management/static/src/xml/template.xml',
        ],
    },
    'images': [
        'static/description/hospital.gif',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': True,
    'auto_install': False,
    'price': 199,
    'currency': 'EUR',
}
