"""UptimeRobot capability declarations.

Spec source of truth: clawband/specs/connectors/uptimerobot.md.

Scope model: UptimeRobot's API key tiers (Main / Read-only / Monitor-specific)
are coarse — Read-only can't mutate anything, Monitor-specific can only read
one monitor. The connector requires the Main key (see field help text in
provider config). Scopes here group read vs write per resource so an installer
can grant a narrow scope set.
"""

_MONITOR_ID_PROP = {
    "type": "integer",
    "x-enum-from": "uptimerobot.get_monitors",
    "x-enum-value-path": "$.monitors[*].id",
    "x-enum-label-path": "$.monitors[*].friendly_name",
}

_ALERT_CONTACT_ID_PROP = {
    "type": ["string", "integer"],
    "pattern": "^\\d+$",
    "x-enum-from": "uptimerobot.get_alert_contacts",
    "x-enum-value-path": "$.alert_contacts[*].id",
    "x-enum-label-path": "$.alert_contacts[*].friendly_name",
}

_M_WINDOW_ID_PROP = {
    "type": "integer",
    "x-enum-from": "uptimerobot.get_m_windows",
    "x-enum-value-path": "$.mwindows[*].id",
    "x-enum-label-path": "$.mwindows[*].friendly_name",
}

_PSP_ID_PROP = {
    "type": "integer",
    "x-enum-from": "uptimerobot.get_psps",
    "x-enum-value-path": "$.psps[*].id",
    "x-enum-label-path": "$.psps[*].friendly_name",
}

_FLAG = {"type": "integer", "enum": [0, 1]}

_GET_MONITORS_EXTRA_PROPS = {
    "custom_uptime_ratios": {
        "type": "string",
        "description": "Dash-separated day counts for uptime ratios, e.g. 7-30-45",
    },
    "custom_down_durations": {
        **_FLAG,
        "description": "1 to include downtime totals for custom_uptime_ratios",
    },
    "custom_uptime_ranges": {
        "type": "string",
        "description": "Dash-separated start_end unix ranges, e.g. 1700000000_1700086400",
    },
    "all_time_uptime_ratio": {**_FLAG, "description": "1 to include all-time uptime"},
    "all_time_uptime_durations": {
        **_FLAG,
        "description": "1 to include all-time up and down durations",
    },
    "logs_start_date": {
        "type": "integer",
        "description": "Unix time to start logs from; use with logs_end_date (Pro plan)",
    },
    "logs_end_date": {
        "type": "integer",
        "description": "Unix time to end logs at; use with logs_start_date (Pro plan)",
    },
    "log_types": {
        "type": "string",
        "description": "Dash-separated log types: 1=down, 2=up, 98=started, 99=paused",
    },
    "response_times_average": {
        "type": "integer",
        "minimum": 0,
        "description": "Minutes to average response times over",
    },
    "response_times_start_date": {
        "type": "integer",
        "description": "Unix time to start response times from (max 7 day span)",
    },
    "response_times_end_date": {
        "type": "integer",
        "description": "Unix time to end response times at (max 7 day span)",
    },
    "mwindows": {**_FLAG, "description": "1 to include maintenance windows"},
    "ssl": {**_FLAG, "description": "1 to include SSL certificate info"},
    "custom_http_headers": {**_FLAG, "description": "1 to include custom HTTP headers"},
    "custom_http_statuses": {
        **_FLAG,
        "description": "1 to include custom HTTP status rules",
    },
    "timezone": {**_FLAG, "description": "1 to include the account timezone"},
}

_MONITOR_WRITE_EXTRA_PROPS = {
    "keyword_case_type": {
        **_FLAG,
        "description": "Keyword match: 0=case insensitive, 1=case sensitive",
    },
    "http_auth_type": {
        "type": "integer",
        "enum": [1, 2],
        "description": "HTTP auth for http_username/password: 1=basic, 2=digest",
    },
    "http_method": {
        "type": "integer",
        "enum": [1, 2, 3, 4, 5, 6, 7],
        "description": "1=HEAD, 2=GET, 3=POST, 4=PUT, 5=PATCH, 6=DELETE, 7=OPTIONS",
    },
    "post_type": {
        "type": "integer",
        "enum": [1, 2],
        "description": "Request body format: 1=key-value, 2=raw data",
    },
    "post_value": {
        "type": "object",
        "description": "Request body sent with the check, as a JSON object",
    },
    "post_content_type": {
        **_FLAG,
        "description": "Body content type: 0=text/html, 1=application/json",
    },
    "disable_domain_expire_notifications": {
        **_FLAG,
        "description": "1 to turn off domain expiry alerts (HTTP and keyword only)",
    },
}

_EDIT_MONITOR_EXTRA_PROPS = {
    "sub_type": {
        "type": "integer",
        "enum": [1, 2, 3, 4, 5, 6, 99],
        "description": "Port monitor service; 99 means a custom port",
    },
    "port": {"type": "integer", "description": "Custom port (when sub_type=99)"},
    "keyword_type": {
        "type": "integer",
        "enum": [1, 2],
        "description": "Keyword: 1=exists, 2=not exists",
    },
    "keyword_value": {"type": "string", "description": "Keyword to look for"},
    "http_username": {"type": "string", "description": "Username for HTTP auth"},
    "http_password": {"type": "string", "description": "Password for HTTP auth"},
    "mwindows": {
        "type": "string",
        "description": "Dash-separated maintenance window ids from get_m_windows",
    },
    "custom_http_statuses": {
        "type": "string",
        "description": "Status rules as status:action pairs, e.g. 404:0_200:1",
    },
    **_MONITOR_WRITE_EXTRA_PROPS,
}

_INCIDENT_ID_PROP = {
    "type": "string",
    "description": "Incident id from get_incidents",
    "x-enum-from": "uptimerobot.get_incidents",
    "x-enum-value-path": "$.incidents[*].id",
    "x-enum-label-path": "$.incidents[*].reason",
}

_MONITOR_GROUP_ID_PROP = {
    "type": "integer",
    "x-enum-from": "uptimerobot.get_monitor_groups",
    "x-enum-value-path": "$.monitor_groups[*].id",
    "x-enum-label-path": "$.monitor_groups[*].name",
}

_TAG_ID_PROP = {
    "type": "integer",
    "x-enum-from": "uptimerobot.get_tags",
    "x-enum-value-path": "$.tags[*].id",
    "x-enum-label-path": "$.tags[*].name",
}

_INTEGRATION_ID_PROP = {
    "type": "integer",
    "x-enum-from": "uptimerobot.get_integrations",
    "x-enum-value-path": "$.integrations[*].id",
    "x-enum-label-path": "$.integrations[*].friendlyName",
}

_CURSOR_PROP = {
    "type": "string",
    "description": "next_cursor from the previous page; omit for the first page",
}


def _limit_prop(maximum: int) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "description": f"Items per page (1 to {maximum}, default 50)",
    }


_V3_MONITOR_TYPES = [
    "HTTP",
    "KEYWORD",
    "PING",
    "PORT",
    "HEARTBEAT",
    "DNS",
    "API",
    "UDP",
    "VISUAL_COMPARISON",
    "DEPENDENCY",
]

_REGION_CODES = ["na", "eu", "as", "oc"]

_REGION_DATA_PROP = {
    "type": "object",
    "description": "Check regions and per-region thresholds; omit to pick a region automatically",
    "required": ["REGION"],
    "properties": {
        "REGION": {
            "type": "array",
            "items": {"type": "string", "enum": _REGION_CODES},
            "description": "Regions to check from: na, eu, as, oc",
        },
        "MANUAL_SELECTED": {
            "type": "boolean",
            "description": "True when you pick REGION yourself",
        },
        "THRESHOLD": {
            "type": "object",
            "description": "Response time alert threshold in milliseconds per region code",
            "properties": {
                code: {"type": "integer", "minimum": 0} for code in _REGION_CODES
            },
        },
    },
}

