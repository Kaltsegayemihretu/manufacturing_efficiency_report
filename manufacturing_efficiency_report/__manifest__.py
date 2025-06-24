{
    'name': 'Efficiency Configuration',
    'version': '17.0.1.0.0',
    'depends': ['mrp','web','stock','report_xlsx'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/sequence.xml',
        'data/work_center.xml',
        'views/efficiency_config_views.xml', 
        'views/workorder_views.xml',
        'views/efficiency_report_template.xml', 
        'views/efficiency_report_wizard_views.xml',
        'reports/efficiency_report_actions.xml',
    ],
    'installable': True,
    'application': False,
}