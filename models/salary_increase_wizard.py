from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date, timedelta

class SalaryIncreaseWizard(models.TransientModel):
    _name = 'salary.increase.wizard'
    _description = 'Wizard for mass salary increase'

    new_start_date = fields.Date(
        string='New Start Date',
        required=True,
        default=lambda self: date.today(),
        help='تاريخ بدء العقد الجديد'
    )
    
    new_wage = fields.Float(
        string='New Wage',
        required=True,
        help='الراتب الشهري الجديد'
    )
    
    old_end_date = fields.Date(
        string='Old Contract End Date',
        help='تاريخ انتهاء العقد القديم (اختياري)'
    )
    
    employee_ids = fields.Many2many(
        'hr.employee',
        string='Employees',
        help='الموظفون الذين سيتم إنشاء عقود جديدة لهم'
    )

    @api.model
    def action_open_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Mass Salary Increase',
            'res_model': 'salary.increase.wizard',
            'view_mode': 'form',
            'target': 'new',
        }

    def action_create_new_contracts(self):
        # التحقق من المدخلات
        if not self.employee_ids:
            raise UserError(_('الرجاء اختيار موظفين على الأقل.'))
        if not self.new_start_date:
            raise UserError(_('الرجاء إدخال تاريخ بدء العقد الجديد.'))
        if self.new_wage <= 0:
            raise UserError(_('الراتب الجديد يجب أن يكون أكبر من صفر.'))

        today = date.today()
        if self.old_end_date:
            old_end = self.old_end_date
        else:
            old_end = self.new_start_date - timedelta(days=1)

        new_contracts_names = []

        for employee in self.employee_ids:
            # البحث عن العقد النشط (أحدث عقد ليس له تاريخ انتهاء أو تاريخ انتهائه في المستقبل)
            active_contract = employee.contract_ids.filtered(
                lambda c: not c.date_end or c.date_end >= today
            ).sorted('date_start', reverse=True)[:1]

            if not active_contract:
                raise UserError(_('الموظف %s ليس لديه عقد نشط.') % employee.name)

            # إنهاء العقد القديم
            active_contract.write({'date_end': old_end})

            # تحضير بيانات العقد الجديد
            new_contract_vals = {
                'employee_id': employee.id,
                'name': f'{employee.name} - New Contract',
                'date_start': self.new_start_date,
                'date_end': False,
                'wage': self.new_wage,
            }

            # نسخ الحقول الأخرى إذا كانت موجودة (تجنب AttributeError)
            # resource_calendar_id (جدول الدوام)
            if hasattr(active_contract, 'resource_calendar_id') and active_contract.resource_calendar_id:
                new_contract_vals['resource_calendar_id'] = active_contract.resource_calendar_id.id

            # salary_structure_id (هيكل الرواتب)
            if hasattr(active_contract, 'salary_structure_id') and active_contract.salary_structure_id:
                new_contract_vals['salary_structure_id'] = active_contract.salary_structure_id.id

            # department_id (القسم)
            if hasattr(active_contract, 'department_id') and active_contract.department_id:
                new_contract_vals['department_id'] = active_contract.department_id.id

            # job_id (الوظيفة)
            if hasattr(active_contract, 'job_id') and active_contract.job_id:
                new_contract_vals['job_id'] = active_contract.job_id.id

            # contract_type_id (نوع العقد)
            if hasattr(active_contract, 'contract_type_id') and active_contract.contract_type_id:
                new_contract_vals['contract_type_id'] = active_contract.contract_type_id.id

            # company_id (الشركة)
            if hasattr(active_contract, 'company_id') and active_contract.company_id:
                new_contract_vals['company_id'] = active_contract.company_id.id

            # إنشاء العقد الجديد
            new_contract = self.env['hr.contract'].create(new_contract_vals)
            new_contracts_names.append(new_contract.name)

        message = _('تم إنشاء عقود جديدة للموظفين التاليين: %s') % ', '.join(new_contracts_names)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': message,
                'type': 'success',
                'sticky': False,
            }
        }