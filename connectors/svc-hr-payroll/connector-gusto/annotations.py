"""Effect and scope annotations for the Gusto capabilities."""

SCOPE_ROLES = [
    {
        "name": "company",
        "label": "Gusto company",
        "description": "Company UUID, from gusto.list_companies, whose payroll and people the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "gusto.accept_salary_estimate": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.add_department_people": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.add_time_off_policy_employees": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.calculate_accruing_time_off_hours": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.cancel_payroll": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_company_benefit": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_compensation": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_contractor": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_department": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_earning_type": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_employee": {"effect": "write", "scopes": {"company_uuid": "company"}},
    "gusto.create_employee_benefit": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_employee_rehire": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_employee_termination": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_employee_ytd_benefit_amount": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_garnishment": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_general_ledger_report": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_home_address": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_location": {"effect": "write", "scopes": {"company_uuid": "company"}},
    "gusto.create_payroll_sync": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_recurring_reimbursement": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_salary_estimate": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_section603_status": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_time_off_request": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_time_sheet": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_time_sheets_batch": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.create_work_address": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.deactivate_earning_type": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_company_benefit": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_compensation": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_department": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_employee": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_employee_benefit": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_employee_rehire": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_employee_termination": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_home_address": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_recurring_reimbursement": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_time_sheet": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.delete_work_address": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_benefit_requirements": {"effect": "read", "unscoped": True},
    "gusto.get_child_support_data": {"effect": "read", "unscoped": True},
    "gusto.get_company": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_company_benefit": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_company_benefit_summary": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_compensation": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_contractor": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_contractor_payment": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_current_user": {"effect": "read", "unscoped": True},
    "gusto.get_department": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_employee": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_employee_benefit": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_employee_compensations": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_employee_rehire": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_employee_termination": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_employment_history": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_garnishment": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_home_address": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_location": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_pay_schedule": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_pay_schedule_assignments": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_payroll": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_payroll_sync": {"effect": "read"},
    "gusto.get_recurring_reimbursement": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_report": {"effect": "read"},
    "gusto.get_salary_estimate": {"effect": "read"},
    "gusto.get_section603_status": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_supported_benefit": {"effect": "read", "unscoped": True},
    "gusto.get_time_off_policy": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.get_time_sheet": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.get_time_sheets_batch": {"effect": "read"},
    "gusto.get_token_info": {"effect": "read", "unscoped": True},
    "gusto.get_work_address": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.list_companies": {"effect": "read"},
    "gusto.list_company_admins": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_company_benefit_employee_benefits": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_company_benefits": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_company_custom_fields": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_company_notifications": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_contractor_payments": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_contractors": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.list_contribution_exclusions": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_departments": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.list_earning_types": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_benefits": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_custom_fields": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_garnishments": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_home_addresses": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_jobs": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_terminations": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_time_off_activities": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_work_addresses": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employee_ytd_benefit_amounts": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_employees": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.list_location_minimum_wages": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_locations": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.list_pay_periods": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.list_pay_schedules": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_payrolls": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.list_recurring_reimbursements": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_section603_statuses": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_supported_benefits": {"effect": "read", "unscoped": True},
    "gusto.list_termination_pay_periods": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_time_off_policies": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_time_off_requests": {
        "effect": "read",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.list_time_sheets": {"effect": "read", "scopes": {"company_uuid": "company"}},
    "gusto.prepare_payroll": {"effect": "write", "scopes": {"company_uuid": "company"}},
    "gusto.remove_department_people": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.run_payroll": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_company": {
        "effect": "destructive",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_company_benefit": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_company_benefit_employee_benefits": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_compensation": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_contractor": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_contribution_exclusions": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_department": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_earning_type": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_employee": {"effect": "write", "scopes": {"company_uuid": "company"}},
    "gusto.update_employee_benefit": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_employee_rehire": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_employee_termination": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_garnishment": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_home_address": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_location": {"effect": "write", "scopes": {"company_uuid": "company"}},
    "gusto.update_payroll": {"effect": "write", "scopes": {"company_uuid": "company"}},
    "gusto.update_recurring_reimbursement": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_salary_estimate": {"effect": "write"},
    "gusto.update_section603_status": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_time_sheet": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
    "gusto.update_work_address": {
        "effect": "write",
        "scopes": {"company_uuid": "company"},
    },
}