_CUSTOM_FIELDS_PROP = {
    "type": "object",
    "additionalProperties": {"type": "string", "maxLength": 255},
    "description": "Key-value metadata, up to 20 keys (paid plans)",
}

_ASSIGNED_ALERT_CONTACTS_PROP = {
    "type": "array",
    "description": "Alert contacts to notify; replaces the current list on edit",
    "items": {
        "type": "object",
        "required": ["alertContactId", "threshold", "recurrence"],
        "properties": {
            "alertContactId": {
                "type": "integer",
                "description": "Alert contact id from get_alert_contacts",
            },
            "threshold": {
                "type": "integer",
                "minimum": 0,
                "description": "Minutes down before notifying (0 on free plans)",
            },
            "recurrence": {
                "type": "integer",
                "minimum": 0,
                "description": "Repeat the alert every N minutes; 0 sends it once",
            },
        },
    },
}

_DNS_RECORD_TYPES = [
    "A",
    "AAAA",
    "CNAME",
    "MX",
    "NS",
    "TXT",
    "SRV",
    "PTR",
    "SOA",
    "SPF",
    "DNSKEY",
    "DS",
    "NSEC",
    "NSEC3",
]

_MONITOR_CONFIG_PROP = {
    "type": "object",
    "description": "Type-specific settings; required for DNS, API, UDP, visual and dependency",
    "properties": {
        "sslExpirationPeriodDays": {
            "type": "array",
            "maxItems": 10,
            "items": {"type": "integer", "minimum": 0, "maximum": 365},
            "description": "Days before SSL expiry to send reminders (HTTP, keyword, API)",
        },
        "ipVersion": {
            "type": "string",
            "enum": ["ipv4Only", "ipv6Only"],
            "description": "Force IPv4 or IPv6; omit to prefer IPv4 with IPv6 fallback",
        },
        "applicationErrorRetries": {
            "type": "integer",
            "minimum": 0,
            "maximum": 3,
            "description": "Retries on HTTP 4xx or 5xx before alerting (HTTP, keyword, API)",
        },
        "apiAssertions": {
            "type": "object",
            "description": "Checks run on the API response (API monitors)",
            "required": ["logic", "checks"],
            "properties": {
                "logic": {
                    "type": "string",
                    "enum": ["AND", "OR"],
                    "description": "Whether all checks or any check must pass",
                },
                "checks": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 5,
                    "description": "One to five assertion checks",
                    "items": {
                        "type": "object",
                        "required": ["property", "comparison"],
                        "properties": {
                            "property": {
                                "type": "string",
                                "description": "JSONPath, headers.<name>, status_code, or body",
                            },
                            "comparison": {
                                "type": "string",
                                "enum": [
                                    "equals",
                                    "not_equals",
                                    "contains",
                                    "not_contains",
                                    "greater_than",
                                    "less_than",
                                    "is_null",
                                    "is_not_null",
                                    "is_string",
                                    "is_number",
                                    "is_boolean",
                                    "is_array",
                                    "is_object",
                                    "is_empty",
                                    "is_not_empty",
                                    "length_equals",
                                    "length_not_equals",
                                    "length_greater_than",
                                    "length_less_than",
                                    "exists",
                                    "not_exists",
                                ],
                                "description": "Comparison operator",
                            },
                            "target": {
                                "description": "Expected JSON value; omit for checks like is_null",
                            },
                        },
                    },
                },
            },
        },
        "dnsRecords": {
            "type": "object",
            "description": "Expected DNS answers by record type (DNS monitors)",
            "properties": {
                record: {"type": "array", "items": {"type": "string"}}
                for record in _DNS_RECORD_TYPES
            },
        },
        "udp": {
            "type": "object",
            "description": "UDP probe settings (UDP monitors)",
            "required": ["packetLossThreshold"],
            "properties": {
                "payload": {"type": "string", "description": "Payload to send"},
                "packetLossThreshold": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Packet loss percentage that counts as down",
                },
            },
        },
        "visualComparison": {
            "type": "object",
            "description": "Screenshot comparison settings (visual comparison monitors)",
            "properties": {
                "sensitivityThreshold": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Difference sensitivity from 0 to 100",
                },
                "viewport": {
                    "type": "string",
                    "enum": ["desktop", "mobile"],
                    "description": "Viewport used for the capture",
                },
                "areaCoordinates": {
                    "type": "object",
                    "description": "Area to compare in percent; omit for the full page",
                    "required": [
                        "percentX",
                        "percentY",
                        "percentWidth",
                        "percentHeight",
                    ],
                    "properties": {
                        name: {"type": "number", "minimum": 0, "maximum": 100}
                        for name in (
                            "percentX",
                            "percentY",
                            "percentWidth",
                            "percentHeight",
                        )
                    },
                },
            },
        },
        "dependency": {
            "type": "object",
            "description": "Third-party provider to track (dependency monitors)",
            "properties": {
                "providerUrlname": {
                    "type": "string",
                    "description": "Provider slug from the isdown catalog, e.g. github",
                },
                "trackedComponentIds": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Provider component ids to track; omit to track all",
                },
            },
        },
    },
}

_V3_MONITOR_WRITE_PROPS = {
    "url": {
        "type": "string",
        "maxLength": 10000,
        "description": "URL, hostname, or IP to check; not used by heartbeat monitors",
    },
    "timeout": {
        "type": "integer",
        "minimum": 0,
        "maximum": 60,
        "description": "Request timeout in seconds",
    },
    "port": {
        "type": "integer",
        "minimum": 1,
        "maximum": 65535,
        "description": "Port to check (port and UDP monitors)",
    },
    "keyword_type": {
        "type": "string",
        "enum": ["ALERT_EXISTS", "ALERT_NOT_EXISTS"],
        "description": "Alert when the keyword exists or when it is missing",
    },
    "keyword_value": {
        "type": "string",
        "description": "Keyword to look for in the response body",
    },
    "grace_period": {
        "type": "integer",
        "minimum": 0,
        "maximum": 86400,
        "description": "Seconds to wait past a missed heartbeat before alerting",
    },
    "http_method_type": {
        "type": "string",
        "enum": ["HEAD", "GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "QUERY"],
        "description": "HTTP method; defaults to HEAD (GET for API monitors)",
    },
    "auth_type": {
        "type": "string",
        "enum": ["NONE", "HTTP_BASIC", "DIGEST", "BEARER"],
        "description": "Auth scheme used with http_username and http_password",
    },
    "http_username": {
        "type": "string",
        "description": "Username for the monitored site's HTTP auth",
    },
    "http_password": {
        "type": "string",
        "description": "Password or token for the monitored site's HTTP auth",
    },
    "post_value_type": {
        "type": "string",
        "enum": ["KEY_VALUE", "RAW_JSON"],
        "description": "Format of post_value_data",
    },
    "post_value_data": {
        "type": ["object", "string"],
        "description": "Request body sent with each check; not used with HEAD",
    },
    "custom_http_headers": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Extra request headers as name-value pairs",
    },
    "success_http_response_codes": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Status codes or ranges that count as up, e.g. 2xx; default 2xx and 3xx",
    },
    "check_ssl_errors": {
        "type": "boolean",
        "description": "Treat SSL and domain errors as downtime",
    },
    "ssl_expiration_reminder": {
        "type": "boolean",
        "description": "Send SSL certificate expiry reminders",
    },
    "domain_expiration_reminder": {
        "type": "boolean",
        "description": "Send domain expiry reminders",
    },
    "follow_redirections": {
        "type": "boolean",
        "description": "Follow HTTP redirects",
    },
    "assigned_alert_contacts": _ASSIGNED_ALERT_CONTACTS_PROP,
    "tag_names": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Tag names to set; new names create tags (see get_tags)",
    },
    "maintenance_windows_ids": {
        "type": "array",
        "items": {"type": "integer", "minimum": 1},
        "description": "Maintenance window ids from get_m_windows",
    },
    "region_data": _REGION_DATA_PROP,
    "response_time_threshold": {
        "type": "integer",
        "minimum": 0,
        "maximum": 60000,
        "description": "Alert when response time exceeds this many ms, in every region",
    },
    "group_id": {
        "type": "integer",
        "minimum": 0,
        "description": "Group id from get_monitor_groups; 0 is no group",
    },
    "custom_fields": _CUSTOM_FIELDS_PROP,
    "config": _MONITOR_CONFIG_PROP,
}

