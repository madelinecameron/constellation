"""Effect and scope annotations for the Octopus Energy capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "Octopus account",
        "description": "Octopus account number (A-XXXXXXXX) the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "octopus.create_refund_request": {
        "effect": "destructive",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_account": {"effect": "read", "scopes": {"account_number": "account"}},
    "octopus.get_account_balance": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_annual_electricity_consumption": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_annual_gas_consumption": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_balance_forecast": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_carbon_intensity_forecast": {"effect": "read", "unscoped": True},
    "octopus.get_comms_preferences": {"effect": "read", "unscoped": True},
    "octopus.get_electricity_consumption": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_electricity_day_unit_rates": {"effect": "read", "unscoped": True},
    "octopus.get_electricity_ev_device_off_peak_unit_rates": {
        "effect": "read",
        "unscoped": True,
    },
    "octopus.get_electricity_ev_device_peak_unit_rates": {
        "effect": "read",
        "unscoped": True,
    },
    "octopus.get_electricity_meter_point": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_electricity_night_unit_rates": {"effect": "read", "unscoped": True},
    "octopus.get_electricity_prepay_ledgers": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_electricity_standard_unit_rates": {"effect": "read", "unscoped": True},
    "octopus.get_electricity_standing_charges": {"effect": "read", "unscoped": True},
    "octopus.get_energy_product": {"effect": "read", "unscoped": True},
    "octopus.get_gas_consumption": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_gas_prepay_ledgers": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_gas_standard_unit_rates": {"effect": "read", "unscoped": True},
    "octopus.get_gas_standing_charges": {"effect": "read", "unscoped": True},
    "octopus.get_grid_supply_point": {"effect": "read", "unscoped": True},
    "octopus.get_heat_pump_device": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_heat_pump_status": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_kraken_version": {"effect": "read", "unscoped": True},
    "octopus.get_loyalty_points_balance": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_octoplus_account_info": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_product": {"effect": "read", "unscoped": True},
    "octopus.get_rate_limit_info": {"effect": "read", "unscoped": True},
    "octopus.get_refund_eligibility": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_smart_meter_data_preferences": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_smart_meter_telemetry": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_solar_generation_estimate": {"effect": "read", "unscoped": True},
    "octopus.get_viewer": {"effect": "read", "unscoped": True},
    "octopus.get_weekly_usage_insights": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.get_winter_gas_comparison": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.join_octoplus": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_account_events": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_accounts": {"effect": "read"},
    "octopus.list_active_campaign_offers": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_agreement_rates": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_agreements": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_annual_statements": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_applicable_rates": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_available_products": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_bills": {"effect": "read", "scopes": {"account_number": "account"}},
    "octopus.list_campaigns": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_completed_dispatches": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_direct_debit_instructions": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_electricity_meter_points": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_electricity_meter_readings": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_electricity_meters": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_energy_products": {"effect": "read", "unscoped": True},
    "octopus.list_flex_devices": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_gas_meter_points": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_gas_meter_readings": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_gas_meters": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_grid_supply_points": {"effect": "read", "unscoped": True},
    "octopus.list_ledgers": {"effect": "read", "scopes": {"account_number": "account"}},
    "octopus.list_measurements": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_payment_methods": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_payment_plans": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_payment_schedules": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_planned_dispatches": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_prepay_payments": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_product_enrolments": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_product_switch_dates": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_products": {"effect": "read", "unscoped": True},
    "octopus.list_properties": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_referrals": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_smart_meter_devices": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_transactions": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.list_vouchers": {
        "effect": "read",
        "scopes": {"account_number": "account"},
    },
    "octopus.redeem_loyalty_points": {
        "effect": "destructive",
        "scopes": {"account_number": "account"},
    },
    "octopus.request_printed_bill": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.set_flex_device_preferences": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.submit_electricity_meter_reading": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.submit_gas_meter_reading": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_billing_address": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_billing_email": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_billing_name": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_boost_charge": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_comms_delivery_preference": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_comms_preferences": {"effect": "write"},
    "octopus.update_flex_device_grid_export": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_flex_device_smart_control": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_payment_schedule_amount": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_payment_schedule_day": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
    "octopus.update_smart_meter_data_preferences": {
        "effect": "write",
        "scopes": {"account_number": "account"},
    },
}
