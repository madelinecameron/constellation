"""Effect and scope annotations for the Tesla capabilities."""

SCOPE_ROLES = [
    {
        "name": "vehicle",
        "label": "Tesla vehicle",
        "description": "Vehicle VIN the call reads from or sends commands to",
        "case_insensitive": True,
    },
    {
        "name": "energy_site",
        "label": "Energy site",
        "description": "Powerwall or Solar energy site id the call reads or changes",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "tesla.actuate_trunk": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.add_charge_schedule": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.add_precondition_schedule": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.adjust_volume": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.auto_seat_climate_request": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.auto_steering_wheel_heat_climate_request": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.cancel_software_update": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.charge_max_range": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.charge_port_door_close": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.charge_port_door_open": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.charge_standard": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.charge_start": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.charge_stop": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.clear_pin_to_drive_admin": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.climate_start": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.climate_stop": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.close_tonneau": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.create_invitation": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.delete_fleet_telemetry_config": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.energy_backup_history": {
        "effect": "read",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.energy_charge_history": {
        "effect": "read",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.energy_history": {"effect": "read", "scopes": {"site_id": "energy_site"}},
    "tesla.energy_live_status": {
        "effect": "read",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.energy_site_info": {"effect": "read", "scopes": {"site_id": "energy_site"}},
    "tesla.erase_user_data": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.flash_lights": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_charge_state": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_charging_invoice": {"effect": "read"},
    "tesla.get_climate_state": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_drive_state": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_eligible_subscriptions": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_eligible_upgrades": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_fleet_status": {"effect": "read"},
    "tesla.get_fleet_telemetry_config": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_fleet_telemetry_errors": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_location": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_mobile_enabled": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_nearby_superchargers": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_recent_alerts": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_release_notes": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_service_data": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_user_feature_config": {"effect": "read", "unscoped": True},
    "tesla.get_user_orders": {"effect": "read"},
    "tesla.get_user_profile": {"effect": "read", "unscoped": True},
    "tesla.get_user_region": {"effect": "read", "unscoped": True},
    "tesla.get_vehicle": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_vehicle_data": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.get_vehicle_data_cached": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_vehicle_options": {
        "effect": "read",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.get_warranty_details": {"effect": "read"},
    "tesla.heated_seat_request": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.honk_horn": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.keep_accessory_power_mode": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.list_charging_history": {"effect": "read", "scopes": {"vin": "vehicle"}},
    "tesla.list_drivers": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.list_invitations": {"effect": "read", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.list_products": {"effect": "read"},
    "tesla.list_vehicles": {"effect": "read"},
    "tesla.lock": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.media_next_fav": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.media_next_track": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.media_prev_fav": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.media_prev_track": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.media_toggle_playback": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.media_volume_down": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.media_volume_up": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.open_tonneau": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.parental_controls_activate": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.parental_controls_clear_pin_admin": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.parental_controls_deactivate": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.parental_controls_enable_setting": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.parental_controls_set_speed_limit": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.redeem_invitation": {"effect": "write"},
    "tesla.remote_boombox": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.remote_start_drive": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.remove_charge_schedule": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.remove_driver": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.remove_precondition_schedule": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.reset_pin_to_drive_pin": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.reset_valet_pin": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.revoke_invitation": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.schedule_software_update": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.seat_cooler_request": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.send_signed_command": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_backup_reserve": {
        "effect": "write",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.set_bioweapon_mode": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_cabin_overheat_protection": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_charge_limit": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.set_charging_amps": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_climate_keeper_mode": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_cop_temp": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.set_grid_import_export": {
        "effect": "write",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.set_guest_mode": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.set_low_power_mode": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_navigation_destination": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_navigation_gps": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_navigation_route": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_navigation_supercharger": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_navigation_waypoints": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_off_grid_vehicle_charging_reserve": {
        "effect": "write",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.set_operation_mode": {
        "effect": "write",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.set_pin_to_drive": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_preconditioning_max": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_scheduled_charging": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_scheduled_departure": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.set_sentry_mode": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.set_storm_mode": {"effect": "write", "scopes": {"site_id": "energy_site"}},
    "tesla.set_temps": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.set_time_of_use_settings": {
        "effect": "write",
        "scopes": {"site_id": "energy_site"},
    },
    "tesla.set_valet_mode": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.set_vehicle_name": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.speed_limit_activate": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.speed_limit_clear_pin": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.speed_limit_clear_pin_admin": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.speed_limit_deactivate": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.speed_limit_set_limit": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.steering_wheel_heat_level_request": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.steering_wheel_heater_request": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.stop_tonneau": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.sunroof_control": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.trigger_homelink": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.unlock": {"effect": "destructive", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.upcoming_calendar_entries": {
        "effect": "write",
        "scopes": {"vehicle_tag": "vehicle"},
    },
    "tesla.wake_up": {"effect": "write", "scopes": {"vehicle_tag": "vehicle"}},
    "tesla.window_control": {
        "effect": "destructive",
        "scopes": {"vehicle_tag": "vehicle"},
    },
}
