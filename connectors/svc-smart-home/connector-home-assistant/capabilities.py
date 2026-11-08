"""Home Assistant connector capability declarations.

Auth is a Long-Lived Access Token (LLAT) — a JWT minted from the HA user
profile. LLATs do not negotiate scopes (they inherit the user's
permissions), so ``required_scopes`` is empty everywhere. Capability-level
deny is the permissioning lever for destructive ops like ``call_service``,
``set_state``, ``fire_event``, and ``restart``.
"""


def _entity_id_prop():
    return {
        "type": "string",
        "description": "Home Assistant entity id, e.g. light.kitchen",
        "x-enum-from": "home_assistant.list_entities",
        "x-enum-value-path": "$.entities[*].entity_id",
        "x-enum-label-path": "$.entities[*].friendly_name",
    }


def _calendar_id_prop():
    return {
        "type": "string",
        "description": "Calendar entity id, e.g. calendar.family",
        "x-enum-from": "home_assistant.list_calendars",
        "x-enum-value-path": "$.calendars[*].entity_id",
        "x-enum-label-path": "$.calendars[*].name",
    }


def _automation_config_id_prop():
    return {
        "type": "string",
        "description": "Automation config id, the id field returned by list_automations",
        "x-enum-from": "home_assistant.list_automations",
        "x-enum-value-path": "$.automations[*].id",
        "x-enum-label-path": "$.automations[*].friendly_name",
    }


def _scene_config_id_prop():
    return {
        "type": "string",
        "description": "Scene config id, the id field returned by list_scenes",
        "x-enum-from": "home_assistant.list_scenes",
        "x-enum-value-path": "$.scenes[*].id",
        "x-enum-label-path": "$.scenes[*].friendly_name",
    }


def _script_key_prop():
    return {
        "type": "string",
        "description": "Script key, the part after script. in the entity id from list_scripts",
    }


def _config_entry_id_prop():
    return {
        "type": "string",
        "description": "Config entry id from list_config_entries",
        "x-enum-from": "home_assistant.list_config_entries",
        "x-enum-value-path": "$.entries[*].entry_id",
        "x-enum-label-path": "$.entries[*].title",
    }


def _flow_id_prop():
    return {
        "type": "string",
        "description": "Flow id returned when the flow was started",
    }


def _todo_list_prop():
    return {
        "type": "string",
        "description": "To-do list entity id from list_todo_lists, e.g. todo.shopping_list",
        "x-enum-from": "home_assistant.list_todo_lists",
        "x-enum-value-path": "$.todo_lists[*].entity_id",
        "x-enum-label-path": "$.todo_lists[*].friendly_name",
    }


def _flow_user_input_prop():
    return {
        "type": "object",
        "description": "Answers for the current step, keyed by the field names in data_schema",
    }


def _empty_schema():
    return {"type": "object", "properties": {}}


def _a(label):
    return f"an {label}" if label[0] in "aeiou" else f"a {label}"


def _config_editor_caps(kind, id_name, id_prop, label):
    return [
        {
            "capability_id": f"home_assistant.get_{kind}_config",
            "provider": "home_assistant",
            "description": f"Read the stored UI configuration of one {label} (admin)",
            "parameter_schema": {
                "type": "object",
                "properties": {id_name: id_prop()},
                "required": [id_name],
            },
            "required_scopes": [],
        },
        {
            "capability_id": f"home_assistant.save_{kind}_config",
            "provider": "home_assistant",
            "description": (
                f"Create or replace {_a(label)} in the UI config and reload it (admin)"
            ),
            "parameter_schema": {
                "type": "object",
                "properties": {
                    id_name: {
                        "type": "string",
                        "description": (
                            f"Id of the {label} to write; pick a new unique id to create one"
                        ),
                    },
                    "config": {
                        "type": "object",
                        "description": (
                            f"Full {label} definition in Home Assistant YAML shape, as JSON"
                        ),
                    },
                },
                "required": [id_name, "config"],
            },
            "required_scopes": [],
            "destructive": True,
        },
        {
            "capability_id": f"home_assistant.delete_{kind}_config",
            "provider": "home_assistant",
            "description": f"Delete {_a(label)} from the UI config and reload (admin)",
            "parameter_schema": {
                "type": "object",
                "properties": {id_name: id_prop()},
                "required": [id_name],
            },
            "required_scopes": [],
            "destructive": True,
        },
    ]