_V3_PSP_WRITE_PROPS = {
    "monitor_ids": {
        "type": "array",
        "items": {"type": "integer", "minimum": 0},
        "description": "Monitor ids from get_monitors; [0] alone means every monitor",
    },
    "tag_ids": {
        "type": "array",
        "items": {"type": "integer", "minimum": 1},
        "description": "Tag ids from get_tags whose monitors are shown",
    },
    "auto_add_monitors": {
        "type": "boolean",
        "description": "Add every current and future monitor to the page",
    },
    "password": {
        "type": "string",
        "description": "Password visitors must enter to view the page",
    },
    "custom_domain": {
        "type": "string",
        "description": "Custom domain that serves the page, e.g. status.example.com",
    },
    "hide_url_links": {
        "type": "boolean",
        "description": "Hide the Powered by UptimeRobot footer link",
    },
    "no_index": {
        "type": "boolean",
        "description": "Ask search engines not to index the page",
    },
    "ga_code": {
        "type": "string",
        "description": "Google Analytics code (custom domain pages only)",
    },
    "sort": {
        "type": "string",
        "enum": [
            "FriendlyNameAsc",
            "FriendlyNameDesc",
            "StatusUpDownPaused",
            "StatusDownUpPaused",
        ],
        "description": "Monitor order on the page",
    },
    "status": {
        "type": "string",
        "enum": ["ENABLED", "PAUSED"],
        "description": "ENABLED publishes the page; PAUSED unpublishes it",
    },
    "subscription": {
        "type": "boolean",
        "description": "Let visitors subscribe to announcements by email",
    },
    "share_analytics_consent": {
        "type": "boolean",
        "description": "Share page analytics with UptimeRobot",
    },
    "homepage_link": {
        "type": "string",
        "description": "Where the page logo or title links to, usually your homepage",
    },
    "show_cookie_bar": {
        "type": "boolean",
        "description": "Show a cookie consent bar (custom domain pages only)",
    },
    "use_small_cookie_consent_modal": {
        "type": "boolean",
        "description": "Use the small cookie consent dialog",
    },
    "custom_settings": {
        "type": "object",
        "description": "Look and feel: font, page layout, colors, and feature toggles",
        "properties": {
            "font": {
                "type": "object",
                "properties": {
                    "family": {
                        "type": "string",
                        "description": "Google Fonts family name",
                    }
                },
            },
            "page": {
                "type": "object",
                "properties": {
                    "layout": {
                        "type": "string",
                        "enum": ["LogoOnLeft", "LogoOnCenter"],
                    },
                    "theme": {"type": "string", "enum": ["Light", "Dark"]},
                    "density": {"type": "string", "enum": ["Normal", "Compact"]},
                },
            },
            "colors": {
                "type": "object",
                "description": "Hex colors, e.g. #3bd671",
                "properties": {
                    "main": {"type": "string"},
                    "text": {"type": "string"},
                    "link": {"type": "string"},
                },
            },
            "features": {
                "type": "object",
                "properties": {
                    name: {"type": "boolean"}
                    for name in (
                        "showBars",
                        "showUptimePercentage",
                        "enableFloatingStatus",
                        "showOverallUptime",
                        "showOutageUpdates",
                        "showOutageDetails",
                        "enableDetailsPage",
                        "showMonitorURL",
                        "hidePausedMonitors",
                    )
                },
            },
        },
    },
}

_V3_M_WINDOW_WRITE_PROPS = {
    "interval": {
        "type": "string",
        "enum": ["once", "daily", "weekly", "monthly"],
        "description": "How often the window repeats",
    },
    "date": {
        "type": "string",
        "pattern": "^(19|20)\\d{2}-\\d{2}-\\d{2}$",
        "description": "Start date as YYYY-MM-DD",
    },
    "time": {
        "type": "string",
        "pattern": "^([01]\\d|2[0-3]):[0-5]\\d:[0-5]\\d$",
        "description": "Start time as HH:mm:ss",
    },
    "duration": {
        "type": "integer",
        "minimum": 1,
        "description": "Length of the window in minutes",
    },
    "days": {
        "type": "array",
        "items": {"type": "integer", "minimum": -1, "maximum": 31},
        "description": "Weekdays (1=Mon to 7=Sun) or month days for weekly and monthly windows",
    },
    "monitor_ids": {
        "type": "array",
        "items": {"type": "integer", "minimum": 1},
        "description": "Monitor ids from get_monitors to mute during the window",
    },
}

_INTEGRATION_TYPE_ENUM = [
    "Slack",
    "Telegram",
    "MSTeams",
    "Webhook",
    "Zapier",
    "Pagerduty",
    "GoogleChat",
    "Discord",
    "Splunk",
    "PushBullet",
    "Pushover",
    "Mattermost",
]

_INTEGRATION_WRITE_PROPS = {
    "friendly_name": {
        "type": "string",
        "maxLength": 60,
        "description": "Display name for the integration",
    },
    "enable_notifications_for": {
        "type": "string",
        "enum": ["UpAndDown", "Down", "Up", "None"],
        "description": "Which monitor events send a notification",
    },
    "ssl_expiration_reminder": {
        "type": "boolean",
        "description": "Also send SSL and domain expiry reminders",
    },
    "webhook_url": {
        "type": "string",
        "maxLength": 1500,
        "description": "Incoming webhook URL (Slack, MSTeams, Discord, Mattermost)",
    },
    "custom_value": {
        "type": "string",
        "maxLength": 5000,
        "description": "Extra text added to each message (Slack, Discord, Mattermost)",
    },
    "url_to_notify": {
        "type": "string",
        "maxLength": 1500,
        "description": "URL that receives the alert (Webhook, Splunk)",
    },
    "post_value": {
        "type": "string",
        "description": "Body template the webhook sends (Webhook)",
    },
    "send_as_query_string": {
        "type": "boolean",
        "description": "Send alert fields in the query string (Webhook)",
    },
    "send_as_json": {
        "type": "boolean",
        "description": "Send post_value as a JSON body (Webhook)",
    },
    "send_as_post_parameters": {
        "type": "boolean",
        "description": "Send post_value as form parameters (Webhook)",
    },
    "custom_headers": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Extra request headers as name-value pairs (Webhook)",
    },
    "hook_url": {
        "type": "string",
        "maxLength": 1500,
        "description": "Zapier catch hook URL (Zapier)",
    },
    "integration_key": {
        "type": "string",
        "description": "PagerDuty service integration key (Pagerduty)",
    },
    "location": {
        "type": "string",
        "enum": ["us", "eu"],
        "description": "PagerDuty service region (Pagerduty)",
    },
    "auto_resolve": {
        "type": "boolean",
        "description": "Resolve the PagerDuty incident when the monitor is up (Pagerduty)",
    },
    "room_url": {
        "type": "string",
        "description": "Google Chat room webhook URL (GoogleChat)",
    },
    "custom_message": {
        "type": "string",
        "description": "Extra text added to each message (GoogleChat)",
    },
    "access_token": {
        "type": "string",
        "description": "Pushbullet access token from Pushbullet settings (PushBullet)",
    },
    "user_key": {
        "type": "string",
        "description": "Pushover user key from the Pushover dashboard (Pushover)",
    },
    "priority": {
        "type": "string",
        "enum": ["Lowest", "Low", "Normal", "High", "Emergency"],
        "description": "Pushover message priority (Pushover)",
    },
}


