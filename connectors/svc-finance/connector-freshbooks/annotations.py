"""Effect and scope annotations for the FreshBooks capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "FreshBooks accounting account",
        "description": "Accounting account ID, from get_me, that the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "business",
        "label": "FreshBooks business",
        "description": "Business ID, from get_me, for projects, services and time tracking",
        "case_insensitive": False,
    },
    {
        "name": "business_uuid",
        "label": "FreshBooks business UUID",
        "description": "Business UUID, from get_me, for the ledger and accounting reports",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "freshbooks.add_invoice_payment_option": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_bill": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.create_bill_payment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_bill_vendor": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_callback": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_client": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_credit_note": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_estimate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_expense": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_invoice": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_invoice_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_item": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.create_journal_entry": {
        "effect": "write",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.create_ledger_account": {
        "effect": "write",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.create_other_income": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_payment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.create_project": {
        "effect": "write",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.create_service": {
        "effect": "write",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.create_service_rate": {
        "effect": "write",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.create_task": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.create_tax": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.create_time_entry": {
        "effect": "write",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.delete_bill": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_bill_payment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_bill_vendor": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_callback": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_client": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_credit_note": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_estimate": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_expense": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_gateway": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_invoice": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_invoice_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_item": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_other_income": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_payment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_project": {
        "effect": "destructive",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.delete_task": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_tax": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.delete_time_entry": {
        "effect": "destructive",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.get_bill": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_bill_payment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_bill_vendor": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_callback": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_client": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_credit_note": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_default_payment_options": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_estimate": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_expense": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_expense_category": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_invoice": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_invoice_payment_options": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_invoice_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_item": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_ledger_account": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.get_me": {"effect": "read", "unscoped": True},
    "freshbooks.get_other_income": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.get_payment": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_project": {"effect": "read", "scopes": {"business_id": "business"}},
    "freshbooks.get_service": {"effect": "read", "scopes": {"business_id": "business"}},
    "freshbooks.get_service_rate": {
        "effect": "read",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.get_task": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_tax": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.get_team_member": {
        "effect": "read",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.get_time_entry": {
        "effect": "read",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.list_account_entry_details": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.list_bill_payments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_bill_vendors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_bills": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_callbacks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_clients": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_credit_notes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_estimates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_expense_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_expenses": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_gateways": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_invoice_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_invoices": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_items": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_journal_entries": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.list_other_income": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.list_payments": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_projects": {
        "effect": "read",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.list_services": {
        "effect": "read",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.list_tasks": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_taxes": {"effect": "read", "scopes": {"account_id": "account"}},
    "freshbooks.list_team_members": {
        "effect": "read",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.list_time_entries": {
        "effect": "read",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.mark_invoice_sent": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.report_accounts_aging": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.report_balance_sheet": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.report_cash_flow": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.report_chart_of_accounts": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.report_expense_details": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.report_general_ledger": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.report_invoice_details": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.report_manual_journal_entries": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.report_payments_collected": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.report_profit_and_loss": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.report_tax_summary": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.report_trial_balance": {
        "effect": "read",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.resend_callback_verification": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.send_invoice": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.update_bill": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_bill_payment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_bill_vendor": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_client": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_credit_note": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_estimate": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_expense": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_invoice": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_invoice_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_item": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.update_journal_entry": {
        "effect": "write",
        "scopes": {"business_uuid": "business_uuid"},
    },
    "freshbooks.update_other_income": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_payment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "freshbooks.update_project": {
        "effect": "write",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.update_service_rate": {
        "effect": "write",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.update_task": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.update_tax": {"effect": "write", "scopes": {"account_id": "account"}},
    "freshbooks.update_time_entry": {
        "effect": "write",
        "scopes": {"business_id": "business"},
    },
    "freshbooks.verify_callback": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
}