def _flow_caps(kind, label, start_props, start_required):
    return [
        {
            "capability_id": f"home_assistant.start_{kind}_flow",
            "provider": "home_assistant",
            "description": f"Start {_a(label)} flow and return its first step (admin)",
            "parameter_schema": {
                "type": "object",
                "properties": start_props,
                "required": start_required,
            },
            "required_scopes": [],
            "destructive": True,
        },
        {
            "capability_id": f"home_assistant.get_{kind}_flow",
            "provider": "home_assistant",
            "description": f"Read the current step of an in-progress {label} flow (admin)",
            "parameter_schema": {
                "type": "object",
                "properties": {"flow_id": _flow_id_prop()},
                "required": ["flow_id"],
            },
            "required_scopes": [],
        },
        {
            "capability_id": f"home_assistant.submit_{kind}_flow_step",
            "provider": "home_assistant",
            "description": (
                f"Submit answers for the current step of {_a(label)} flow (admin)"
            ),
            "parameter_schema": {
                "type": "object",
                "properties": {
                    "flow_id": _flow_id_prop(),
                    "user_input": _flow_user_input_prop(),
                },
                "required": ["flow_id"],
            },
            "required_scopes": [],
            "destructive": True,
        },
        {
            "capability_id": f"home_assistant.abort_{kind}_flow",
            "provider": "home_assistant",
            "description": f"Abort an in-progress {label} flow (admin)",
            "parameter_schema": {
                "type": "object",
                "properties": {"flow_id": _flow_id_prop()},
                "required": ["flow_id"],
            },
            "required_scopes": [],
            "destructive": True,
        },
    ]