_READ_SCOPE = {
    "scope": "read",
    "label": (
        "Read monitors, stats, incidents, alert contacts, integrations, "
        "maintenance windows, status pages"
    ),
    "capabilities": [
        "uptimerobot.get_account_details",
        "uptimerobot.get_user",
        "uptimerobot.get_monitors",
        "uptimerobot.get_monitor",
        "uptimerobot.get_monitors_v3",
        "uptimerobot.get_uptime_stats",
        "uptimerobot.get_monitor_uptime_stats",
        "uptimerobot.get_monitor_response_times",
        "uptimerobot.get_monitor_response_times_by_region",
        "uptimerobot.get_dependency_status",
        "uptimerobot.get_dependency_incidents",
        "uptimerobot.get_storm_protection",
        "uptimerobot.get_monitor_groups",
        "uptimerobot.get_monitor_group",
        "uptimerobot.get_tags",
        "uptimerobot.get_incidents",
        "uptimerobot.get_incident",
        "uptimerobot.get_incident_comments",
        "uptimerobot.get_incident_activity_log",
        "uptimerobot.get_incident_alerts",
        "uptimerobot.get_alert_contacts",
        "uptimerobot.get_alert_contact",
        "uptimerobot.get_all_alert_contacts",
        "uptimerobot.get_integrations",
        "uptimerobot.get_integration",
        "uptimerobot.get_m_windows",
        "uptimerobot.get_m_window",
        "uptimerobot.get_psps",
        "uptimerobot.get_psp",
        "uptimerobot.get_announcements",
        "uptimerobot.get_announcement",
    ],
    "default": True,
}

_WRITE_MONITORS_SCOPE = {
    "scope": "write_monitors",
    "label": (
        "Create, edit, pause, reset, and delete monitors, monitor groups, "
        "tags, and storm protection"
    ),
    "capabilities": [
        "uptimerobot.new_monitor",
        "uptimerobot.edit_monitor",
        "uptimerobot.new_monitor_v3",
        "uptimerobot.edit_monitor_v3",
        "uptimerobot.reset_monitor",
        "uptimerobot.delete_monitor",
        "uptimerobot.pause_monitor",
        "uptimerobot.start_monitor",
        "uptimerobot.bulk_pause_monitors",
        "uptimerobot.bulk_start_monitors",
        "uptimerobot.bulk_edit_monitors",
        "uptimerobot.edit_storm_protection",
        "uptimerobot.new_monitor_group",
        "uptimerobot.edit_monitor_group",
        "uptimerobot.delete_monitor_group",
        "uptimerobot.delete_tag",
    ],
    "default": False,
}

_WRITE_ALERTS_SCOPE = {
    "scope": "write_alerts",
    "label": (
        "Create, edit, and delete alert contacts, integrations, and maintenance windows"
    ),
    "capabilities": [
        "uptimerobot.new_alert_contact",
        "uptimerobot.edit_alert_contact",
        "uptimerobot.edit_alert_contact_v3",
        "uptimerobot.delete_alert_contact",
        "uptimerobot.new_integration",
        "uptimerobot.edit_integration",
        "uptimerobot.delete_integration",
        "uptimerobot.new_m_window",
        "uptimerobot.edit_m_window",
        "uptimerobot.new_m_window_v3",
        "uptimerobot.edit_m_window_v3",
        "uptimerobot.delete_m_window",
    ],
    "default": False,
}

_WRITE_STATUS_PAGES_SCOPE = {
    "scope": "write_status_pages",
    "label": "Create, edit, and delete public status pages and announcements",
    "capabilities": [
        "uptimerobot.new_psp",
        "uptimerobot.edit_psp",
        "uptimerobot.new_psp_v3",
        "uptimerobot.edit_psp_v3",
        "uptimerobot.delete_psp",
        "uptimerobot.new_announcement",
        "uptimerobot.edit_announcement",
        "uptimerobot.delete_announcement",
        "uptimerobot.pin_announcement",
        "uptimerobot.unpin_announcement",
    ],
    "default": False,
}

_WRITE_INCIDENTS_SCOPE = {
    "scope": "write_incidents",
    "label": "Add, edit, and delete incident comments",
    "capabilities": [
        "uptimerobot.new_incident_comment",
        "uptimerobot.edit_incident_comment",
        "uptimerobot.delete_incident_comment",
    ],
    "default": False,
}


