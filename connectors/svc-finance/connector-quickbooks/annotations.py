"""Effect and scope annotations for the QuickBooks Online capabilities."""

SCOPE_ROLES = [
    {
        "name": "company",
        "label": "QuickBooks company",
        "description": "Company realm ID whose books the call reads or changes",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "quickbooks.capture_charge": {"effect": "destructive"},
    "quickbooks.create_account": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_attachable": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_bill": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_bill_payment": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_charge": {"effect": "destructive"},
    "quickbooks.create_class": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_company_currency": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_credit_card_payment": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_credit_memo": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_customer": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_customer_bank_account": {"effect": "write"},
    "quickbooks.create_customer_card": {"effect": "write"},
    "quickbooks.create_department": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_deposit": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_echeck": {"effect": "destructive"},
    "quickbooks.create_employee": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_estimate": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_expense": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_inventory_adjustment": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_invoice": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_item": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_journal_code": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_journal_entry": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_payment": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_payment_method": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_purchase_order": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_recurring_transaction": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_refund_receipt": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_sales_receipt": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_tax_agency": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_tax_code": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_term": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_time_activity": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_transfer": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.create_vendor": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.create_vendor_credit": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_attachable": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_bill": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_bill_payment": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_credit_card_payment": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_credit_memo": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_customer_bank_account": {"effect": "destructive"},
    "quickbooks.delete_customer_card": {"effect": "destructive"},
    "quickbooks.delete_deposit": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_estimate": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_expense": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_inventory_adjustment": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_invoice": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_journal_entry": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_payment": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_purchase_order": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_recurring_transaction": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_refund_receipt": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_sales_receipt": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_time_activity": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_transfer": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.delete_vendor_credit": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_account": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_attachable": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_bill": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_bill_payment": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_charge": {"effect": "read"},
    "quickbooks.get_charge_refund": {"effect": "read"},
    "quickbooks.get_class": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_company_currency": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_company_info": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_credit_card_payment": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_credit_memo": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_customer": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_customer_bank_account": {"effect": "read"},
    "quickbooks.get_customer_card": {"effect": "read"},
    "quickbooks.get_customer_type": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_department": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_deposit": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_echeck": {"effect": "read"},
    "quickbooks.get_echeck_refund": {"effect": "read"},
    "quickbooks.get_employee": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_entitlements": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_estimate": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_exchange_rate": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_expense": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_inventory_adjustment": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_invoice": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_item": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_journal_code": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_journal_entry": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_payment": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_payment_method": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_preferences": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_purchase_order": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_recurring_transaction": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_refund_receipt": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_reimburse_charge": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_sales_receipt": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_tax_agency": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_tax_code": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_tax_payment": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_tax_rate": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_term": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_time_activity": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.get_transfer": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_user_info": {"effect": "read", "unscoped": True},
    "quickbooks.get_vendor": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.get_vendor_credit": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_accounts": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_attachables": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_bill_payments": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_bills": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_budgets": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_changes": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_classes": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_company_currencies": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_credit_card_payments": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_credit_memos": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_customer_bank_accounts": {"effect": "read"},
    "quickbooks.list_customer_cards": {"effect": "read"},
    "quickbooks.list_customer_types": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_customers": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_departments": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_deposits": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_employees": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_estimates": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_exchange_rates": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_expenses": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_invoices": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_items": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_journal_codes": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_journal_entries": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_payment_methods": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_payments": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_purchase_orders": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_recurring_transactions": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_refund_receipts": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_reimburse_charges": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_sales_receipts": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_tax_agencies": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_tax_classifications": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_tax_codes": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_tax_payments": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_tax_rates": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_terms": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_time_activities": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_transfers": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.list_vendor_credits": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.list_vendors": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.refund_charge": {"effect": "destructive"},
    "quickbooks.refund_echeck": {"effect": "destructive"},
    "quickbooks.report_balance_sheet": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.report_cash_flow": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.report_profit_and_loss": {
        "effect": "read",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.run_query": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.run_report": {"effect": "read", "scopes": {"realm_id": "company"}},
    "quickbooks.send_credit_memo": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.send_estimate": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.send_invoice": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.send_payment": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.send_purchase_order": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.send_refund_receipt": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.send_sales_receipt": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_account": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_attachable": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_bill": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_bill_payment": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_class": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_company_currency": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_company_info": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_credit_card_payment": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_credit_memo": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_customer": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_department": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_deposit": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_employee": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_estimate": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_exchange_rate": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_expense": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_inventory_adjustment": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_invoice": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_item": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_journal_code": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_journal_entry": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_payment": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_payment_method": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_preferences": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_purchase_order": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_refund_receipt": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_sales_receipt": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_term": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_time_activity": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_transfer": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.update_vendor": {"effect": "write", "scopes": {"realm_id": "company"}},
    "quickbooks.update_vendor_credit": {
        "effect": "write",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.void_bill_payment": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.void_charge": {"effect": "destructive"},
    "quickbooks.void_invoice": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.void_payment": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
    "quickbooks.void_sales_receipt": {
        "effect": "destructive",
        "scopes": {"realm_id": "company"},
    },
}
