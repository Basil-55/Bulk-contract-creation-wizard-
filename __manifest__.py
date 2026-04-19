{
    'name': 'HR Salary Increase Wizard',
    'version': '18.0.1.0.0',
    'category': 'Human Resources',
    'depends': ['hr', 'hr_payroll_community'],
    'data': [
        'security/ir.model.access.csv',
        'views/salary_increase_wizard_view.xml',
        'views/server_action.xml',
    ],
    'installable': True,
}