CAPABILITIES = [
    # --- Account --------------------------------------------------------
    {
        "capability_id": "uptimerobot.get_account_details",
        "provider": "uptimerobot",
        "description": (
            "Get account info (plan, monitor counts, payment status). Used for verify."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": [
            _READ_SCOPE,
            _WRITE_MONITORS_SCOPE,
            _WRITE_ALERTS_SCOPE,
            _WRITE_STATUS_PAGES_SCOPE,
            _WRITE_INCIDENTS_SCOPE,
        ],
    },
    # --- Monitors -------------------------------------------------------
    {
        "capability_id": "uptimerobot.get_monitors",
        "provider": "uptimerobot",
        "description": "List monitors. Resolver source for monitor_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "monitors": {
                    "type": "string",
                    "description": "Comma-separated monitor ids to filter",
                },
                "types": {
                    "type": "string",
                    "description": (
                        "Comma-separated type ids: 1=HTTP, 2=keyword, "
                        "3=ping, 4=port, 5=heartbeat"
                    ),
                },
                "statuses": {
                    "type": "string",
                    "description": (
                        "Comma-separated statuses: 0=paused, 1=not checked, "
                        "2=up, 8=seems down, 9=down"
                    ),
                },
                "search": {
                    "type": "string",
                    "description": "Substring search on friendly_name/url",
                },
                "logs": {"type": "integer", "enum": [0, 1], "default": 0},
                "logs_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 10,
                },
                "response_times": {
                    "type": "integer",
                    "enum": [0, 1],
                    "default": 0,
                },
                "response_times_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                },
                "alert_contacts": {
                    "type": "integer",
                    "enum": [0, 1],
                    "default": 0,
                },
                **_GET_MONITORS_EXTRA_PROPS,
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_monitor",
        "provider": "uptimerobot",
        "description": (
            "Create a monitor. Heartbeat (type=5) monitors require the "
            "workload to hit the returned ping URL periodically; UptimeRobot "
            "marks them down if no ping arrives within `interval`."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["friendly_name", "url", "type"],
            "properties": {
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                },
                "url": {"type": "string", "format": "uri"},
                "type": {
                    "type": "integer",
                    "enum": [1, 2, 3, 4, 5],
                    "description": ("1=HTTP, 2=keyword, 3=ping, 4=port, 5=heartbeat"),
                },
                "sub_type": {
                    "type": "integer",
                    "enum": [1, 2, 3, 4, 5, 6, 99],
                    "description": (
                        "Port: 1=HTTP/80, 2=HTTPS/443, 3=FTP/21, 4=SMTP/25, "
                        "5=POP3/110, 6=IMAP/143, 99=custom"
                    ),
                },
                "port": {
                    "type": "integer",
                    "description": "Custom port (when sub_type=99)",
                },
                "keyword_type": {
                    "type": "integer",
                    "enum": [1, 2],
                    "description": "Keyword: 1=exists, 2=not exists",
                },
                "keyword_value": {"type": "string"},
                "interval": {
                    "type": "integer",
                    "minimum": 60,
                    "maximum": 86400,
                    "default": 300,
                    "description": "Check interval in seconds",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 60,
                    "default": 30,
                },
                "http_username": {"type": "string"},
                "http_password": {"type": "string"},
                "alert_contacts": {
                    "type": "string",
                    "description": (
                        "Pipe-separated id_threshold_recurrence triples "
                        "(e.g. '12345_0_0|67890_1_5')"
                    ),
                },
                "mwindows": {
                    "type": "string",
                    "description": "Comma-separated maintenance window ids",
                },
                "custom_http_headers": {
                    "type": "object",
                    "description": "Header name → value",
                },
                "custom_http_statuses": {
                    "type": "string",
                    "description": (
                        "Pipe-separated status_alarmAction pairs (e.g. '404_1|500_0')"
                    ),
                },
                **_MONITOR_WRITE_EXTRA_PROPS,
                "ignore_ssl_errors": {
                    "type": "integer",
                    "enum": [0, 1],
                    "default": 0,
                },
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.edit_monitor",
        "provider": "uptimerobot",
        "description": (
            "Edit a monitor (any subset of new_monitor fields, plus "
            "pause/resume via status)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _MONITOR_ID_PROP,
                "friendly_name": {"type": "string"},
                "url": {"type": "string", "format": "uri"},
                "interval": {
                    "type": "integer",
                    "minimum": 60,
                    "maximum": 86400,
                },
                "timeout": {"type": "integer", "minimum": 1, "maximum": 60},
                "status": {
                    "type": "integer",
                    "enum": [0, 1],
                    "description": "0=pause, 1=resume",
                },
                "alert_contacts": {"type": "string"},
                "custom_http_headers": {"type": "object"},
                **_EDIT_MONITOR_EXTRA_PROPS,
                "ignore_ssl_errors": {"type": "integer", "enum": [0, 1]},
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.delete_monitor",
        "provider": "uptimerobot",
        "description": "Delete a monitor.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _MONITOR_ID_PROP,
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.reset_monitor",
        "provider": "uptimerobot",
        "description": "Reset a monitor's stats and logs. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _MONITOR_ID_PROP,
            },
        },
        "required_scopes": ["write_monitors"],
    },
    # --- Alert contacts -------------------------------------------------
    {
        "capability_id": "uptimerobot.get_alert_contacts",
        "provider": "uptimerobot",
        "description": "Email / SMS / webhook / Slack alert contacts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_contacts": {
                    "type": "string",
                    "description": "Comma-separated ids to filter",
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_alert_contact",
        "provider": "uptimerobot",
        "description": "Create an alert contact.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["type", "value", "friendly_name"],
            "properties": {
                "type": {
                    "type": "integer",
                    "enum": [2, 3, 5, 6, 7, 8, 9, 10, 11, 14, 15, 20],
                    "description": (
                        "2=email, 3=SMS, 5=Twitter DM, 6=Boxcar, 7=webhook, "
                        "8=Pushbullet, 9=Zapier, 10=Pushover, 11=HipChat, "
                        "14=Slack, 15=Discord, 20=Microsoft Teams"
                    ),
                },
                "value": {
                    "type": "string",
                    "description": (
                        "Address/URL/token for the contact "
                        "(e.g. email address, webhook URL)"
                    ),
                },
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    {
        "capability_id": "uptimerobot.delete_alert_contact",
        "provider": "uptimerobot",
        "description": "Delete an alert contact.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _ALERT_CONTACT_ID_PROP,
            },
        },
        "required_scopes": ["write_alerts"],
    },
    # --- Maintenance windows --------------------------------------------
    {
        "capability_id": "uptimerobot.get_m_windows",
        "provider": "uptimerobot",
        "description": "Maintenance windows (scheduled mute periods).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "mwindows": {
                    "type": "string",
                    "description": "Comma-separated ids",
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_m_window",
        "provider": "uptimerobot",
        "description": "Schedule a maintenance window.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["friendly_name", "type", "start_time", "duration"],
            "properties": {
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                },
                "type": {
                    "type": "integer",
                    "enum": [1, 2, 3, 4],
                    "description": "1=once, 2=daily, 3=weekly, 4=monthly",
                },
                "value": {
                    "type": "string",
                    "description": (
                        "Days bitmap for weekly (1-7 comma-separated) or "
                        "day-of-month for monthly. Required for type 3/4; "
                        "ignored for type 1 or 2."
                    ),
                },
                "start_time": {
                    "type": "integer",
                    "description": (
                        "For type=1: epoch seconds. For 2/3/4: HHMM time of day."
                    ),
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Duration in minutes",
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    {
        "capability_id": "uptimerobot.edit_m_window",
        "provider": "uptimerobot",
        "description": "Modify a maintenance window.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _M_WINDOW_ID_PROP,
                "friendly_name": {"type": "string"},
                "value": {"type": "string"},
                "start_time": {"type": "integer"},
                "duration": {"type": "integer", "minimum": 1},
                "status": {
                    "type": "integer",
                    "enum": [0, 1],
                    "description": "0=paused, 1=active",
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    {
        "capability_id": "uptimerobot.delete_m_window",
        "provider": "uptimerobot",
        "description": "Delete a maintenance window.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _M_WINDOW_ID_PROP,
            },
        },
        "required_scopes": ["write_alerts"],
    },
    # --- Public Status Pages -------------------------------------------
    {
        "capability_id": "uptimerobot.get_psps",
        "provider": "uptimerobot",
        "description": "List public status pages.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "psps": {
                    "type": "string",
                    "description": "Comma-separated psp ids",
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_psp",
        "provider": "uptimerobot",
        "description": "Create a public status page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["type", "friendly_name", "monitors"],
            "properties": {
                "type": {
                    "type": "integer",
                    "enum": [1],
                    "description": "1=status page (only supported type)",
                },
                "friendly_name": {"type": "string"},
                "monitors": {
                    "type": "string",
                    "description": ("Comma-separated monitor ids or '0' for all"),
                },
                "custom_domain": {"type": "string"},
                "password": {
                    "type": "string",
                    "description": "Optional access password",
                },
                "sort": {
                    "type": "integer",
                    "enum": [1, 2, 3, 4],
                    "description": ("1=a-z, 2=z-a, 3=up-down-paused, 4=down-up-paused"),
                },
                "hide_url_links": {
                    "type": "integer",
                    "enum": [0, 1],
                    "default": 0,
                },
                "status": {
                    "type": "integer",
                    "enum": [0, 1],
                    "default": 1,
                    "description": "0=paused, 1=active",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    {
        "capability_id": "uptimerobot.delete_psp",
        "provider": "uptimerobot",
        "description": "Delete a public status page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _PSP_ID_PROP,
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    # --- Account (v3) ---------------------------------------------------
    {
        "capability_id": "uptimerobot.get_user",
        "provider": "uptimerobot",
        "description": "Get the current user's plan, limits, monitor counts, and SMS credits.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    # --- Monitors (v3) --------------------------------------------------
    {
        "capability_id": "uptimerobot.get_monitor",
        "provider": "uptimerobot",
        "description": (
            "Get one monitor's full config, tags, alert contacts, and last incident."
        ),
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Monitor id from get_monitors",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.pause_monitor",
        "provider": "uptimerobot",
        "description": "Pause one monitor so it stops being checked.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Monitor id from get_monitors",
                },
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.start_monitor",
        "provider": "uptimerobot",
        "description": "Resume checks on a paused monitor.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Monitor id from get_monitors",
                },
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.bulk_pause_monitors",
        "provider": "uptimerobot",
        "description": (
            "Pause every monitor in a group and/or with a tag. Returns per-monitor results."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Group id from get_monitor_groups; 0 is ungrouped monitors",
                },
                "tag_id": {**_TAG_ID_PROP, "description": "Tag id from get_tags"},
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.bulk_start_monitors",
        "provider": "uptimerobot",
        "description": (
            "Resume every monitor in a group and/or with a tag. Returns per-monitor results."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Group id from get_monitor_groups; 0 is ungrouped monitors",
                },
                "tag_id": {**_TAG_ID_PROP, "description": "Tag id from get_tags"},
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.bulk_edit_monitors",
        "provider": "uptimerobot",
        "description": (
            "Change check settings on every monitor in a group and/or with a tag."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Group id from get_monitor_groups; 0 is ungrouped monitors",
                },
                "tag_id": {**_TAG_ID_PROP, "description": "Tag id from get_tags"},
                "interval": {
                    "type": "integer",
                    "minimum": 15,
                    "description": "Check interval in seconds",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 60,
                    "description": "Request timeout in seconds",
                },
                "grace_period": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 86400,
                    "description": "Seconds to wait before alerting (heartbeat monitors)",
                },
                "check_ssl_errors": {
                    "type": "boolean",
                    "description": "Treat SSL errors as downtime",
                },
                "domain_expiration_reminder": {
                    "type": "boolean",
                    "description": "Send domain expiry reminders",
                },
                "ssl_expiration_reminder": {
                    "type": "boolean",
                    "description": "Send SSL certificate expiry reminders",
                },
                "response_time_threshold": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 60000,
                    "description": "Alert when response time exceeds this many milliseconds",
                },
                "region_data": _REGION_DATA_PROP,
                "custom_fields": _CUSTOM_FIELDS_PROP,
            },
        },
        "required_scopes": ["write_monitors"],
    },
    # --- Monitor stats and dependencies ---------------------------------
    {
        "capability_id": "uptimerobot.get_uptime_stats",
        "provider": "uptimerobot",
        "description": (
            "Account-wide uptime, incident count, and MTBF for a time frame."
        ),
        "parameter_schema": {
            "type": "object",
            "required": ["time_frame"],
            "properties": {
                "time_frame": {
                    "type": "string",
                    "enum": [
                        "DAY",
                        "WEEK",
                        "MONTH",
                        "DAYS_30",
                        "YEAR",
                        "ALL",
                        "CUSTOM",
                    ],
                    "description": "Period to report on; CUSTOM needs start and end",
                },
                "start": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Unix seconds to start from (time_frame CUSTOM only)",
                },
                "end": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Unix seconds to end at, after start (time_frame CUSTOM only)",
                },
                "log_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Max log entries to return (1 to 500, default 50)",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_monitor_uptime_stats",
        "provider": "uptimerobot",
        "description": "Uptime ratio, downtime, incident count, and MTBF for one monitor.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Monitor id from get_monitors",
                },
                "from": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 start; defaults to 24 hours ago",
                },
                "to": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 end; defaults to now",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_monitor_response_times",
        "provider": "uptimerobot",
        "description": "Response time min, max, and average for one monitor.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Monitor id from get_monitors",
                },
                "from": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 start; defaults to 24 hours ago",
                },
                "to": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 end; defaults to now",
                },
                "include_time_series": {
                    "type": "boolean",
                    "description": "Include individual data points (default false)",
                },
                "region": {
                    "type": "string",
                    "enum": ["na", "eu", "as", "oc", "all"],
                    "description": "Only report checks from this region",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_monitor_response_times_by_region",
        "provider": "uptimerobot",
        "description": "Response time stats for one monitor, split by check region.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Monitor id from get_monitors",
                },
                "from": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 start; defaults to 24 hours ago",
                },
                "to": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 end; defaults to now",
                },
                "include_time_series": {
                    "type": "boolean",
                    "description": "Include individual data points (default false)",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_dependency_status",
        "provider": "uptimerobot",
        "description": "Current state of a dependency (third-party service) monitor.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Dependency monitor id from get_monitors",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_dependency_incidents",
        "provider": "uptimerobot",
        "description": "Incident history reported by a dependency monitor's provider.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Dependency monitor id from get_monitors",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # --- Storm protection -----------------------------------------------
    {
        "capability_id": "uptimerobot.get_storm_protection",
        "provider": "uptimerobot",
        "description": "Get alert grouping (storm protection) settings.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.edit_storm_protection",
        "provider": "uptimerobot",
        "description": "Change alert grouping (storm protection) settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "is_enabled": {
                    "type": "boolean",
                    "description": "Turn storm protection on or off",
                },
                "threshold_type": {
                    "type": "string",
                    "enum": ["count", "percentage"],
                    "description": "Measure the threshold as a monitor count or a percentage",
                },
                "threshold_value": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000000,
                    "description": "Down monitors that trigger grouping; count >= 2, percent <= 100",
                },
                "window_minutes": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 15,
                    "description": "Rolling window in minutes (1 to 15)",
                },
                "group_pooling": {
                    "type": "boolean",
                    "description": "Pool suppressed alerts into one grouped notification",
                },
            },
        },
        "required_scopes": ["write_monitors"],
    },
    # --- Monitor groups -------------------------------------------------
    {
        "capability_id": "uptimerobot.get_monitor_groups",
        "provider": "uptimerobot",
        "description": "List monitor groups. Resolver source for monitor group ids.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(200),
                "cursor": _CURSOR_PROP,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_monitor_group",
        "provider": "uptimerobot",
        "description": "Get one monitor group.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_GROUP_ID_PROP,
                    "description": "Group id from get_monitor_groups",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_monitor_group",
        "provider": "uptimerobot",
        "description": "Create a monitor group, optionally moving monitors into it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Display name for the group",
                },
                "monitor_ids": {
                    "type": "array",
                    "items": {"type": "integer", "minimum": 1},
                    "description": "Monitor ids from get_monitors to move into the group",
                },
                "group_ids": {
                    "type": "array",
                    "items": {"type": "integer", "minimum": 0},
                    "description": "Group ids from get_monitor_groups whose monitors move here",
                },
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.edit_monitor_group",
        "provider": "uptimerobot",
        "description": "Rename a monitor group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id", "name"],
            "properties": {
                "id": {
                    **_MONITOR_GROUP_ID_PROP,
                    "description": "Group id from get_monitor_groups",
                },
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "New display name for the group",
                },
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.delete_monitor_group",
        "provider": "uptimerobot",
        "description": (
            "Delete a monitor group. Its monitors move to another group or the default."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_GROUP_ID_PROP,
                    "description": "Group id from get_monitor_groups",
                },
                "monitors_new_group_id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Group id from get_monitor_groups to move monitors to",
                },
            },
        },
        "required_scopes": ["write_monitors"],
    },
    # --- Tags -----------------------------------------------------------
    {
        "capability_id": "uptimerobot.get_tags",
        "provider": "uptimerobot",
        "description": "List monitor tags. Resolver source for tag ids.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(200),
                "cursor": _CURSOR_PROP,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.delete_tag",
        "provider": "uptimerobot",
        "description": "Delete a tag and remove it from every monitor.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {**_TAG_ID_PROP, "description": "Tag id from get_tags"},
            },
        },
        "required_scopes": ["write_monitors"],
    },
    # --- Incidents ------------------------------------------------------
    {
        "capability_id": "uptimerobot.get_incidents",
        "provider": "uptimerobot",
        "description": "List incidents, newest first. Resolver source for incident ids.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": _CURSOR_PROP,
                "monitor_id": {
                    **_MONITOR_ID_PROP,
                    "description": "Only incidents for this monitor id from get_monitors",
                },
                "monitor_name": {
                    "type": "string",
                    "description": "Only incidents whose monitor name contains this text",
                },
                "started_after": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 time; only incidents that started after it",
                },
                "started_before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 time; only incidents that started before it",
                },
                "status": {
                    "type": "string",
                    "enum": ["open"],
                    "description": "open returns only ongoing incidents, ignoring dates",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_incident",
        "provider": "uptimerobot",
        "description": "Get one incident with its root cause details.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {"id": _INCIDENT_ID_PROP},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_incident_comments",
        "provider": "uptimerobot",
        "description": "List comments on an incident.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _INCIDENT_ID_PROP,
                "cursor": _CURSOR_PROP,
                "limit": _limit_prop(100),
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_incident_comment",
        "provider": "uptimerobot",
        "description": "Add a comment to an incident, optionally shown on status pages.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id", "content"],
            "properties": {
                "id": _INCIDENT_ID_PROP,
                "content": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 10000,
                    "description": "Comment text",
                },
                "publish_on_status_page": {
                    "type": "boolean",
                    "description": "Show the comment on public status pages (default false)",
                },
            },
        },
        "required_scopes": ["write_incidents"],
    },
    {
        "capability_id": "uptimerobot.edit_incident_comment",
        "provider": "uptimerobot",
        "description": "Replace the text of an incident comment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id", "comment_id", "content"],
            "properties": {
                "id": _INCIDENT_ID_PROP,
                "comment_id": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Comment id from get_incident_comments",
                },
                "content": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 10000,
                    "description": "New comment text",
                },
                "publish_on_status_page": {
                    "type": "boolean",
                    "description": "Show the comment on public status pages (default false)",
                },
            },
        },
        "required_scopes": ["write_incidents"],
    },
    {
        "capability_id": "uptimerobot.delete_incident_comment",
        "provider": "uptimerobot",
        "description": "Delete an incident comment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id", "comment_id"],
            "properties": {
                "id": _INCIDENT_ID_PROP,
                "comment_id": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Comment id from get_incident_comments",
                },
            },
        },
        "required_scopes": ["write_incidents"],
    },
    {
        "capability_id": "uptimerobot.get_incident_activity_log",
        "provider": "uptimerobot",
        "description": "Timeline of status changes, comments, and notifications for an incident.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _INCIDENT_ID_PROP,
                "cursor": _CURSOR_PROP,
                "limit": _limit_prop(200),
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_incident_alerts",
        "provider": "uptimerobot",
        "description": "Alerts sent for an incident, with recipient and delivery status.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": _INCIDENT_ID_PROP,
                "cursor": _CURSOR_PROP,
                "limit": _limit_prop(200),
            },
        },
        "required_scopes": ["read"],
    },
    # --- Alert contacts (v2 edit, v3 reads) -----------------------------
    {
        "capability_id": "uptimerobot.get_alert_contact",
        "provider": "uptimerobot",
        "description": "Get one personal alert contact's full settings.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_ALERT_CONTACT_ID_PROP,
                    "description": "Alert contact id from get_alert_contacts",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_all_alert_contacts",
        "provider": "uptimerobot",
        "description": (
            "List personal, notify-only, and organization members' alert contacts."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.edit_alert_contact",
        "provider": "uptimerobot",
        "description": "Rename an alert contact or change a webhook contact's URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_ALERT_CONTACT_ID_PROP,
                    "description": "Alert contact id from get_alert_contacts",
                },
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "description": "New display name",
                },
                "value": {
                    "type": "string",
                    "description": "New URL; only webhook contacts accept a change",
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    # --- Integrations ---------------------------------------------------
    {
        "capability_id": "uptimerobot.get_integrations",
        "provider": "uptimerobot",
        "description": (
            "List team integrations (Slack, Teams, webhooks, PagerDuty and more)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(200),
                "cursor": _CURSOR_PROP,
                "include_org_members": {
                    "type": "boolean",
                    "description": "Also list org members' personal contacts (org owners only)",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_integration",
        "provider": "uptimerobot",
        "description": "Get one integration's settings.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_INTEGRATION_ID_PROP,
                    "description": "Integration id from get_integrations",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.delete_integration",
        "provider": "uptimerobot",
        "description": "Delete an integration. Monitors stop alerting through it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_INTEGRATION_ID_PROP,
                    "description": "Integration id from get_integrations",
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    # --- Maintenance windows (v3 read) ----------------------------------
    {
        "capability_id": "uptimerobot.get_m_window",
        "provider": "uptimerobot",
        "description": "Get one maintenance window with its schedule and monitor ids.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_M_WINDOW_ID_PROP,
                    "description": "Maintenance window id from get_m_windows",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # --- Public status pages (v2 edit, v3 read) -------------------------
    {
        "capability_id": "uptimerobot.get_psp",
        "provider": "uptimerobot",
        "description": "Get one public status page with its settings and monitor ids.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {**_PSP_ID_PROP, "description": "Status page id from get_psps"},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.edit_psp",
        "provider": "uptimerobot",
        "description": "Edit a public status page. Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {**_PSP_ID_PROP, "description": "Status page id from get_psps"},
                "type": {
                    "type": "integer",
                    "enum": [1],
                    "description": "1=status page (only supported type)",
                },
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "New display name",
                },
                "monitors": {
                    "type": "string",
                    "description": "Dash-separated monitor ids from get_monitors, or 0 for all",
                },
                "custom_domain": {
                    "type": "string",
                    "description": "Custom domain to serve the page on",
                },
                "password": {
                    "type": "string",
                    "description": "Access password; empty string removes it",
                },
                "sort": {
                    "type": "integer",
                    "enum": [1, 2, 3, 4],
                    "description": "1=a-z, 2=z-a, 3=up-down-paused, 4=down-up-paused",
                },
                "hide_url_links": {
                    "type": "integer",
                    "enum": [0, 1],
                    "description": "1 hides the UptimeRobot footer links (Pro plan)",
                },
                "status": {
                    "type": "integer",
                    "enum": [0, 1],
                    "description": "0=paused, 1=active",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    # --- Status page announcements --------------------------------------
    {
        "capability_id": "uptimerobot.get_announcements",
        "provider": "uptimerobot",
        "description": "List announcements on a public status page.",
        "parameter_schema": {
            "type": "object",
            "required": ["psp_id"],
            "properties": {
                "psp_id": {
                    **_PSP_ID_PROP,
                    "description": "Status page id from get_psps",
                },
                "status": {
                    "type": "string",
                    "enum": ["OFFLINE", "PENDING", "PUBLISHED", "ARCHIVED"],
                    "description": "Only announcements with this status",
                },
                "limit": _limit_prop(200),
                "cursor": _CURSOR_PROP,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.get_announcement",
        "provider": "uptimerobot",
        "description": "Get one status page announcement.",
        "parameter_schema": {
            "type": "object",
            "required": ["psp_id", "id"],
            "properties": {
                "psp_id": {
                    **_PSP_ID_PROP,
                    "description": "Status page id from get_psps",
                },
                "id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Announcement id from get_announcements",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_announcement",
        "provider": "uptimerobot",
        "description": (
            "Post an announcement on a status page. Published ones email subscribers."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["psp_id", "title", "content"],
            "properties": {
                "psp_id": {
                    **_PSP_ID_PROP,
                    "description": "Status page id from get_psps",
                },
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Announcement headline",
                },
                "content": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 2000,
                    "description": "Announcement body text",
                },
                "status": {
                    "type": "string",
                    "enum": ["Offline", "Pending", "Published", "Archived"],
                    "description": "Offline is a draft, Pending is scheduled, Published is live",
                },
                "type": {
                    "type": "string",
                    "enum": ["Info", "Maintenance", "Issue"],
                    "description": "Kind of announcement",
                },
                "start_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 time the announcement starts",
                },
                "end_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 time the announcement ends",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    {
        "capability_id": "uptimerobot.edit_announcement",
        "provider": "uptimerobot",
        "description": "Edit a status page announcement. Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["psp_id", "id"],
            "properties": {
                "psp_id": {
                    **_PSP_ID_PROP,
                    "description": "Status page id from get_psps",
                },
                "id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Announcement id from get_announcements",
                },
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "New headline",
                },
                "content": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 2000,
                    "description": "New body text",
                },
                "status": {
                    "type": "string",
                    "enum": ["Offline", "Pending", "Published", "Archived"],
                    "description": "Offline is a draft, Pending is scheduled, Published is live",
                },
                "type": {
                    "type": "string",
                    "enum": ["Info", "Maintenance", "Issue"],
                    "description": "Kind of announcement",
                },
                "start_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 time the announcement starts",
                },
                "end_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 time the announcement ends",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    {
        "capability_id": "uptimerobot.delete_announcement",
        "provider": "uptimerobot",
        "description": "Delete a status page announcement.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["psp_id", "id"],
            "properties": {
                "psp_id": {
                    **_PSP_ID_PROP,
                    "description": "Status page id from get_psps",
                },
                "id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Announcement id from get_announcements",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    {
        "capability_id": "uptimerobot.pin_announcement",
        "provider": "uptimerobot",
        "description": "Pin an announcement to the top of its status page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["psp_id", "id"],
            "properties": {
                "psp_id": {
                    **_PSP_ID_PROP,
                    "description": "Status page id from get_psps",
                },
                "id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Announcement id from get_announcements",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    {
        "capability_id": "uptimerobot.unpin_announcement",
        "provider": "uptimerobot",
        "description": "Unpin an announcement from its status page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["psp_id", "id"],
            "properties": {
                "psp_id": {
                    **_PSP_ID_PROP,
                    "description": "Status page id from get_psps",
                },
                "id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Announcement id from get_announcements",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    # --- Monitors (v3 list, create, update) -----------------------------
    {
        "capability_id": "uptimerobot.get_monitors_v3",
        "provider": "uptimerobot",
        "description": (
            "Search monitors by name, URL, status, tag, group, or custom field (v3 shape)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Part of the monitor name, case-insensitive",
                },
                "url": {
                    "type": "string",
                    "description": "Part of the monitor URL, case-insensitive",
                },
                "status": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["PAUSED", "STARTED", "UP", "LOOKS_DOWN", "DOWN"],
                    },
                    "description": "Statuses to match; any one matches",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag names from get_tags; any one matches",
                },
                "group_id": {
                    **_MONITOR_GROUP_ID_PROP,
                    "description": "Group id from get_monitor_groups",
                },
                "custom_field": {
                    "type": "array",
                    "items": {"type": "string", "pattern": "^[^:]+:.*$"},
                    "description": "key:value custom field filters; all must match",
                },
                "limit": _limit_prop(200),
                "cursor": _CURSOR_PROP,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "uptimerobot.new_monitor_v3",
        "provider": "uptimerobot",
        "description": (
            "Create a monitor of any type, including DNS, API, UDP, visual, and "
            "dependency."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["friendly_name", "type", "interval"],
            "properties": {
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 250,
                    "description": "Display name for the monitor",
                },
                "type": {
                    "type": "string",
                    "enum": _V3_MONITOR_TYPES,
                    "description": "Monitor type; decides which other fields are required",
                },
                "interval": {
                    "type": "integer",
                    "minimum": 30,
                    "description": "Check interval in seconds",
                },
                "keyword_case_type": {
                    "type": "string",
                    "enum": ["CaseSensitive", "CaseInsensitive"],
                    "description": "Whether the keyword match is case sensitive",
                },
                **_V3_MONITOR_WRITE_PROPS,
            },
        },
        "required_scopes": ["write_monitors"],
    },
    {
        "capability_id": "uptimerobot.edit_monitor_v3",
        "provider": "uptimerobot",
        "description": (
            "Edit any monitor field, including tags, regions, and type config. "
            "Only the fields you pass change."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_MONITOR_ID_PROP,
                    "description": "Monitor id from get_monitors",
                },
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 250,
                    "description": "New display name",
                },
                "type": {
                    "type": "string",
                    "enum": _V3_MONITOR_TYPES,
                    "description": "New monitor type",
                },
                "interval": {
                    "type": "integer",
                    "minimum": 15,
                    "maximum": 2678400,
                    "description": "Check interval in seconds",
                },
                "keyword_case_type": {
                    "type": "integer",
                    "enum": [0, 1],
                    "description": "Keyword case rule as 0 or 1; match the value from get_monitor",
                },
                "port_alert_condition": {
                    "type": "string",
                    "enum": ["CLOSED", "OPEN"],
                    "description": "Alert when the port is closed or open (port monitors)",
                },
                **_V3_MONITOR_WRITE_PROPS,
            },
        },
        "required_scopes": ["write_monitors"],
    },
    # --- Alert contacts (v3 update) -------------------------------------
    {
        "capability_id": "uptimerobot.edit_alert_contact_v3",
        "provider": "uptimerobot",
        "description": (
            "Pause or activate a personal alert contact, or change its name, "
            "events, and SSL reminders."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_ALERT_CONTACT_ID_PROP,
                    "description": "Alert contact id from get_alert_contacts",
                },
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "description": "New display name",
                },
                "enable_notifications_for": {
                    "type": "integer",
                    "enum": [0, 1, 2, 3],
                    "description": "Event code 0 to 3; match the value shown by get_alert_contact",
                },
                "ssl_expiration_reminder": {
                    "type": "boolean",
                    "description": "Send SSL certificate expiry reminders",
                },
                "is_active": {
                    "type": "boolean",
                    "description": "False pauses the contact; true reactivates it",
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    # --- Integrations (create, update) ----------------------------------
    {
        "capability_id": "uptimerobot.new_integration",
        "provider": "uptimerobot",
        "description": (
            "Connect a team integration such as Slack, Teams, webhook, PagerDuty, "
            "or Discord."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["type"],
            "properties": {
                "type": {
                    "type": "string",
                    "enum": _INTEGRATION_TYPE_ENUM,
                    "description": "Integration type; fields marked with other types are ignored",
                },
                **_INTEGRATION_WRITE_PROPS,
            },
        },
        "required_scopes": ["write_alerts"],
    },
    {
        "capability_id": "uptimerobot.edit_integration",
        "provider": "uptimerobot",
        "description": "Edit an integration. Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id", "type"],
            "properties": {
                "id": {
                    **_INTEGRATION_ID_PROP,
                    "description": "Integration id from get_integrations",
                },
                "type": {
                    "type": "string",
                    "enum": _INTEGRATION_TYPE_ENUM,
                    "description": "The integration's current type from get_integration",
                },
                **_INTEGRATION_WRITE_PROPS,
            },
        },
        "required_scopes": ["write_alerts"],
    },
    # --- Maintenance windows (v3 create, update) ------------------------
    {
        "capability_id": "uptimerobot.new_m_window_v3",
        "provider": "uptimerobot",
        "description": (
            "Schedule a maintenance window and choose which monitors it mutes."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "interval", "date", "time", "duration"],
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 3,
                    "description": "Display name for the window",
                },
                **_V3_M_WINDOW_WRITE_PROPS,
                "auto_add_monitors": {
                    "type": "boolean",
                    "description": "Mute every monitor, including ones added later",
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    {
        "capability_id": "uptimerobot.edit_m_window_v3",
        "provider": "uptimerobot",
        "description": (
            "Edit a maintenance window's schedule, monitors, or paused state. "
            "Only the fields you pass change."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    **_M_WINDOW_ID_PROP,
                    "description": "Maintenance window id from get_m_windows",
                },
                "name": {
                    "type": "string",
                    "minLength": 3,
                    "description": "New display name",
                },
                **_V3_M_WINDOW_WRITE_PROPS,
                "status": {
                    "type": "string",
                    "enum": ["active", "paused"],
                    "description": "paused stops the window muting alerts; active resumes it",
                },
            },
        },
        "required_scopes": ["write_alerts"],
    },
    # --- Public status pages (v3 create, update) ------------------------
    {
        "capability_id": "uptimerobot.new_psp_v3",
        "provider": "uptimerobot",
        "description": (
            "Create a public status page with tags, branding, subscriptions, and "
            "SEO settings."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["friendly_name"],
            "properties": {
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Display name for the status page",
                },
                **_V3_PSP_WRITE_PROPS,
            },
        },
        "required_scopes": ["write_status_pages"],
    },
    {
        "capability_id": "uptimerobot.edit_psp_v3",
        "provider": "uptimerobot",
        "description": (
            "Edit any status page setting, including branding and the pinned "
            "announcement."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {**_PSP_ID_PROP, "description": "Status page id from get_psps"},
                "friendly_name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "New display name",
                },
                **_V3_PSP_WRITE_PROPS,
                "pinned_announcement_id": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Announcement id from get_announcements to pin",
                },
            },
        },
        "required_scopes": ["write_status_pages"],
    },
]
