"""Effect and scope annotations for the Xero capabilities."""

SCOPE_ROLES = [
    {
        "name": "tenant",
        "label": "Xero organisation",
        "description": "Tenant ID of the Xero organisation the call acts on, from list_tenants",
        "case_insensitive": False,
    }
]

ANNOTATIONS = {
    "xero.add_bank_transaction_note": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.add_bank_transfer_note": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.add_batch_payment_note": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.add_contact_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_contacts_to_group": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.add_credit_note_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_invoice_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_item_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_manual_journal_note": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.add_overpayment_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_payment_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_prepayment_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_purchase_order_note": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.add_quote_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.add_repeating_invoice_note": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.allocate_credit_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.allocate_overpayment": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.allocate_prepayment": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.approve_payroll_au_leave_application": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.approve_payroll_nz_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.approve_payroll_uk_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.count_associations": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.create_account": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_asset": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_asset_type": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_bank_transaction": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_bank_transfer": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_batch_payment": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_contact": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_contact_group": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_credit_note": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_currency": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_file_association": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_folder": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_invoice": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_item": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_linked_transaction": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_manual_journal": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payment": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_payroll_au_employee": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_au_leave_application": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_au_pay_run": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_au_payroll_calendar": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_au_superfund": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_au_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_deduction": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_earnings_rate": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_earnings_template": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_earnings_templates": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_employee": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_employee_leave": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_employee_leave_type": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_employment": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_leave_setup": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_leave_type": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_opening_balances": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_pay_run": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_pay_run_calendar": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_payment_method": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_reimbursement": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_salary_and_wage": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_superannuation": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_timesheet_line": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_nz_working_pattern": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_benefit": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_deduction": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_earnings_rate": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_earnings_template": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_earnings_templates": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_employee": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_employee_leave": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_employee_leave_type": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_employment": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_leave_type": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_opening_balances": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_pay_run_calendar": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_payment_method": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_reimbursement": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_salary_and_wage": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_statutory_sick_leave": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_payroll_uk_timesheet_line": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_project": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_project_task": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_purchase_order": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_quote": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_repeating_invoice": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_tax_rate": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_time_entry": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.create_tracking_category": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.create_tracking_option": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_account": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.delete_bank_transfer": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_batch_payment": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_credit_note_allocation": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_file": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.delete_file_association": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_folder": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.delete_item": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.delete_linked_transaction": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_overpayment_allocation": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payment": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.delete_payroll_nz_earnings_template": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_nz_employee_leave": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_nz_salary_and_wage": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_nz_timesheet": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_nz_timesheet_line": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_nz_working_pattern": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_uk_earnings_template": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_uk_employee_leave": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_uk_salary_and_wage": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_uk_timesheet": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_payroll_uk_timesheet_line": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_prepayment_allocation": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_project_task": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_time_entry": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_tracking_category": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.delete_tracking_option": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.disconnect_tenant": {"effect": "destructive"},
    "xero.email_invoice": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.get_account": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_asset": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_asset_settings": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_bank_transaction": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_bank_transfer": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_batch_payment": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_branding_theme": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_budget": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_contact": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_contact_cis_settings": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_contact_group": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_credit_note": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_file": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_folder": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_inbox": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_invoice": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_invoice_reminder_settings": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_item": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_linked_transaction": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_manual_journal": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_online_invoice_url": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_organisation_cis_settings": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_overpayment": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_payment": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_payroll_au_employee": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_au_leave_application": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_au_pay_run": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_au_payroll_calendar": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_au_payslip": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_au_settings": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_au_superfund": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_au_timesheet": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_deduction": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_earnings_rate": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_employee": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_employee_tax": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_leave_type": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_pay_run": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_pay_run_calendar": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_pay_template": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_payment_method": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_payslip": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_reimbursement": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_salary_and_wage": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_settings": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_statutory_deduction": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_superannuation": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_timesheet": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_tracking_categories": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_nz_working_pattern": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_benefit": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_deduction": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_earnings_order": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_earnings_rate": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_employee": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_employee_leave": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_employee_tax": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_leave_type": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_opening_balances": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_pay_run": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_pay_run_calendar": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_pay_template": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_payment_method": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_payslip": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_reimbursement": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_salary_and_wage": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_settings": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_statutory_leave_balance": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_statutory_sick_leave": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_timesheet": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_payroll_uk_tracking_categories": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.get_prepayment": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_project": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_project_task": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_purchase_order": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_quote": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_repeating_invoice": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_tax_rate": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_tax_report": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_time_entry": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_tracking_category": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.get_user": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_accounts": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_asset_types": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_assets": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_attachments": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_bank_transaction_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_bank_transactions": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_bank_transfer_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_bank_transfers": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_batch_payment_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_batch_payments": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_branding_themes": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_budgets": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_contact_groups": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_contact_history": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_contacts": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_credit_note_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_credit_notes": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_currencies": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_file_associations": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_files": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_folders": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_invoice_history": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_invoices": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_item_history": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_items": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_linked_transactions": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_manual_journal_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_manual_journals": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_object_associations": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_organisation_actions": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_organisations": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_overpayment_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_overpayments": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_payment_history": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_payments": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_payroll_au_employees": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_leave_applications": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_leave_applications_with_periods": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_pay_items": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_pay_runs": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_payroll_calendars": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_superfund_products": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_superfunds": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_au_timesheets": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_deductions": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_earnings_rates": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_employee_leave": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_employee_leave_types": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_employees": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_leave_balances": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_leave_periods": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_leave_types": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_opening_balances": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_pay_run_calendars": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_pay_runs": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_payslips": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_reimbursements": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_salary_and_wages": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_statutory_deductions": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_superannuations": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_timesheets": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_nz_working_patterns": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_benefits": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_deductions": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_earnings_orders": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_earnings_rates": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_employee_leave": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_employee_leave_types": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_employees": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_leave_balances": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_leave_periods": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_leave_types": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_pay_run_calendars": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_pay_runs": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_payslips": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_reimbursements": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_salary_and_wages": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_statutory_leaves": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_payroll_uk_timesheets": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_prepayment_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_prepayments": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_project_tasks": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_project_users": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_projects": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_purchase_order_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_purchase_orders": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_quote_history": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_quotes": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_repeating_invoice_history": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_repeating_invoices": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_tax_rates": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_tax_reports": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_tenants": {"effect": "read", "unscoped": True},
    "xero.list_time_entries": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.list_tracking_categories": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.list_users": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.reject_payroll_au_leave_application": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.remove_all_contacts_from_group": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.remove_contact_from_group": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.report_aged_payables": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.report_aged_receivables": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.report_balance_sheet": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.report_bank_summary": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.report_executive_summary": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.report_profit_and_loss": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.report_ten_ninety_nine": {
        "effect": "read",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.report_trial_balance": {"effect": "read", "scopes": {"tenant_id": "tenant"}},
    "xero.revert_payroll_nz_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.revert_payroll_uk_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_account": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_bank_transaction": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_contact": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_contact_group": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_credit_note": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_file": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_folder": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_invoice": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.update_item": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_linked_transaction": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_manual_journal": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_au_employee": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_au_leave_application": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_au_pay_items": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_au_pay_run": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_au_payslip": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_au_superfund": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_au_timesheet": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_nz_earnings_template": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_nz_employee": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_nz_employee_leave": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_nz_employee_tax": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_nz_payslip": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_nz_salary_and_wage": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_nz_timesheet_line": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_uk_earnings_template": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_uk_employee": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_uk_employee_leave": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_uk_opening_balances": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_uk_salary_and_wage": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_payroll_uk_timesheet_line": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_project": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_project_status": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_project_task": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_purchase_order": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_quote": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.update_repeating_invoice": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_setup": {"effect": "destructive", "scopes": {"tenant_id": "tenant"}},
    "xero.update_tax_rate": {
        "effect": "destructive",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_time_entry": {"effect": "write", "scopes": {"tenant_id": "tenant"}},
    "xero.update_tracking_category": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
    "xero.update_tracking_option": {
        "effect": "write",
        "scopes": {"tenant_id": "tenant"},
    },
}