CAPABILITIES = [
    {
        "capability_id": "home_assistant.api_status",
        "provider": "home_assistant",
        "description": "Confirm the Home Assistant REST API is alive",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.get_config",
        "provider": "home_assistant",
        "description": (
            "Read the HA instance configuration (location, components, version)"
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_states",
        "provider": "home_assistant",
        "description": "List every entity with its current state and attributes",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_entities",
        "provider": "home_assistant",
        "description": (
            "List entity ids (projection of list_states). Drives the entity "
            "dropdown resolver."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": (
                        "Filter by entity domain, e.g. light, switch, sensor"
                    ),
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.get_state",
        "provider": "home_assistant",
        "description": "Read the state and attributes of one entity",
        "parameter_schema": {
            "type": "object",
            "properties": {"entity_id": _entity_id_prop()},
            "required": ["entity_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.set_state",
        "provider": "home_assistant",
        "description": (
            "Force-set an entity's state. Bypasses automations; prefer "
            "call_service for actual device control. Creates the entity if "
            "it does not exist."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": _entity_id_prop(),
                "state": {"type": "string"},
                "attributes": {"type": "object"},
                "force_update": {
                    "type": "boolean",
                    "description": (
                        "Fire a state change event even when state and attributes are unchanged"
                    ),
                },
            },
            "required": ["entity_id", "state"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_services",
        "provider": "home_assistant",
        "description": (
            "List every service the instance exposes, grouped by domain "
            "(canonical source for call_service targets)"
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.call_service",
        "provider": "home_assistant",
        "description": (
            "Call a Home Assistant service — the canonical way to control "
            "devices (light.turn_on, climate.set_temperature, etc.)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": (
                        "Service domain, e.g. light, switch, climate, media_player"
                    ),
                    "x-enum-from": "home_assistant.list_services",
                    "x-enum-value-path": "$.domains[*].domain",
                    "x-enum-label-path": "$.domains[*].domain",
                },
                "service": {
                    "type": "string",
                    "description": (
                        "Service name within the domain, e.g. turn_on, set_temperature"
                    ),
                },
                "target": {
                    "type": "object",
                    "description": (
                        "Target spec for the service. entity_id may be a "
                        "single string or an array."
                    ),
                    "properties": {
                        "entity_id": {
                            "oneOf": [
                                {"type": "string"},
                                {"type": "array", "items": {"type": "string"}},
                            ],
                        },
                        "device_id": {"type": "string"},
                        "area_id": {"type": "string"},
                    },
                },
                "service_data": {
                    "type": "object",
                    "description": (
                        "Service-specific parameters, e.g. "
                        "{brightness: 200, rgb_color: [255, 0, 0]} for "
                        "light.turn_on"
                    ),
                },
                "return_response": {
                    "type": "boolean",
                    "description": (
                        "Ask for the service response data; only for services that return data"
                    ),
                },
            },
            "required": ["domain", "service"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_areas",
        "provider": "home_assistant",
        "description": (
            "List areas (rooms/zones) defined in HA. Requires Home Assistant "
            "2024.4+; older instances are not supported in v1."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_devices",
        "provider": "home_assistant",
        "description": (
            "List physical devices in the device registry. Requires Home "
            "Assistant 2024.4+; older instances are not supported in v1."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.get_history",
        "provider": "home_assistant",
        "description": "State history for one or more entities over a time range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Entities to read history for",
                },
                "start": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO-8601 start of the history window",
                },
                "end": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO-8601 end of the history window",
                },
                "minimal_response": {
                    "type": "boolean",
                    "default": True,
                    "description": (
                        "Drop redundant fields from each state to keep payloads small"
                    ),
                },
                "no_attributes": {
                    "type": "boolean",
                    "default": True,
                    "description": "Omit per-state attributes from the response",
                },
                "significant_changes_only": {
                    "type": "boolean",
                    "description": (
                        "Set false to return every state change, not just significant ones"
                    ),
                },
                "skip_initial_state": {
                    "type": "boolean",
                    "description": "Leave out the state each entity had at the start time",
                },
            },
            "required": ["entity_ids", "start"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.get_logbook",
        "provider": "home_assistant",
        "description": "Human-readable log of recent events, optionally filtered by entity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {"type": "string", "format": "date-time"},
                "end": {"type": "string", "format": "date-time"},
                "entity_id": _entity_id_prop(),
                "period": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of days to return when end is not set",
                },
                "context_id": {
                    "type": "string",
                    "description": (
                        "Only entries for this context id from a state or event; "
                        "not with entity_id"
                    ),
                },
            },
            "required": ["start"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_events",
        "provider": "home_assistant",
        "description": "List event types known to the HA event bus with listener counts",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.fire_event",
        "provider": "home_assistant",
        "description": (
            "Fire a custom event on the HA event bus (consumed by automations "
            "and scripts that subscribe to it)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_type": {
                    "type": "string",
                    "description": "Event type name, e.g. my_app.button_pressed",
                },
                "event_data": {"type": "object"},
            },
            "required": ["event_type"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.render_template",
        "provider": "home_assistant",
        "description": "Render a Jinja template against the current HA state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template": {
                    "type": "string",
                    "description": "Jinja template, e.g. {{ states('light.kitchen') }}",
                },
            },
            "required": ["template"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.check_config",
        "provider": "home_assistant",
        "description": "Validate the HA YAML configuration without restarting",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.reload_core_config",
        "provider": "home_assistant",
        "description": "Reload the HA core configuration (no restart)",
        "parameter_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.restart",
        "provider": "home_assistant",
        "description": (
            "Restart Home Assistant (destructive — drops the connection; "
            "transient errors within 30s are treated as benign)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_calendars",
        "provider": "home_assistant",
        "description": (
            "List HA calendars exposed by the calendar integration. Drives "
            "the calendar dropdown resolver."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_calendar_events",
        "provider": "home_assistant",
        "description": "List events from one HA calendar within a time window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": _calendar_id_prop(),
                "start": {"type": "string", "format": "date-time"},
                "end": {"type": "string", "format": "date-time"},
            },
            "required": ["entity_id", "start", "end"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.get_error_log",
        "provider": "home_assistant",
        "description": "Tail of the Home Assistant error log (plain text)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_scenes",
        "provider": "home_assistant",
        "description": (
            "List HA scenes (projection of list_states to scene.* entities). "
            "Drives the scene dropdown resolver."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.activate_scene",
        "provider": "home_assistant",
        "description": ("Activate a scene (wraps call_service scene.turn_on)"),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "Scene entity id, e.g. scene.movie_night",
                    "x-enum-from": "home_assistant.list_scenes",
                    "x-enum-value-path": "$.scenes[*].entity_id",
                    "x-enum-label-path": "$.scenes[*].friendly_name",
                },
            },
            "required": ["entity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_automations",
        "provider": "home_assistant",
        "description": (
            "List HA automations (projection of list_states to automation.* "
            "entities). Drives the automation dropdown resolver."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.trigger_automation",
        "provider": "home_assistant",
        "description": (
            "Run an automation now, regardless of its trigger conditions "
            "(wraps call_service automation.trigger)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "Automation entity id, e.g. automation.morning_lights",
                    "x-enum-from": "home_assistant.list_automations",
                    "x-enum-value-path": "$.automations[*].entity_id",
                    "x-enum-label-path": "$.automations[*].friendly_name",
                },
                "skip_condition": {
                    "type": "boolean",
                    "default": True,
                    "description": (
                        "When true, bypass the automation's condition block "
                        "(default HA behaviour for manual triggers)"
                    ),
                },
            },
            "required": ["entity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_scripts",
        "provider": "home_assistant",
        "description": (
            "List HA scripts (projection of list_states to script.* entities). "
            "Drives the script dropdown resolver."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.run_script",
        "provider": "home_assistant",
        "description": ("Run a script (wraps call_service script.turn_on)"),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "Script entity id, e.g. script.bedtime",
                    "x-enum-from": "home_assistant.list_scripts",
                    "x-enum-value-path": "$.scripts[*].entity_id",
                    "x-enum-label-path": "$.scripts[*].friendly_name",
                },
                "variables": {
                    "type": "object",
                    "description": "Script-defined variables passed at runtime",
                },
            },
            "required": ["entity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
]

CAPABILITIES += [
    {
        "capability_id": "home_assistant.get_core_state",
        "provider": "home_assistant",
        "description": "Read the core run state and recorder migration status (fast health check)",
        "parameter_schema": _empty_schema(),
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_components",
        "provider": "home_assistant",
        "description": "List the integrations and platforms currently loaded",
        "parameter_schema": _empty_schema(),
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.delete_state",
        "provider": "home_assistant",
        "description": (
            "Remove an entity's state from the state machine; the entity itself stays (admin)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"entity_id": _entity_id_prop()},
            "required": ["entity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.handle_intent",
        "provider": "home_assistant",
        "description": (
            "Run a named intent such as HassTurnOn (requires the intent integration)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Intent name, e.g. HassTurnOn or a custom intent_script name",
                },
                "data": {
                    "type": "object",
                    "description": "Intent slots, e.g. {name: Kitchen Light}",
                },
                "language": {
                    "type": "string",
                    "description": "Language code for the response, e.g. en",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.process_conversation",
        "provider": "home_assistant",
        "description": (
            "Send a sentence to the Assist conversation agent; it may control devices"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "What to say, e.g. turn on the kitchen lights",
                },
                "language": {
                    "type": "string",
                    "description": "Language code, e.g. en; defaults to the instance language",
                },
                "conversation_id": {
                    "type": "string",
                    "description": "Conversation id from a previous response to continue it",
                },
                "agent_id": {
                    "type": "string",
                    "description": "Conversation agent id, e.g. conversation.home_assistant",
                },
            },
            "required": ["text"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.get_tts_url",
        "provider": "home_assistant",
        "description": "Generate speech for a message and return a URL to the audio file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "engine_id": {
                    "type": "string",
                    "description": "TTS engine entity id from list_entities, e.g. tts.google_en_com",
                },
                "message": {
                    "type": "string",
                    "description": "Text to turn into speech",
                },
                "language": {
                    "type": "string",
                    "description": "Language code supported by the engine, e.g. en",
                },
                "cache": {
                    "type": "boolean",
                    "description": "Store the generated file in the TTS cache",
                },
                "options": {
                    "type": "object",
                    "description": "Engine-specific options, e.g. {voice: ...}",
                },
            },
            "required": ["engine_id", "message"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.trigger_webhook",
        "provider": "home_assistant",
        "description": "Send a JSON payload to a Home Assistant webhook trigger",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": {
                    "type": "string",
                    "description": "Webhook id from the automation's webhook trigger",
                },
                "payload": {
                    "type": "object",
                    "description": "JSON body made available to the automation as trigger.json",
                },
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_shopping_list_items",
        "provider": "home_assistant",
        "description": "List items on the built-in shopping list",
        "parameter_schema": _empty_schema(),
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.add_shopping_list_item",
        "provider": "home_assistant",
        "description": "Add an item to the built-in shopping list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Item text, e.g. Milk"},
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.update_shopping_list_item",
        "provider": "home_assistant",
        "description": "Rename a shopping list item or mark it complete",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {
                    "type": "string",
                    "description": "Item id from list_shopping_list_items",
                    "x-enum-from": "home_assistant.list_shopping_list_items",
                    "x-enum-value-path": "$.items[*].id",
                    "x-enum-label-path": "$.items[*].name",
                },
                "name": {"type": "string", "description": "New item text"},
                "complete": {
                    "type": "boolean",
                    "description": "True to tick the item off, false to reopen it",
                },
            },
            "required": ["item_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.clear_completed_shopping_list_items",
        "provider": "home_assistant",
        "description": "Remove every completed item from the built-in shopping list",
        "parameter_schema": _empty_schema(),
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_todo_lists",
        "provider": "home_assistant",
        "description": "List to-do list entities with their open item count",
        "parameter_schema": _empty_schema(),
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.list_todo_items",
        "provider": "home_assistant",
        "description": "List items on a to-do list (wraps todo.get_items)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": _todo_list_prop(),
                "status": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["needs_action", "completed"]},
                    "description": "Only return items with these statuses",
                },
            },
            "required": ["entity_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.add_todo_item",
        "provider": "home_assistant",
        "description": "Add an item to a to-do list (wraps todo.add_item)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": _todo_list_prop(),
                "item": {
                    "type": "string",
                    "description": "Item summary, e.g. Buy milk",
                },
                "due_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Due date as YYYY-MM-DD; do not combine with due_datetime",
                },
                "due_datetime": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Due date and time as ISO-8601; do not combine with due_date",
                },
                "description": {"type": "string", "description": "Longer item notes"},
            },
            "required": ["entity_id", "item"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.update_todo_item",
        "provider": "home_assistant",
        "description": "Rename, complete, or reschedule a to-do item (wraps todo.update_item)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": _todo_list_prop(),
                "item": {
                    "type": "string",
                    "description": "Current summary or uid of the item from list_todo_items",
                },
                "rename": {"type": "string", "description": "New item summary"},
                "status": {
                    "type": "string",
                    "enum": ["needs_action", "completed"],
                    "description": "New item status",
                },
                "due_date": {
                    "type": "string",
                    "format": "date",
                    "description": "New due date as YYYY-MM-DD",
                },
                "due_datetime": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New due date and time as ISO-8601",
                },
                "description": {"type": "string", "description": "New item notes"},
            },
            "required": ["entity_id", "item"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.remove_todo_item",
        "provider": "home_assistant",
        "description": "Remove one or more items from a to-do list (wraps todo.remove_item)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": _todo_list_prop(),
                "items": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Summaries or uids of the items from list_todo_items",
                },
            },
            "required": ["entity_id", "items"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.remove_completed_todo_items",
        "provider": "home_assistant",
        "description": "Remove all completed items from a to-do list",
        "parameter_schema": {
            "type": "object",
            "properties": {"entity_id": _todo_list_prop()},
            "required": ["entity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.get_weather_forecast",
        "provider": "home_assistant",
        "description": "Read the forecast for a weather entity (wraps weather.get_forecasts)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": {
                    **_entity_id_prop(),
                    "description": "Weather entity id from list_entities, e.g. weather.home",
                },
                "type": {
                    "type": "string",
                    "enum": ["daily", "hourly", "twice_daily"],
                    "description": "Forecast granularity; the entity must support it",
                },
            },
            "required": ["entity_id", "type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.create_calendar_event",
        "provider": "home_assistant",
        "description": "Create an event on a calendar (wraps calendar.create_event)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_id": _calendar_id_prop(),
                "summary": {"type": "string", "description": "Event title"},
                "start_date_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Start as ISO-8601 for a timed event",
                },
                "end_date_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "End as ISO-8601 for a timed event",
                },
                "start_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Start as YYYY-MM-DD for an all-day event",
                },
                "end_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Day after the last day, as YYYY-MM-DD, for an all-day event",
                },
                "description": {"type": "string", "description": "Event notes"},
                "location": {"type": "string", "description": "Event location"},
            },
            "required": ["entity_id", "summary"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.send_notification",
        "provider": "home_assistant",
        "description": "Send a message through a notify service, e.g. a phone push",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "service": {
                    "type": "string",
                    "description": (
                        "Notify service name from list_services, e.g. mobile_app_pixel_8"
                    ),
                },
                "message": {"type": "string", "description": "Notification body"},
                "title": {"type": "string", "description": "Notification title"},
                "target": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Recipients, for notify services that take them",
                },
                "data": {
                    "type": "object",
                    "description": "Platform-specific extras, e.g. {priority: high}",
                },
            },
            "required": ["service", "message"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_config_entries",
        "provider": "home_assistant",
        "description": "List configured integration entries with their state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Only entries for this integration domain, e.g. hue",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "device",
                        "hub",
                        "service",
                        "helper",
                        "hardware",
                        "entity",
                    ],
                    "description": "Only entries of this integration type",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.reload_config_entry",
        "provider": "home_assistant",
        "description": "Reload one integration entry without restarting (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {"entry_id": _config_entry_id_prop()},
            "required": ["entry_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.delete_config_entry",
        "provider": "home_assistant",
        "description": "Remove an integration entry and its devices and entities (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {"entry_id": _config_entry_id_prop()},
            "required": ["entry_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "home_assistant.list_config_flow_handlers",
        "provider": "home_assistant",
        "description": "List integration domains that can be set up through a config flow",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["integration", "helper"],
                    "description": "Only integrations or only helpers",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "home_assistant.get_diagnostics",
        "provider": "home_assistant",
        "description": "Download the diagnostics report for an integration entry or device (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entry_id": _config_entry_id_prop(),
                "device_id": {
                    "type": "string",
                    "description": (
                        "Device id from the device page URL in HA, to narrow the report"
                    ),
                },
            },
            "required": ["entry_id"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += _flow_caps(
    "config",
    "integration setup",
    {
        "handler": {
            "type": "string",
            "description": "Integration domain from list_config_flow_handlers, e.g. hue",
            "x-enum-from": "home_assistant.list_config_flow_handlers",
            "x-enum-value-path": "$.handlers[*]",
            "x-enum-label-path": "$.handlers[*]",
        },
        "entry_id": {
            **_config_entry_id_prop(),
            "description": (
                "Existing config entry id from list_config_entries to reconfigure"
            ),
        },
    },
    ["handler"],
)

CAPABILITIES += _flow_caps(
    "options",
    "integration options",
    {
        "entry_id": _config_entry_id_prop(),
    },
    ["entry_id"],
)

CAPABILITIES += _flow_caps(
    "subentry",
    "integration sub-entry",
    {
        "entry_id": _config_entry_id_prop(),
        "subentry_type": {
            "type": "string",
            "description": (
                "Sub-entry type from the entry's supported_subentry_types in list_config_entries"
            ),
        },
        "subentry_id": {
            "type": "string",
            "description": "Existing sub-entry id to reconfigure; omit to add a new sub-entry",
        },
    },
    ["entry_id", "subentry_type"],
)

CAPABILITIES += _flow_caps(
    "repair",
    "repair issue fix",
    {
        "handler": {
            "type": "string",
            "description": "Integration domain that raised the issue, shown in Settings > Repairs",
        },
        "issue_id": {
            "type": "string",
            "description": "Issue id shown in Settings > Repairs or in the repairs notification",
        },
    },
    ["handler", "issue_id"],
)

CAPABILITIES += _config_editor_caps(
    "automation", "automation_id", _automation_config_id_prop, "automation"
)
CAPABILITIES += _config_editor_caps("script", "script_id", _script_key_prop, "script")
CAPABILITIES += _config_editor_caps("scene", "scene_id", _scene_config_id_prop, "scene")
