"""Heroku capability declarations.

Heroku uses OAuth2 with scopes (read, write, read-protected, write-protected,
identity, global). Capability-level scope hints are advisory; the gateway
enforces them via the OAuth token's actual scope grant. Destructive
capabilities (create/update/delete/scale/build/run) are flagged via
``destructive: True`` to surface in the operator UI.
"""

from typing import Any, Optional

_APP_REF = {
    "type": "string",
    "description": "App name or UUID. Pick from list_apps results.",
    "x-enum-from": "heroku.list_apps",
    "x-enum-value-path": "$.apps[*].name",
    "x-enum-label-path": "$.apps[*].name",
}


def _cap(
    name: str,
    description: str,
    properties: Optional[dict] = None,
    required: tuple = (),
    scopes: tuple = ("read",),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap: dict = {
        "capability_id": f"heroku.{name}",
        "provider": "heroku",
        "description": description,
    }
    if destructive:
        cap["destructive"] = True
    cap["parameter_schema"] = schema
    cap["required_scopes"] = list(scopes)
    return cap


def _str(description: str, **extra: Any) -> dict:
    return {"type": "string", "description": description, **extra}


def _bool(description: str, **extra: Any) -> dict:
    return {"type": "boolean", "description": description, **extra}


def _int(description: str, **extra: Any) -> dict:
    return {"type": "integer", "description": description, **extra}


def _obj(description: str, **extra: Any) -> dict:
    return {"type": "object", "description": description, **extra}


def _strs(description: str, **extra: Any) -> dict:
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": description,
        **extra,
    }


def _ref(
    description: str,
    source: str,
    value_path: str,
    label_path: Optional[str] = None,
    **depends: str,
) -> dict:
    ref = {
        "type": "string",
        "description": description,
        "x-enum-from": f"heroku.{source}",
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path or value_path,
    }
    if depends:
        ref["x-enum-from-args"] = {k: f"$param:{v}" for k, v in depends.items()}
        ref["x-enum-depends-on"] = sorted(set(depends.values()))
    return ref


_RANGE = _str("Range header for pagination. Use next_range from the prior response.")


CAPABILITIES = [
    {
        "capability_id": "heroku.list_apps",
        "provider": "heroku",
        "description": "List apps visible to the token.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "range": {
                    "type": "string",
                    "description": "Range header value for pagination (e.g. 'id ..; max=100;'). Use Next-Range from prior response.",
                }
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.get_app",
        "provider": "heroku",
        "description": "Fetch a single app by name or UUID.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {"app": _APP_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.create_app",
        "provider": "heroku",
        "description": "Create a new Heroku app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "App name. Optional; Heroku generates one if omitted.",
                },
                "region": {
                    "type": "string",
                    "enum": ["us", "eu"],
                    "default": "us",
                    "description": "Datacenter region. EU apps cannot be moved to US later.",
                },
                "stack": {
                    "type": "string",
                    "enum": ["heroku-22", "heroku-24"],
                    "default": "heroku-24",
                    "description": "Base image stack for the app.",
                },
                "team": {
                    "type": "string",
                    "description": "Team or org name that will own the app. Omit for personal apps.",
                },
                "feature_flags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional app feature names to enable at creation, from list_app_features.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.update_app",
        "provider": "heroku",
        "description": "Rename, toggle maintenance, or change build stack.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {
                "app": _APP_REF,
                "name": {
                    "type": "string",
                    "description": "New app name. Changes the public *.herokuapp.com hostname.",
                },
                "maintenance": {
                    "type": "boolean",
                    "description": "Set true to put the app into maintenance mode (safer than scaling dynos to zero).",
                },
                "build_stack": {
                    "type": "string",
                    "enum": ["heroku-22", "heroku-24"],
                    "description": "Stack to use for the next build. Existing dynos keep their current stack until redeploy.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.delete_app",
        "provider": "heroku",
        "description": "Permanently delete an app and all attached resources.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {"app": _APP_REF},
        },
        "required_scopes": ["write-protected"],
    },
    {
        "capability_id": "heroku.get_config_vars",
        "provider": "heroku",
        "description": "List config var keys for an app. Values are masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {"app": _APP_REF},
        },
        "required_scopes": ["read-protected"],
    },
    {
        "capability_id": "heroku.update_config_vars",
        "provider": "heroku",
        "description": "Set or unset config vars. Use null value to delete a key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "vars"],
            "properties": {
                "app": _APP_REF,
                "vars": {
                    "type": "object",
                    "additionalProperties": {"type": ["string", "null"]},
                    "description": "Map of KEY to string value. Use null to delete a key.",
                },
            },
        },
        "required_scopes": ["write-protected"],
    },
    {
        "capability_id": "heroku.list_dynos",
        "provider": "heroku",
        "description": "List running dynos for an app.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {"app": _APP_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.restart_dynos",
        "provider": "heroku",
        "description": "Restart all dynos for an app, or one named dyno.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {
                "app": _APP_REF,
                "dyno": {
                    "type": "string",
                    "description": "Dyno name (e.g. web.1) or UUID. Omit to restart every dyno.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.scale_formation",
        "provider": "heroku",
        "description": "Scale process types by quantity or dyno size.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "updates"],
            "properties": {
                "app": _APP_REF,
                "updates": {
                    "type": "array",
                    "minItems": 1,
                    "description": "One entry per process type to change.",
                    "items": {
                        "type": "object",
                        "required": ["type"],
                        "properties": {
                            "type": {
                                "type": "string",
                                "description": "Process type from the Procfile (e.g. web, worker).",
                            },
                            "quantity": {
                                "type": "integer",
                                "minimum": 0,
                                "description": "Number of dynos for this process. Zero stops the process type.",
                            },
                            "size": {
                                "type": "string",
                                "enum": [
                                    "eco",
                                    "basic",
                                    "standard-1x",
                                    "standard-2x",
                                    "performance-m",
                                    "performance-l",
                                    "private-s",
                                    "private-m",
                                    "private-l",
                                    "shield-s",
                                    "shield-m",
                                    "shield-l",
                                ],
                                "description": "Dyno size tier.",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.list_releases",
        "provider": "heroku",
        "description": "List releases (deploys, config changes, rollbacks) for an app.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {
                "app": _APP_REF,
                "range": {
                    "type": "string",
                    "description": "Range header for pagination. Use Next-Range from prior response.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.rollback_release",
        "provider": "heroku",
        "description": "Roll back to a prior release. Creates a new release entry.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "release_id"],
            "properties": {
                "app": _APP_REF,
                "release_id": {
                    "type": "string",
                    "description": "Release UUID to roll back to. Pick from list_releases results.",
                    "x-enum-from": "heroku.list_releases",
                    "x-enum-from-args": {"app": "$param:app"},
                    "x-enum-depends-on": ["app"],
                    "x-enum-value-path": "$.releases[*].id",
                    "x-enum-label-path": "$.releases[*].description",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.create_build",
        "provider": "heroku",
        "description": "Trigger a build from a tarball source URL. Returns a build object you poll with get_build.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "source_url"],
            "properties": {
                "app": _APP_REF,
                "source_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTPS URL to a tarball of the source. Often a pre-signed S3 link.",
                },
                "version": {
                    "type": "string",
                    "description": "Optional version label (e.g. a git SHA) recorded with the release.",
                },
                "buildpacks": {
                    "type": "array",
                    "description": "Optional buildpack list to use for this build.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "format": "uri",
                                "description": "Buildpack URL (e.g. a GitHub tarball link).",
                            },
                            "name": {
                                "type": "string",
                                "description": "Registry buildpack name (e.g. heroku/nodejs).",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.get_build",
        "provider": "heroku",
        "description": "Fetch build status and output URL. Poll until status is succeeded or failed.",
        "parameter_schema": {
            "type": "object",
            "required": ["app", "build_id"],
            "properties": {
                "app": _APP_REF,
                "build_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Build UUID returned by create_build.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.list_addons",
        "provider": "heroku",
        "description": "List addons attached to an app.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {"app": _APP_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.provision_addon",
        "provider": "heroku",
        "description": "Attach an addon to an app (e.g. heroku-postgresql:essential-0).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "plan"],
            "properties": {
                "app": _APP_REF,
                "plan": {
                    "type": "string",
                    "description": "Format addon-service:plan-name (e.g. heroku-postgresql:essential-0).",
                },
                "config": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Optional plan-specific provisioning options.",
                },
                "name": {
                    "type": "string",
                    "description": "Optional custom attachment name. Defaults to the service name.",
                },
                "attachment_name": {
                    "type": "string",
                    "description": "Optional name for the config var prefix of the new attachment.",
                },
                "confirm": {
                    "type": "string",
                    "description": "App name to confirm provisioning a plan that has billing impact.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.destroy_addon",
        "provider": "heroku",
        "description": "Deprovision an addon. Data tied to the addon is lost.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "addon_id"],
            "properties": {
                "app": _APP_REF,
                "addon_id": {
                    "type": "string",
                    "description": "Addon UUID. Pick from list_addons results.",
                    "x-enum-from": "heroku.list_addons",
                    "x-enum-from-args": {"app": "$param:app"},
                    "x-enum-depends-on": ["app"],
                    "x-enum-value-path": "$.addons[*].id",
                    "x-enum-label-path": "$.addons[*].name",
                },
            },
        },
        "required_scopes": ["write-protected"],
    },
    {
        "capability_id": "heroku.fetch_logs",
        "provider": "heroku",
        "description": "Fetch a tail of recent log lines from logplex.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {
                "app": _APP_REF,
                "lines": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1500,
                    "default": 100,
                    "description": "Number of recent lines to fetch.",
                },
                "source": {
                    "type": "string",
                    "enum": ["app", "heroku"],
                    "description": "Filter by source: app for your code, heroku for platform messages.",
                },
                "dyno": {
                    "type": "string",
                    "description": "Filter by dyno name (e.g. web.1).",
                },
                "type": {
                    "type": "string",
                    "description": "Filter by process type from list_dynos (e.g. web or worker).",
                },
            },
        },
        "required_scopes": ["read-protected"],
    },
    {
        "capability_id": "heroku.run_one_off_dyno",
        "provider": "heroku",
        "description": "Run a one-off command in a fresh dyno (equivalent of heroku run).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "command"],
            "properties": {
                "app": _APP_REF,
                "command": {
                    "type": "string",
                    "description": "Shell command to execute (e.g. 'rake db:migrate').",
                },
                "attach": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true to get an attach_url for interactive stdin/stdout.",
                },
                "size": {
                    "type": "string",
                    "enum": [
                        "eco",
                        "basic",
                        "standard-1x",
                        "standard-2x",
                        "performance-m",
                        "performance-l",
                    ],
                    "description": "Dyno size tier for the one-off process.",
                },
                "env": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Extra env vars to set for this run only.",
                },
                "time_to_live": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 86400,
                    "description": "Maximum run duration in seconds before the dyno is killed.",
                },
                "type": {
                    "type": "string",
                    "description": "Optional process type label for the dyno (e.g. run or worker).",
                },
                "force_no_tty": {
                    "type": "boolean",
                    "description": "Set true to run without a TTY even when attached.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.list_domains",
        "provider": "heroku",
        "description": "List custom domains attached to an app.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {"app": _APP_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.add_domain",
        "provider": "heroku",
        "description": "Attach a custom domain to an app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["app", "hostname"],
            "properties": {
                "app": _APP_REF,
                "hostname": {
                    "type": "string",
                    "description": "Custom hostname (e.g. www.example.com). Configure the CNAME at your DNS provider.",
                },
                "sni_endpoint": {
                    "type": "string",
                    "description": "Optional SNI endpoint UUID to bind for TLS termination.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "heroku.list_collaborators",
        "provider": "heroku",
        "description": "List collaborators with access to an app.",
        "parameter_schema": {
            "type": "object",
            "required": ["app"],
            "properties": {"app": _APP_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "heroku.get_account",
        "provider": "heroku",
        "description": "Return the authenticated user's account profile.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["identity"],
    },
]
# ---- apps and platform -----------------------------------------------------

_USER_REF = _str("Account email or UUID. Use ~ for the authenticated user.")
_FEATURE_REF = _ref(
    "App feature name or UUID. Pick from list_app_features results.",
    "list_app_features",
    "$.features[*].name",
    app="app",
)
_TRANSFER_REF = _ref(
    "App transfer UUID. Pick from list_app_transfers results.",
    "list_app_transfers",
    "$.app_transfers[*].id",
    "$.app_transfers[*].app.name",
)
_STACK_REF = _ref(
    "Stack name or UUID. Pick from list_stacks results.",
    "list_stacks",
    "$.stacks[*].name",
)
_REGION_REF = _ref(
    "Region name or UUID. Pick from list_regions results.",
    "list_regions",
    "$.regions[*].name",
)
_DYNO_SIZE_REF = _ref(
    "Dyno size name or UUID. Pick from list_dyno_sizes results.",
    "list_dyno_sizes",
    "$.dyno_sizes[*].name",
)

CAPABILITIES += [
    _cap(
        "list_user_apps",
        "List apps a user owns or collaborates on. Excludes team apps.",
        {"user": _USER_REF, "range": _RANGE},
        required=("user",),
    ),
    _cap(
        "filter_apps",
        "Fetch several apps at once by UUID.",
        {"app_ids": _strs("App UUIDs to fetch. Take ids from list_apps results.")},
        required=("app_ids",),
    ),
    _cap(
        "enable_acm",
        "Turn on Automated Certificate Management for an app.",
        {"app": _APP_REF},
        required=("app",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "disable_acm",
        "Turn off Automated Certificate Management for an app.",
        {"app": _APP_REF},
        required=("app",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "refresh_acm",
        "Retry certificate issuance for an app's ACM domains.",
        {"app": _APP_REF},
        required=("app",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_app_features",
        "List app features and whether each is enabled.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_app_feature",
        "Fetch one app feature.",
        {"app": _APP_REF, "feature": _FEATURE_REF},
        required=("app", "feature"),
    ),
    _cap(
        "update_app_feature",
        "Enable or disable an app feature.",
        {
            "app": _APP_REF,
            "feature": _FEATURE_REF,
            "enabled": _bool("Set true to enable the feature, false to disable it."),
        },
        required=("app", "feature", "enabled"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "create_app_setup",
        "Create and build a new app from a source tarball with an app.json manifest.",
        {
            "source_url": _str(
                "HTTPS URL of a gzipped tarball with the source and app.json."
            ),
            "source_version": _str(
                "Optional version label (e.g. a git SHA) for the build."
            ),
            "source_checksum": _str(
                "Optional checksum of the tarball, e.g. SHA256:abc123."
            ),
            "app": _obj(
                "Optional app settings: name, region, stack, space, organization, locked, personal."
            ),
            "overrides": _obj(
                "Optional app.json overrides: buildpacks list and env map."
            ),
        },
        required=("source_url",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_app_setup",
        "Fetch the status of an app setup. Poll until status is succeeded or failed.",
        {
            "app_setup_id": _str(
                "App setup UUID returned by create_app_setup.", format="uuid"
            )
        },
        required=("app_setup_id",),
    ),
    _cap(
        "list_app_transfers",
        "List pending app transfers to or from the authenticated user.",
        {"range": _RANGE},
    ),
    _cap(
        "get_app_transfer",
        "Fetch one app transfer.",
        {"transfer": _TRANSFER_REF},
        required=("transfer",),
    ),
    _cap(
        "create_app_transfer",
        "Offer an app to another user. The recipient must accept it.",
        {
            "app": _APP_REF,
            "recipient": _str(
                "Email or UUID of the Heroku account that will receive the app."
            ),
            "silent": _bool(
                "Set true to skip the email notification to the recipient."
            ),
        },
        required=("app", "recipient"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_app_transfer",
        "Accept or decline an incoming app transfer.",
        {
            "transfer": _TRANSFER_REF,
            "state": _str("New transfer state.", enum=["accepted", "declined"]),
        },
        required=("transfer", "state"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_app_transfer",
        "Cancel a pending app transfer.",
        {"transfer": _TRANSFER_REF},
        required=("transfer",),
        scopes=("write",),
        destructive=True,
    ),
    _cap("list_stacks", "List available stacks.", {"range": _RANGE}),
    _cap("get_stack", "Fetch one stack.", {"stack": _STACK_REF}, required=("stack",)),
    _cap(
        "list_app_available_stacks",
        "List stacks an app can move to.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "list_regions", "List regions where apps and spaces can run.", {"range": _RANGE}
    ),
    _cap(
        "get_region", "Fetch one region.", {"region": _REGION_REF}, required=("region",)
    ),
    _cap(
        "list_generations",
        "List platform generations (e.g. Cedar, Fir).",
        {"range": _RANGE},
    ),
    _cap(
        "get_generation",
        "Fetch one platform generation.",
        {
            "generation": _ref(
                "Generation name or UUID. Pick from list_generations results.",
                "list_generations",
                "$.generations[*].name",
            )
        },
        required=("generation",),
    ),
    _cap("list_dyno_sizes", "List dyno sizes and their limits.", {"range": _RANGE}),
    _cap(
        "get_dyno_size",
        "Fetch one dyno size.",
        {"dyno_size": _DYNO_SIZE_REF},
        required=("dyno_size",),
    ),
    _cap(
        "list_app_dyno_sizes",
        "List dyno sizes available to an app.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
]
# ---- dynos, formation, releases and builds ---------------------------------

_DYNO_REF = _ref(
    "Dyno name (e.g. web.1) or UUID. Pick from list_dynos results.",
    "list_dynos",
    "$.dynos[*].name",
    app="app",
)
_PROCESS_TYPE_REF = _ref(
    "Process type from the Procfile (e.g. web). Pick from list_formation results.",
    "list_formation",
    "$.formation[*].type",
    app="app",
)
_RELEASE_REF = _ref(
    "Release UUID or version number. Pick from list_releases results.",
    "list_releases",
    "$.releases[*].id",
    "$.releases[*].description",
    app="app",
)
_BUILD_REF = _ref(
    "Build UUID. Pick from list_builds results.",
    "list_builds",
    "$.builds[*].id",
    "$.builds[*].created_at",
    app="app",
)

CAPABILITIES += [
    _cap(
        "get_dyno",
        "Fetch one dyno's state, size and command.",
        {"app": _APP_REF, "dyno": _DYNO_REF},
        required=("app", "dyno"),
    ),
    _cap(
        "stop_dyno",
        "Stop one dyno. Formation dynos are started again by the platform.",
        {"app": _APP_REF, "dyno": _DYNO_REF},
        required=("app", "dyno"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "restart_process_type",
        "Restart every dyno of one process type.",
        {"app": _APP_REF, "process_type": _PROCESS_TYPE_REF},
        required=("app", "process_type"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "stop_process_type",
        "Stop every dyno of one process type.",
        {"app": _APP_REF, "process_type": _PROCESS_TYPE_REF},
        required=("app", "process_type"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_formation",
        "List process types with their dyno quantity and size.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_formation",
        "Fetch the formation for one process type.",
        {"app": _APP_REF, "process_type": _PROCESS_TYPE_REF},
        required=("app", "process_type"),
    ),
    _cap(
        "update_formation",
        "Change the dyno quantity or size for one process type.",
        {
            "app": _APP_REF,
            "process_type": _PROCESS_TYPE_REF,
            "quantity": _int(
                "Number of dynos to run. Zero stops the process type.", minimum=0
            ),
            "size": _str(
                "Dyno size name (e.g. standard-1x), from list_app_dyno_sizes."
            ),
        },
        required=("app", "process_type"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_release",
        "Fetch one release by UUID or version number.",
        {"app": _APP_REF, "release": _RELEASE_REF},
        required=("app", "release"),
    ),
    _cap(
        "create_release",
        "Release an existing slug or OCI image to an app.",
        {
            "app": _APP_REF,
            "slug": _str("Slug UUID to release, from create_slug or get_release."),
            "oci_image": _str("OCI image UUID to release, from create_oci_image."),
            "description": _str(
                "Optional release description shown in the release log."
            ),
        },
        required=("app",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_release_config_vars",
        "List config var keys as of a release. Values are masked.",
        {"app": _APP_REF, "release": _RELEASE_REF},
        required=("app", "release"),
        scopes=("read-protected",),
    ),
    _cap(
        "list_builds",
        "List builds for an app.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "cancel_build",
        "Cancel a running build.",
        {"app": _APP_REF, "build_id": _BUILD_REF},
        required=("app", "build_id"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "clear_build_cache",
        "Purge the build cache so the next build starts clean.",
        {"app": _APP_REF},
        required=("app",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_buildpack_installations",
        "List buildpacks configured on an app, in order.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "update_buildpack_installations",
        "Replace the ordered buildpack list for an app.",
        {
            "app": _APP_REF,
            "buildpacks": _strs(
                "Buildpack names, URLs or URNs in run order (e.g. heroku/nodejs)."
            ),
        },
        required=("app", "buildpacks"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_slug",
        "Fetch slug metadata and its download URL.",
        {
            "app": _APP_REF,
            "slug_id": _str("Slug UUID, from get_release or create_slug."),
        },
        required=("app", "slug_id"),
    ),
    _cap(
        "create_slug",
        "Create a slug record and get a URL to upload the slug archive to.",
        {
            "app": _APP_REF,
            "process_types": _obj(
                'Map of process type to command, e.g. {"web": "./bin/web"}.',
                additionalProperties={"type": "string"},
            ),
            "buildpack_provided_description": _str(
                "Optional language label (e.g. Ruby/Rack)."
            ),
            "checksum": _str("Optional slug checksum, e.g. SHA256:abc123."),
            "commit": _str("Optional commit identifier (e.g. a git SHA)."),
            "commit_description": _str("Optional commit message."),
            "stack": _str("Optional stack name or UUID, from list_stacks."),
        },
        required=("app", "process_types"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "create_source",
        "Get a pair of URLs to upload a source tarball and use it in create_build.",
        {},
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_oci_image",
        "Fetch OCI image metadata for an app.",
        {
            "app": _APP_REF,
            "oci_image": _str("OCI image UUID or digest, from create_oci_image."),
        },
        required=("app", "oci_image"),
    ),
    _cap(
        "create_oci_image",
        "Register an OCI image for an app so it can be released.",
        {
            "app": _APP_REF,
            "architecture": _str("Build architecture (e.g. arm64)."),
            "base_image_name": _str(
                "Base image the OCI image was built on (e.g. heroku/heroku:24)."
            ),
            "base_top_layer": _str("Digest of the top layer of the base image."),
            "buildpacks": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Optional buildpacks used, each with id, version, homepage.",
            },
            "commit": _str("Optional commit identifier (e.g. a git SHA)."),
            "commit_description": _str("Optional commit message."),
            "digest": _str("Image digest, e.g. sha256:abc123."),
            "image_repo": _str("Registry repository that stores the image."),
            "process_types": _obj(
                "Map of process type to its name, command and working_dir."
            ),
            "stack": _str("Optional stack name or UUID, from list_stacks."),
        },
        required=("app",),
        scopes=("write",),
        destructive=True,
    ),
]


# ---- add-ons ---------------------------------------------------------------

_ADDON_REF = _ref(
    "Add-on name or UUID. Pick from list_all_addons results.",
    "list_all_addons",
    "$.addons[*].id",
    "$.addons[*].name",
)
_ATTACHMENT_REF = _ref(
    "Add-on attachment UUID. Pick from list_addon_attachments results.",
    "list_addon_attachments",
    "$.attachments[*].id",
    "$.attachments[*].name",
)
_ADDON_SERVICE_REF = _ref(
    "Add-on service name or UUID (e.g. heroku-postgresql). Pick from list_addon_services.",
    "list_addon_services",
    "$.addon_services[*].name",
)

CAPABILITIES += [
    _cap(
        "list_all_addons",
        "List every add-on the token can see, across apps.",
        {"range": _RANGE},
    ),
    _cap("get_addon", "Fetch one add-on.", {"addon": _ADDON_REF}, required=("addon",)),
    _cap(
        "get_app_addon",
        "Fetch one add-on in the context of an app.",
        {
            "app": _APP_REF,
            "addon": _ref(
                "Add-on name or UUID. Pick from list_addons results.",
                "list_addons",
                "$.addons[*].id",
                "$.addons[*].name",
                app="app",
            ),
        },
        required=("app", "addon"),
    ),
    _cap(
        "update_addon",
        "Change an add-on's plan or rename it.",
        {
            "app": _APP_REF,
            "addon": _ref(
                "Add-on name or UUID. Pick from list_addons results.",
                "list_addons",
                "$.addons[*].id",
                "$.addons[*].name",
                app="app",
            ),
            "plan": _str(
                "Target plan as service:plan (e.g. heroku-postgresql:standard-0)."
            ),
            "name": _str("Optional new globally unique add-on name."),
        },
        required=("app", "addon", "plan"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_user_addons",
        "List add-ons owned by a user's personal apps.",
        {"user": _USER_REF, "range": _RANGE},
        required=("user",),
    ),
    _cap(
        "resolve_addon",
        "Find add-ons matching a name, optionally scoped to an app or service.",
        {
            "addon": _str("Add-on or attachment name to look up (e.g. DATABASE)."),
            "app": _str("Optional app name to scope the lookup, from list_apps."),
            "addon_service": _str(
                "Optional service name to scope the lookup (e.g. heroku-postgresql)."
            ),
        },
        required=("addon",),
    ),
    _cap(
        "get_addon_config",
        "List an add-on's config entries. Values are masked.",
        {"addon": _ADDON_REF, "range": _RANGE},
        required=("addon",),
        scopes=("read-protected",),
    ),
    _cap(
        "list_addon_attachments",
        "List every add-on attachment the token can see.",
        {"range": _RANGE},
    ),
    _cap(
        "get_addon_attachment",
        "Fetch one add-on attachment.",
        {"attachment": _ATTACHMENT_REF},
        required=("attachment",),
    ),
    _cap(
        "create_addon_attachment",
        "Attach an existing add-on to another app.",
        {
            "addon": _ADDON_REF,
            "app": _APP_REF,
            "name": _str(
                "Optional attachment name; sets the config var prefix (e.g. DATABASE)."
            ),
            "namespace": _str(
                "Optional attachment namespace for add-ons that support it."
            ),
            "confirm": _str(
                "App name to confirm an attachment that has billing impact."
            ),
        },
        required=("addon", "app"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_addon_attachment",
        "Detach an add-on from an app. The add-on itself is kept.",
        {"attachment": _ATTACHMENT_REF},
        required=("attachment",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_addon_attachments_for_addon",
        "List the apps an add-on is attached to.",
        {"addon": _ADDON_REF, "range": _RANGE},
        required=("addon",),
    ),
    _cap(
        "list_app_addon_attachments",
        "List add-on attachments on an app.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_app_addon_attachment",
        "Fetch one add-on attachment on an app by name or UUID.",
        {
            "app": _APP_REF,
            "attachment": _ref(
                "Attachment name or UUID. Pick from list_app_addon_attachments results.",
                "list_app_addon_attachments",
                "$.attachments[*].id",
                "$.attachments[*].name",
                app="app",
            ),
        },
        required=("app", "attachment"),
    ),
    _cap(
        "resolve_addon_attachment",
        "Find attachments matching a name, optionally scoped to an app or service.",
        {
            "addon_attachment": _str("Attachment name to look up (e.g. DATABASE)."),
            "app": _str("Optional app name to scope the lookup, from list_apps."),
            "addon_service": _str(
                "Optional service name to scope the lookup (e.g. heroku-redis)."
            ),
        },
        required=("addon_attachment",),
    ),
    _cap(
        "list_addon_services",
        "List add-on services in the marketplace.",
        {"range": _RANGE},
    ),
    _cap(
        "get_addon_service",
        "Fetch one add-on service.",
        {"addon_service": _ADDON_SERVICE_REF},
        required=("addon_service",),
    ),
    _cap(
        "list_addon_plans",
        "List plans for an add-on service with prices.",
        {"addon_service": _ADDON_SERVICE_REF, "range": _RANGE},
        required=("addon_service",),
    ),
    _cap(
        "get_addon_plan",
        "Fetch one plan of an add-on service.",
        {
            "addon_service": _ADDON_SERVICE_REF,
            "plan": _ref(
                "Plan name or UUID. Pick from list_addon_plans results.",
                "list_addon_plans",
                "$.plans[*].name",
                addon_service="addon_service",
            ),
        },
        required=("addon_service", "plan"),
    ),
    _cap(
        "get_plan",
        "Fetch a plan by UUID or service:plan name.",
        {"plan": _str("Plan UUID or service:plan name (e.g. heroku-redis:mini).")},
        required=("plan",),
    ),
    _cap(
        "list_addon_region_capabilities",
        "List which add-on services are available in which regions.",
        {"range": _RANGE},
    ),
    _cap(
        "list_addon_service_region_capabilities",
        "List regions where an add-on service is available.",
        {"addon_service": _ADDON_SERVICE_REF, "range": _RANGE},
        required=("addon_service",),
    ),
    _cap(
        "list_region_addon_capabilities",
        "List add-on services available in a region.",
        {"region": _REGION_REF, "range": _RANGE},
        required=("region",),
    ),
]


# ---- domains, certificates, drains and webhooks ----------------------------

_DOMAIN_REF = _ref(
    "Domain hostname or UUID. Pick from list_domains results.",
    "list_domains",
    "$.domains[*].hostname",
    app="app",
)
_SNI_REF = _ref(
    "SNI endpoint name or UUID. Pick from list_sni_endpoints results.",
    "list_sni_endpoints",
    "$.sni_endpoints[*].name",
    app="app",
)
_LOG_DRAIN_REF = _ref(
    "Log drain UUID, URL or token. Pick from list_log_drains results.",
    "list_log_drains",
    "$.log_drains[*].id",
    "$.log_drains[*].url",
    app="app",
)
_WEBHOOK_REF = _ref(
    "Webhook UUID. Pick from list_app_webhooks results.",
    "list_app_webhooks",
    "$.webhooks[*].id",
    "$.webhooks[*].url",
    app="app",
)
_SIGNALS = {
    "type": "array",
    "items": {"type": "string", "enum": ["traces", "metrics", "logs"]},
    "description": "OpenTelemetry signals to send.",
}
_EXPORTER_TYPE = _str("OTLP exporter protocol.", enum=["otlphttp", "otlp"])
_EXPORTER_ENDPOINT = _str("URL of the OpenTelemetry collector that receives the data.")
_EXPORTER_HEADERS = _obj(
    "Optional HTTP headers for the collector, such as an API key header.",
    additionalProperties={"type": "string"},
)
_WEBHOOK_INCLUDE = _strs(
    "Entity types to notify about (e.g. api:release, api:build, dyno)."
)
_WEBHOOK_LEVEL = _str(
    "notify sends once; sync retries until a 2xx response.", enum=["notify", "sync"]
)
_WEBHOOK_SECRET = _str(
    "Optional secret used to sign deliveries in the Heroku-Webhook-Hmac header."
)
_WEBHOOK_AUTH = _str(
    "Optional Authorization header value Heroku sends with each delivery."
)

CAPABILITIES += [
    _cap(
        "get_domain",
        "Fetch one custom domain with its DNS target and status.",
        {"app": _APP_REF, "domain": _DOMAIN_REF},
        required=("app", "domain"),
    ),
    _cap(
        "update_domain",
        "Bind a domain to an SNI endpoint, or unbind it with null.",
        {
            "app": _APP_REF,
            "domain": _DOMAIN_REF,
            "sni_endpoint": {
                "type": ["string", "null"],
                "description": "SNI endpoint name or UUID from list_sni_endpoints, or null to unbind.",
            },
        },
        required=("app", "domain", "sni_endpoint"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_domain",
        "Remove a custom domain from an app.",
        {"app": _APP_REF, "domain": _DOMAIN_REF},
        required=("app", "domain"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_sni_endpoints",
        "List TLS certificates (SNI endpoints) on an app.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_sni_endpoint",
        "Fetch one SNI endpoint and its certificate details.",
        {"app": _APP_REF, "sni_endpoint": _SNI_REF},
        required=("app", "sni_endpoint"),
    ),
    _cap(
        "create_sni_endpoint",
        "Upload a custom TLS certificate and key to an app.",
        {
            "app": _APP_REF,
            "certificate_chain": _str("PEM certificate chain, leaf certificate first."),
            "private_key": _str("PEM private key that matches the certificate."),
        },
        required=("app", "certificate_chain", "private_key"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_sni_endpoint",
        "Replace the certificate and key on an SNI endpoint.",
        {
            "app": _APP_REF,
            "sni_endpoint": _SNI_REF,
            "certificate_chain": _str(
                "New PEM certificate chain, leaf certificate first."
            ),
            "private_key": _str("PEM private key that matches the new certificate."),
        },
        required=("app", "sni_endpoint", "certificate_chain", "private_key"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_sni_endpoint",
        "Delete an SNI endpoint and its certificate.",
        {"app": _APP_REF, "sni_endpoint": _SNI_REF},
        required=("app", "sni_endpoint"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_log_drains",
        "List log drains on an app. Credentials in drain URLs are redacted.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_log_drain",
        "Fetch one log drain. Credentials in the URL are redacted.",
        {"app": _APP_REF, "log_drain": _LOG_DRAIN_REF},
        required=("app", "log_drain"),
    ),
    _cap(
        "create_log_drain",
        "Send an app's logs to a syslog or HTTPS endpoint.",
        {
            "app": _APP_REF,
            "url": _str(
                "Drain URL, e.g. syslog+tls://logs.example.com:6514 or an HTTPS URL."
            ),
        },
        required=("app", "url"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_log_drain",
        "Remove a log drain from an app.",
        {"app": _APP_REF, "log_drain": _LOG_DRAIN_REF},
        required=("app", "log_drain"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_addon_log_drains",
        "List log drains provided by an add-on.",
        {"addon": _ADDON_REF, "range": _RANGE},
        required=("addon",),
    ),
    _cap(
        "update_addon_log_drain",
        "Change the URL of an add-on's log drain.",
        {
            "addon": _ADDON_REF,
            "log_drain": _str(
                "Log drain UUID, URL or token, from list_addon_log_drains."
            ),
            "url": _str("New drain URL for the add-on."),
        },
        required=("addon", "log_drain", "url"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "create_telemetry_drain",
        "Send OpenTelemetry data from an app or space to a collector.",
        {
            "owner_type": _str(
                "Kind of resource that owns the drain.", enum=["app", "space"]
            ),
            "owner_id": _str(
                "UUID of the app or space, from list_apps or list_spaces."
            ),
            "signals": _SIGNALS,
            "exporter_type": _EXPORTER_TYPE,
            "endpoint": _EXPORTER_ENDPOINT,
            "headers": _EXPORTER_HEADERS,
        },
        required=("owner_type", "owner_id", "signals", "exporter_type", "endpoint"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_app_telemetry_drains",
        "List telemetry drains on an app. Exporter header values are masked.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_telemetry_drain",
        "Fetch one telemetry drain. Exporter header values are masked.",
        {
            "telemetry_drain": _str(
                "Telemetry drain UUID, from list_app_telemetry_drains or list_space_telemetry_drains."
            )
        },
        required=("telemetry_drain",),
    ),
    _cap(
        "update_telemetry_drain",
        "Change the signals or exporter of a telemetry drain.",
        {
            "telemetry_drain": _str(
                "Telemetry drain UUID, from list_app_telemetry_drains."
            ),
            "signals": _SIGNALS,
            "exporter_type": _EXPORTER_TYPE,
            "endpoint": _EXPORTER_ENDPOINT,
            "headers": _EXPORTER_HEADERS,
        },
        required=("telemetry_drain",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_telemetry_drain",
        "Delete a telemetry drain.",
        {
            "telemetry_drain": _str(
                "Telemetry drain UUID, from list_app_telemetry_drains."
            )
        },
        required=("telemetry_drain",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_app_webhooks",
        "List webhook subscriptions on an app.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_app_webhook",
        "Fetch one webhook subscription.",
        {"app": _APP_REF, "webhook_id": _WEBHOOK_REF},
        required=("app", "webhook_id"),
    ),
    _cap(
        "create_app_webhook",
        "Subscribe a URL to app events such as releases, builds and dyno changes.",
        {
            "app": _APP_REF,
            "url": _str("HTTPS URL that receives webhook deliveries."),
            "include": _WEBHOOK_INCLUDE,
            "level": _WEBHOOK_LEVEL,
            "secret": _WEBHOOK_SECRET,
            "authorization": _WEBHOOK_AUTH,
        },
        required=("app", "url", "include", "level"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_app_webhook",
        "Change a webhook subscription's URL, entities, level or secret.",
        {
            "app": _APP_REF,
            "webhook_id": _WEBHOOK_REF,
            "url": _str("New HTTPS URL that receives webhook deliveries."),
            "include": _WEBHOOK_INCLUDE,
            "level": _WEBHOOK_LEVEL,
            "secret": _WEBHOOK_SECRET,
            "authorization": _WEBHOOK_AUTH,
        },
        required=("app", "webhook_id"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_app_webhook",
        "Delete a webhook subscription.",
        {"app": _APP_REF, "webhook_id": _WEBHOOK_REF},
        required=("app", "webhook_id"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_app_webhook_deliveries",
        "List recent webhook delivery attempts for an app.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_app_webhook_delivery",
        "Fetch one webhook delivery with its last attempt result.",
        {
            "app": _APP_REF,
            "delivery_id": _ref(
                "Delivery UUID. Pick from list_app_webhook_deliveries results.",
                "list_app_webhook_deliveries",
                "$.deliveries[*].id",
                "$.deliveries[*].status",
                app="app",
            ),
        },
        required=("app", "delivery_id"),
    ),
    _cap(
        "list_app_webhook_events",
        "List recent webhook events generated for an app.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_app_webhook_event",
        "Fetch one webhook event with its payload.",
        {
            "app": _APP_REF,
            "event_id": _ref(
                "Event UUID. Pick from list_app_webhook_events results.",
                "list_app_webhook_events",
                "$.events[*].id",
                "$.events[*].include",
                app="app",
            ),
        },
        required=("app", "event_id"),
    ),
]


# ---- collaborators, account, billing and OAuth -----------------------------

_COLLABORATOR_REF = _ref(
    "Collaborator email or UUID. Pick from list_collaborators results.",
    "list_collaborators",
    "$.collaborators[*].user.email",
    app="app",
)
_ACCOUNT_FEATURE_REF = _ref(
    "Account feature name or UUID. Pick from list_account_features results.",
    "list_account_features",
    "$.features[*].name",
)
_AUTHORIZATION_REF = _ref(
    "OAuth authorization UUID. Pick from list_oauth_authorizations results.",
    "list_oauth_authorizations",
    "$.authorizations[*].id",
    "$.authorizations[*].description",
)
_CLIENT_REF = _ref(
    "OAuth client UUID. Pick from list_oauth_clients results.",
    "list_oauth_clients",
    "$.clients[*].id",
    "$.clients[*].name",
)
_SESSION_REF = _ref(
    "OAuth session UUID. Pick from list_oauth_sessions results.",
    "list_oauth_sessions",
    "$.sessions[*].id",
    "$.sessions[*].description",
)
_ACCOUNT_FIELDS = {
    "name": _str("Full name shown on the account."),
    "allow_tracking": _bool("Set false to opt out of Heroku usage tracking."),
    "beta": _bool("Set true to opt in to beta features."),
}

CAPABILITIES += [
    _cap(
        "get_collaborator",
        "Fetch one collaborator on an app.",
        {"app": _APP_REF, "collaborator": _COLLABORATOR_REF},
        required=("app", "collaborator"),
    ),
    _cap(
        "add_collaborator",
        "Give a Heroku user access to a personal app.",
        {
            "app": _APP_REF,
            "user": _str("Email or UUID of the Heroku account to add."),
            "silent": _bool("Set true to skip the invitation email."),
        },
        required=("app", "user"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "remove_collaborator",
        "Revoke a collaborator's access to an app.",
        {"app": _APP_REF, "collaborator": _COLLABORATOR_REF},
        required=("app", "collaborator"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_account",
        "Update the authenticated user's name and tracking or beta settings.",
        dict(_ACCOUNT_FIELDS),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "get_user",
        "Fetch a user's account profile by email or UUID.",
        {"user": _USER_REF},
        required=("user",),
        scopes=("global",),
    ),
    _cap(
        "update_user",
        "Update a user's name and tracking or beta settings by email or UUID.",
        {"user": _USER_REF, **_ACCOUNT_FIELDS},
        required=("user",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_account_features",
        "List account-level features and whether each is enabled.",
        {"range": _RANGE},
        scopes=("global",),
    ),
    _cap(
        "get_account_feature",
        "Fetch one account feature.",
        {"feature": _ACCOUNT_FEATURE_REF},
        required=("feature",),
        scopes=("global",),
    ),
    _cap(
        "update_account_feature",
        "Enable or disable an account feature.",
        {
            "feature": _ACCOUNT_FEATURE_REF,
            "enabled": _bool("Set true to enable the feature, false to disable it."),
        },
        required=("feature", "enabled"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_keys",
        "List SSH public keys on the account.",
        {"range": _RANGE},
        scopes=("global",),
    ),
    _cap(
        "get_key",
        "Fetch one SSH public key.",
        {
            "key": _ref(
                "Key UUID or fingerprint. Pick from list_keys results.",
                "list_keys",
                "$.keys[*].id",
                "$.keys[*].comment",
            )
        },
        required=("key",),
        scopes=("global",),
    ),
    _cap(
        "get_rate_limits",
        "Show how many API calls remain in the current rate limit window.",
        {},
        scopes=("global",),
    ),
    _cap(
        "get_account_delinquency",
        "Show whether the account is past due and when it will be suspended.",
        {},
        scopes=("global",),
    ),
    _cap(
        "list_invoices", "List account invoices.", {"range": _RANGE}, scopes=("global",)
    ),
    _cap(
        "get_invoice",
        "Fetch one invoice by number.",
        {
            "invoice": _ref(
                "Invoice number. Pick from list_invoices results.",
                "list_invoices",
                "$.invoices[*].number",
                "$.invoices[*].period_start",
            )
        },
        required=("invoice",),
        scopes=("global",),
    ),
    _cap(
        "get_invoice_address",
        "Fetch the billing address printed on invoices.",
        {},
        scopes=("global",),
    ),
    _cap(
        "update_invoice_address",
        "Set the billing address printed on invoices.",
        {
            "address_1": _str("First address line."),
            "address_2": _str("Second address line."),
            "city": _str("City printed on the invoice address."),
            "state": _str("State or province."),
            "postal_code": _str("Postal or ZIP code."),
            "country": _str("Country name or code."),
            "other": _str("Extra text printed on invoices, such as a VAT number."),
            "use_invoice_address": _bool(
                "Set true to print this address instead of the card address."
            ),
        },
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_credits",
        "List account credits and remaining balances.",
        {"range": _RANGE},
        scopes=("global",),
    ),
    _cap(
        "get_credit",
        "Fetch one account credit.",
        {
            "credit": _ref(
                "Credit UUID. Pick from list_credits results.",
                "list_credits",
                "$.credits[*].id",
                "$.credits[*].title",
            )
        },
        required=("credit",),
        scopes=("global",),
    ),
    _cap(
        "create_credit",
        "Redeem a credit code on the account.",
        {
            "code1": _str("First credit code, as given by Heroku."),
            "code2": _str("Second credit code, if Heroku issued a pair."),
        },
        required=("code1",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "get_user_preferences",
        "Fetch the authenticated user's dashboard preferences.",
        {},
        scopes=("global",),
    ),
    _cap(
        "update_user_preferences",
        "Update the authenticated user's timezone, default team or dismissed banners.",
        {
            "timezone": _str("IANA timezone name (e.g. Europe/Copenhagen)."),
            "default_organization": _str(
                "Default team name for new apps, from list_teams."
            ),
            "dismissed_getting_started": _bool("Hide the getting started banner."),
            "dismissed_github_banner": _bool("Hide the GitHub banner."),
            "dismissed_org_access_controls": _bool(
                "Hide the team access controls banner."
            ),
            "dismissed_org_wizard_notification": _bool(
                "Hide the team wizard notification."
            ),
            "dismissed_pipelines_banner": _bool("Hide the pipelines banner."),
            "dismissed_pipelines_github_banner": _bool(
                "Hide the pipelines GitHub banner."
            ),
            "dismissed_pipelines_github_banners": _strs(
                "Pipeline UUIDs whose GitHub banner is hidden."
            ),
            "dismissed_sms_banner": _bool("Hide the SMS banner."),
        },
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_oauth_authorizations",
        "List OAuth authorizations on the account. Token values are removed.",
        {"range": _RANGE},
        scopes=("global",),
    ),
    _cap(
        "get_oauth_authorization",
        "Fetch one OAuth authorization. Token values are removed.",
        {"authorization_id": _AUTHORIZATION_REF},
        required=("authorization_id",),
        scopes=("global",),
    ),
    _cap(
        "delete_oauth_authorization",
        "Revoke an OAuth authorization and its tokens.",
        {"authorization_id": _AUTHORIZATION_REF},
        required=("authorization_id",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_oauth_clients",
        "List OAuth clients registered by the account. Secrets are removed.",
        {"range": _RANGE},
        scopes=("global",),
    ),
    _cap(
        "get_oauth_client",
        "Fetch one OAuth client. The secret is removed.",
        {"client_id": _CLIENT_REF},
        required=("client_id",),
        scopes=("global",),
    ),
    _cap(
        "update_oauth_client",
        "Rename an OAuth client or change its redirect URI.",
        {
            "client_id": _CLIENT_REF,
            "name": _str("New client name."),
            "redirect_uri": _str("New HTTPS redirect URI for the OAuth flow."),
        },
        required=("client_id",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "delete_oauth_client",
        "Delete an OAuth client and revoke its authorizations.",
        {"client_id": _CLIENT_REF},
        required=("client_id",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_oauth_sessions",
        "List OAuth sessions on the account.",
        {"range": _RANGE},
        scopes=("global",),
    ),
    _cap(
        "get_oauth_session",
        "Fetch one OAuth session.",
        {"session_id": _SESSION_REF},
        required=("session_id",),
        scopes=("global",),
    ),
    _cap(
        "delete_oauth_session",
        "End an OAuth session and revoke its tokens.",
        {"session_id": _SESSION_REF},
        required=("session_id",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "revoke_oauth_token",
        "Revoke one OAuth access token by its UUID.",
        {
            "token_id": _str(
                "Token UUID, from the access_token.id of get_oauth_authorization."
            )
        },
        required=("token_id",),
        scopes=("global",),
        destructive=True,
    ),
]


# ---- pipelines, review apps and CI -----------------------------------------

_PIPELINE_REF = _ref(
    "Pipeline UUID. Pick from list_pipelines results.",
    "list_pipelines",
    "$.pipelines[*].id",
    "$.pipelines[*].name",
)
_COUPLING_REF = _ref(
    "Pipeline coupling UUID. Pick from list_pipeline_couplings results.",
    "list_pipeline_couplings",
    "$.couplings[*].id",
    "$.couplings[*].app.id",
)
_STAGE = _str(
    "Pipeline stage the app is coupled to.",
    enum=["test", "review", "development", "staging", "production"],
)
_OWNER_TYPE = _str("Kind of owner.", enum=["team", "user"])
_TEST_RUN_ID = _str("Test run UUID, from list_pipeline_test_runs or create_test_run.")
_REVIEW_APP_CONFIG_FIELDS = {
    "automatic_review_apps": _bool(
        "Set true to create a review app for every new pull request."
    ),
    "destroy_stale_apps": _bool(
        "Set true to delete review apps after stale_days of inactivity."
    ),
    "stale_days": _int(
        "Days without activity before a review app is stale.", minimum=1, maximum=30
    ),
    "wait_for_ci": _bool(
        "Set true to wait for CI to pass before deploying a review app."
    ),
    "base_name": _str("Optional prefix for review app names."),
    "deploy_target_id": _str(
        "Region name (e.g. us) or space UUID where review apps run."
    ),
    "deploy_target_type": _str("Kind of deploy target.", enum=["region", "space"]),
}

CAPABILITIES += [
    _cap("list_pipelines", "List pipelines the token can see.", {"range": _RANGE}),
    _cap(
        "get_pipeline",
        "Fetch one pipeline.",
        {"pipeline": _PIPELINE_REF},
        required=("pipeline",),
    ),
    _cap(
        "create_pipeline",
        "Create a pipeline, optionally owned by a team.",
        {
            "name": _str("Name for the new pipeline, unique within the account."),
            "owner_id": _str(
                "Optional team or user UUID that owns the pipeline, from list_teams."
            ),
            "owner_type": _OWNER_TYPE,
        },
        required=("name",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_pipeline",
        "Rename a pipeline.",
        {"pipeline": _PIPELINE_REF, "name": _str("New pipeline name.")},
        required=("pipeline", "name"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_pipeline",
        "Delete a pipeline. Its apps are kept but uncoupled.",
        {"pipeline": _PIPELINE_REF},
        required=("pipeline",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "transfer_pipeline",
        "Move a pipeline to another team or user.",
        {
            "pipeline": _PIPELINE_REF,
            "owner_id": _str("UUID of the team or user that will own the pipeline."),
            "owner_type": _OWNER_TYPE,
        },
        required=("pipeline", "owner_id", "owner_type"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_pipeline_stack",
        "Show the default stack for apps created in a pipeline.",
        {"pipeline": _PIPELINE_REF},
        required=("pipeline",),
    ),
    _cap(
        "list_pipeline_couplings", "List app-to-pipeline couplings.", {"range": _RANGE}
    ),
    _cap(
        "list_pipeline_couplings_for_pipeline",
        "List the apps in a pipeline and their stages.",
        {"pipeline": _PIPELINE_REF, "range": _RANGE},
        required=("pipeline",),
    ),
    _cap(
        "list_my_pipeline_couplings",
        "List pipeline couplings for apps the authenticated user can access.",
        {"range": _RANGE},
    ),
    _cap(
        "get_pipeline_coupling",
        "Fetch one pipeline coupling.",
        {"coupling": _COUPLING_REF},
        required=("coupling",),
    ),
    _cap(
        "get_app_pipeline_coupling",
        "Show which pipeline and stage an app belongs to.",
        {"app": _APP_REF},
        required=("app",),
    ),
    _cap(
        "create_pipeline_coupling",
        "Add an app to a pipeline at a stage.",
        {"app": _APP_REF, "pipeline": _PIPELINE_REF, "stage": _STAGE},
        required=("app", "pipeline", "stage"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_pipeline_coupling",
        "Move an app to a different pipeline stage.",
        {"coupling": _COUPLING_REF, "stage": _STAGE},
        required=("coupling", "stage"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_pipeline_coupling",
        "Remove an app from its pipeline.",
        {"coupling": _COUPLING_REF},
        required=("coupling",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_pipeline_latest_builds",
        "List the latest build of each app in a pipeline.",
        {"pipeline": _PIPELINE_REF, "range": _RANGE},
        required=("pipeline",),
    ),
    _cap(
        "list_pipeline_latest_deployments",
        "List the latest deployment of each app in a pipeline.",
        {"pipeline": _PIPELINE_REF, "range": _RANGE},
        required=("pipeline",),
    ),
    _cap(
        "list_pipeline_latest_releases",
        "List the latest release of each app in a pipeline.",
        {"pipeline": _PIPELINE_REF, "range": _RANGE},
        required=("pipeline",),
    ),
    _cap(
        "create_pipeline_promotion",
        "Promote a source app's slug to downstream apps in its pipeline.",
        {
            "pipeline": _PIPELINE_REF,
            "source_app_id": _str(
                "UUID of the app to promote from, from list_pipeline_couplings_for_pipeline."
            ),
            "source_release_id": _str(
                "Optional release UUID to promote instead of the current one."
            ),
            "target_app_ids": _strs(
                "UUIDs of the apps to promote to, from list_pipeline_couplings_for_pipeline."
            ),
        },
        required=("pipeline", "source_app_id", "target_app_ids"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_pipeline_promotion",
        "Fetch a promotion's status.",
        {"promotion_id": _str("Promotion UUID returned by create_pipeline_promotion.")},
        required=("promotion_id",),
    ),
    _cap(
        "list_pipeline_promotion_targets",
        "List per-app results of a promotion.",
        {
            "promotion_id": _str(
                "Promotion UUID returned by create_pipeline_promotion."
            ),
            "range": _RANGE,
        },
        required=("promotion_id",),
    ),
    _cap(
        "get_pipeline_config_vars",
        "List config var keys for a pipeline stage (test or review). Values are masked.",
        {"pipeline": _PIPELINE_REF, "stage": _STAGE},
        required=("pipeline", "stage"),
        scopes=("read-protected",),
    ),
    _cap(
        "update_pipeline_config_vars",
        "Set or unset config vars for a pipeline stage. Use null to delete a key.",
        {
            "pipeline": _PIPELINE_REF,
            "stage": _STAGE,
            "vars": {
                "type": "object",
                "additionalProperties": {"type": ["string", "null"]},
                "description": "Map of KEY to string value. Use null to delete a key.",
            },
        },
        required=("pipeline", "stage", "vars"),
        scopes=("write-protected",),
        destructive=True,
    ),
    _cap(
        "list_review_apps",
        "List review apps in a pipeline.",
        {"pipeline": _PIPELINE_REF, "range": _RANGE},
        required=("pipeline",),
    ),
    _cap(
        "get_review_app",
        "Fetch one review app.",
        {"review_app_id": _str("Review app UUID, from list_review_apps.")},
        required=("review_app_id",),
    ),
    _cap(
        "get_app_review_app",
        "Fetch the review app record for an app.",
        {"app": _APP_REF},
        required=("app",),
    ),
    _cap(
        "create_review_app",
        "Create a review app for a branch from a source tarball.",
        {
            "pipeline": _PIPELINE_REF,
            "branch": _str("Git branch the review app is for."),
            "source_url": _str("HTTPS URL of a gzipped tarball of the branch source."),
            "source_version": _str("Optional version label (e.g. a git SHA)."),
            "pr_number": _int("Optional pull request number."),
            "environment": _obj(
                "Optional config vars for the review app.",
                additionalProperties={"type": "string"},
            ),
            "fork_repo_id": _int(
                "Optional GitHub repository id of the fork the PR comes from."
            ),
        },
        required=("pipeline", "branch", "source_url"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_review_app",
        "Delete a review app and its app.",
        {"review_app_id": _str("Review app UUID, from list_review_apps.")},
        required=("review_app_id",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_review_app_config",
        "Fetch review app settings for a pipeline.",
        {"pipeline": _PIPELINE_REF},
        required=("pipeline",),
    ),
    _cap(
        "enable_review_app_config",
        "Turn on review apps for a pipeline connected to a GitHub repo.",
        {
            "pipeline": _PIPELINE_REF,
            "repo": _str("GitHub repository as owner/name connected to the pipeline."),
            **_REVIEW_APP_CONFIG_FIELDS,
        },
        required=("pipeline", "repo"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_review_app_config",
        "Change review app settings for a pipeline.",
        {"pipeline": _PIPELINE_REF, **_REVIEW_APP_CONFIG_FIELDS},
        required=("pipeline",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "disable_review_app_config",
        "Turn off review apps for a pipeline.",
        {"pipeline": _PIPELINE_REF},
        required=("pipeline",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "create_test_run",
        "Start a Heroku CI test run for a commit.",
        {
            "pipeline": _PIPELINE_REF,
            "commit_branch": _str("Branch the commit is on."),
            "commit_message": _str(
                "Commit message shown on the test run in the CI UI."
            ),
            "commit_sha": _str("Commit SHA to test."),
            "source_blob_url": _str(
                "HTTPS URL of a gzipped tarball of the source at that commit."
            ),
            "debug": _bool("Set true to start a debug run you can attach to."),
            "organization": _str(
                "Optional team name that pays for the run, from list_teams."
            ),
        },
        required=(
            "pipeline",
            "commit_branch",
            "commit_message",
            "commit_sha",
            "source_blob_url",
        ),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_test_run",
        "Fetch one CI test run.",
        {"test_run_id": _TEST_RUN_ID},
        required=("test_run_id",),
    ),
    _cap(
        "update_test_run",
        "Set a CI test run's status, for example to cancel it.",
        {
            "test_run_id": _TEST_RUN_ID,
            "status": _str(
                "Status to set; use cancelled to stop the run.",
                enum=[
                    "pending",
                    "cancelled",
                    "creating",
                    "building",
                    "running",
                    "succeeded",
                    "failed",
                    "errored",
                    "debugging",
                ],
            ),
            "message": _str("Status message shown with the run."),
        },
        required=("test_run_id", "status", "message"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_pipeline_test_runs",
        "List CI test runs for a pipeline.",
        {"pipeline": _PIPELINE_REF, "range": _RANGE},
        required=("pipeline",),
    ),
    _cap(
        "get_pipeline_test_run",
        "Fetch a CI test run by its number in a pipeline.",
        {
            "pipeline": _PIPELINE_REF,
            "number": _int("Test run number, from list_pipeline_test_runs.", minimum=1),
        },
        required=("pipeline", "number"),
    ),
    _cap(
        "list_test_cases",
        "List test cases reported by a CI test run.",
        {"test_run_id": _TEST_RUN_ID, "range": _RANGE},
        required=("test_run_id",),
    ),
    _cap(
        "list_test_nodes",
        "List the parallel nodes of a CI test run and their status.",
        {"test_run_id": _TEST_RUN_ID, "range": _RANGE},
        required=("test_run_id",),
    ),
]


# ---- enterprise accounts ---------------------------------------------------

_ENTERPRISE_REF = _ref(
    "Enterprise account name or UUID. Pick from list_enterprise_accounts results.",
    "list_enterprise_accounts",
    "$.enterprise_accounts[*].id",
    "$.enterprise_accounts[*].name",
)
_ENTERPRISE_MEMBER_REF = _ref(
    "Member email or UUID. Pick from list_enterprise_members results.",
    "list_enterprise_members",
    "$.members[*].user.email",
    enterprise_account="enterprise_account",
)
_ENTERPRISE_PERMISSIONS = {
    "type": "array",
    "items": {"type": "string", "enum": ["view", "create", "manage", "billing"]},
    "description": "Enterprise permissions to grant.",
}
_USAGE_START = _str("First day or month to report, as YYYY-MM-DD or YYYY-MM.")
_USAGE_END = _str("Optional last day or month to report, same format as start.")

CAPABILITIES += [
    _cap(
        "list_enterprise_accounts",
        "List enterprise accounts the user belongs to.",
        {"range": _RANGE},
        scopes=("global",),
    ),
    _cap(
        "get_enterprise_account",
        "Fetch one enterprise account.",
        {"enterprise_account": _ENTERPRISE_REF},
        required=("enterprise_account",),
        scopes=("global",),
    ),
    _cap(
        "update_enterprise_account",
        "Rename an enterprise account or restrict member email domains.",
        {
            "enterprise_account": _ENTERPRISE_REF,
            "name": _str("New enterprise account name."),
            "required_email_domains": _strs(
                "Email domains members must use (e.g. example.com)."
            ),
        },
        required=("enterprise_account",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_enterprise_members",
        "List members of an enterprise account and their permissions.",
        {"enterprise_account": _ENTERPRISE_REF, "range": _RANGE},
        required=("enterprise_account",),
        scopes=("global",),
    ),
    _cap(
        "add_enterprise_member",
        "Add a user to an enterprise account.",
        {
            "enterprise_account": _ENTERPRISE_REF,
            "user": _str("Email or UUID of the Heroku account to add."),
            "permissions": _ENTERPRISE_PERMISSIONS,
            "federated": _bool(
                "Set true if the user signs in through the enterprise identity provider."
            ),
        },
        required=("enterprise_account", "user", "permissions"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "update_enterprise_member",
        "Change an enterprise member's permissions.",
        {
            "enterprise_account": _ENTERPRISE_REF,
            "member": _ENTERPRISE_MEMBER_REF,
            "permissions": _ENTERPRISE_PERMISSIONS,
        },
        required=("enterprise_account", "member", "permissions"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "remove_enterprise_member",
        "Remove a member from an enterprise account.",
        {"enterprise_account": _ENTERPRISE_REF, "member": _ENTERPRISE_MEMBER_REF},
        required=("enterprise_account", "member"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "get_enterprise_daily_usage",
        "Report daily dyno, add-on and data usage for an enterprise account.",
        {
            "enterprise_account": _ENTERPRISE_REF,
            "start": _USAGE_START,
            "end": _USAGE_END,
        },
        required=("enterprise_account", "start"),
        scopes=("global",),
    ),
    _cap(
        "get_enterprise_monthly_usage",
        "Report monthly dyno, add-on and data usage for an enterprise account.",
        {
            "enterprise_account": _ENTERPRISE_REF,
            "start": _USAGE_START,
            "end": _USAGE_END,
        },
        required=("enterprise_account", "start"),
        scopes=("global",),
    ),
    _cap(
        "list_enterprise_archives",
        "List monthly audit trail archives for an enterprise account.",
        {"enterprise_account": _ENTERPRISE_REF, "range": _RANGE},
        required=("enterprise_account",),
        scopes=("global",),
    ),
    _cap(
        "get_enterprise_archive",
        "Fetch one monthly audit trail archive with its download URL.",
        {
            "enterprise_account": _ENTERPRISE_REF,
            "year": _int("Archive year, from list_enterprise_archives.", minimum=2000),
            "month": _str(
                "Archive month as two digits (e.g. 03), from list_enterprise_archives."
            ),
        },
        required=("enterprise_account", "year", "month"),
        scopes=("global",),
    ),
    _cap(
        "list_enterprise_events",
        "List audit trail events for one day in an enterprise account.",
        {
            "enterprise_account": _ENTERPRISE_REF,
            "day": _str("Day to list as YYYY-MM-DD. Defaults to today."),
            "order": _str(
                "Sort by event time (asc for oldest first).", enum=["asc", "desc"]
            ),
            "actor": _str("Optional actor email to filter by."),
            "action": _str("Optional action to filter by (e.g. create, destroy)."),
            "type": _str("Optional resource type to filter by (e.g. app, add_on)."),
            "range": _RANGE,
        },
        required=("enterprise_account",),
        scopes=("global",),
    ),
]


# ---- teams -----------------------------------------------------------------

_TEAM_REF = _ref(
    "Team name or UUID. Pick from list_teams results.",
    "list_teams",
    "$.teams[*].name",
)
_TEAM_APP_COLLABORATOR_REF = _ref(
    "Collaborator email or UUID. Pick from list_team_app_collaborators results.",
    "list_team_app_collaborators",
    "$.collaborators[*].user.email",
    app="app",
)
_TEAM_MEMBER_REF = _ref(
    "Member email or UUID. Pick from list_team_members results.",
    "list_team_members",
    "$.members[*].email",
    team="team",
)
_TEAM_ROLE = _str("Role in the team.", enum=["admin", "member", "viewer"])
_INVITATION_ROLE = _str(
    "Role the invitee gets on accepting.",
    enum=["admin", "collaborator", "member", "owner"],
)
_APP_PERMISSIONS = _strs(
    "App permissions such as view, deploy, operate, manage. See list_team_app_permissions."
)
_IDP_FIELDS = {
    "certificate": _str("PEM X.509 certificate of the SAML identity provider."),
    "entity_id": _str("SAML entity ID of the identity provider."),
    "sso_target_url": _str("SAML single sign-on URL of the identity provider."),
    "slo_target_url": _str("Optional SAML single logout URL of the identity provider."),
}
_IDP_REF = _ref(
    "Identity provider UUID. Pick from list_team_identity_providers results.",
    "list_team_identity_providers",
    "$.identity_providers[*].id",
    "$.identity_providers[*].entity_id",
    team="team",
)

CAPABILITIES += [
    _cap("list_teams", "List teams the user belongs to.", {"range": _RANGE}),
    _cap("get_team", "Fetch one team.", {"team": _TEAM_REF}, required=("team",)),
    _cap(
        "create_team",
        "Create a team. Billing details are added later in the Dashboard.",
        {"name": _str("Unique team name.")},
        required=("name",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "update_team",
        "Rename a team or make it the user's default team.",
        {
            "team": _TEAM_REF,
            "name": _str("New team name."),
            "default": _bool("Set true to make this the default team for new apps."),
        },
        required=("team",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "delete_team",
        "Delete a team. The team must have no apps.",
        {"team": _TEAM_REF},
        required=("team",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_enterprise_teams",
        "List teams in an enterprise account.",
        {"enterprise_account": _ENTERPRISE_REF, "range": _RANGE},
        required=("enterprise_account",),
        scopes=("global",),
    ),
    _cap(
        "create_enterprise_team",
        "Create a team inside an enterprise account.",
        {"enterprise_account": _ENTERPRISE_REF, "name": _str("Unique team name.")},
        required=("enterprise_account", "name"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_team_apps",
        "List apps owned by a team.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "create_team_app",
        "Create an app owned by a team, optionally inside a private space.",
        {
            "name": _str("App name. Optional; Heroku generates one if omitted."),
            "team": _TEAM_REF,
            "region": _str("Region name (e.g. us or eu), from list_regions."),
            "space": _str("Private space name to place the app in, from list_spaces."),
            "stack": _str("Stack name (e.g. heroku-24), from list_stacks."),
            "locked": _bool("Set true so only team admins can join the app."),
            "personal": _bool(
                "Set true to create the app in the user's personal account."
            ),
            "internal_routing": _bool(
                "Set true to route only inside the private space."
            ),
        },
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_team_app",
        "Fetch one team app.",
        {"app": _APP_REF},
        required=("app",),
    ),
    _cap(
        "lock_team_app",
        "Lock or unlock a team app so only admins can join it.",
        {
            "app": _APP_REF,
            "locked": _bool("Set true to lock the app, false to unlock it."),
        },
        required=("app", "locked"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "transfer_team_app",
        "Transfer a team app to another team or to a user account.",
        {
            "app": _APP_REF,
            "owner": _str(
                "Team name from list_teams, or email or UUID of a user account."
            ),
        },
        required=("app", "owner"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_team_app_collaborators",
        "List collaborators on a team app with their permissions.",
        {"app": _APP_REF, "range": _RANGE},
        required=("app",),
    ),
    _cap(
        "get_team_app_collaborator",
        "Fetch one collaborator on a team app.",
        {"app": _APP_REF, "collaborator": _TEAM_APP_COLLABORATOR_REF},
        required=("app", "collaborator"),
    ),
    _cap(
        "add_team_app_collaborator",
        "Give a user access to a team app with chosen permissions.",
        {
            "app": _APP_REF,
            "user": _str("Email or UUID of the Heroku account to add."),
            "permissions": _APP_PERMISSIONS,
            "silent": _bool("Set true to skip the invitation email."),
        },
        required=("app", "user"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_team_app_collaborator",
        "Change a team app collaborator's permissions.",
        {
            "app": _APP_REF,
            "collaborator": _TEAM_APP_COLLABORATOR_REF,
            "permissions": _APP_PERMISSIONS,
        },
        required=("app", "collaborator", "permissions"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "remove_team_app_collaborator",
        "Revoke a collaborator's access to a team app.",
        {"app": _APP_REF, "collaborator": _TEAM_APP_COLLABORATOR_REF},
        required=("app", "collaborator"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_team_app_permissions",
        "List the app permissions that can be granted on team apps.",
        {"range": _RANGE},
    ),
    _cap(
        "list_team_members",
        "List members of a team and their roles.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "add_team_member",
        "Add a user to a team with a role.",
        {
            "team": _TEAM_REF,
            "email": _str("Email of the Heroku account to add."),
            "role": _TEAM_ROLE,
            "federated": _bool(
                "Set true if the user signs in through the team identity provider."
            ),
        },
        required=("team", "email", "role"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "set_team_member",
        "Add a user to a team, or change their role if already a member.",
        {
            "team": _TEAM_REF,
            "email": _str("Email of the Heroku account."),
            "role": _TEAM_ROLE,
            "federated": _bool(
                "Set true if the user signs in through the team identity provider."
            ),
        },
        required=("team", "email", "role"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "update_team_member",
        "Change an existing team member's role.",
        {
            "team": _TEAM_REF,
            "email": _str("Email of the member, from list_team_members."),
            "role": _TEAM_ROLE,
            "federated": _bool(
                "Set true if the user signs in through the team identity provider."
            ),
        },
        required=("team", "email", "role"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "remove_team_member",
        "Remove a member from a team.",
        {"team": _TEAM_REF, "member": _TEAM_MEMBER_REF},
        required=("team", "member"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_team_member_apps",
        "List the team apps a member can access.",
        {"team": _TEAM_REF, "member": _TEAM_MEMBER_REF, "range": _RANGE},
        required=("team", "member"),
    ),
    _cap(
        "list_team_invitations",
        "List pending invitations to a team.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
        scopes=("global",),
    ),
    _cap(
        "create_team_invitation",
        "Invite someone to a team by email.",
        {
            "team": _TEAM_REF,
            "email": _str("Email address to invite."),
            "role": _INVITATION_ROLE,
        },
        required=("team", "email", "role"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "revoke_team_invitation",
        "Cancel a pending team invitation.",
        {
            "team": _TEAM_REF,
            "invitation": _ref(
                "Invitation UUID. Pick from list_team_invitations results.",
                "list_team_invitations",
                "$.invitations[*].id",
                "$.invitations[*].user.email",
                team="team",
            ),
        },
        required=("team", "invitation"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "get_team_invitation",
        "Look up a team invitation by the token from the invitation email.",
        {"invitation_token": _str("Invitation token from the invitation email link.")},
        required=("invitation_token",),
        scopes=("global",),
    ),
    _cap(
        "accept_team_invitation",
        "Accept a team invitation as the authenticated user.",
        {"invitation_token": _str("Invitation token from the invitation email link.")},
        required=("invitation_token",),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_team_invoices",
        "List a team's invoices.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
        scopes=("global",),
    ),
    _cap(
        "get_team_invoice",
        "Fetch one team invoice by number.",
        {
            "team": _TEAM_REF,
            "invoice": _ref(
                "Invoice number. Pick from list_team_invoices results.",
                "list_team_invoices",
                "$.invoices[*].number",
                "$.invoices[*].period_start",
                team="team",
            ),
        },
        required=("team", "invoice"),
        scopes=("global",),
    ),
    _cap(
        "get_team_daily_usage",
        "Report a team's daily dyno, add-on and data usage.",
        {"team": _TEAM_REF, "start": _USAGE_START, "end": _USAGE_END},
        required=("team", "start"),
        scopes=("global",),
    ),
    _cap(
        "get_team_monthly_usage",
        "Report a team's monthly dyno, add-on and data usage.",
        {"team": _TEAM_REF, "start": _USAGE_START, "end": _USAGE_END},
        required=("team", "start"),
        scopes=("global",),
    ),
    _cap(
        "get_team_delinquency",
        "Show whether a team is past due and when it will be suspended.",
        {"team": _TEAM_REF},
        required=("team",),
        scopes=("global",),
    ),
    _cap(
        "list_team_features",
        "List team features and whether each is enabled.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "get_team_feature",
        "Fetch one team feature.",
        {
            "team": _TEAM_REF,
            "feature": _ref(
                "Team feature name or UUID. Pick from list_team_features results.",
                "list_team_features",
                "$.features[*].name",
                team="team",
            ),
        },
        required=("team", "feature"),
    ),
    _cap(
        "get_team_preferences",
        "Fetch a team's preferences.",
        {"team": _TEAM_REF},
        required=("team",),
    ),
    _cap(
        "update_team_preferences",
        "Turn add-on service restrictions on or off for a team.",
        {
            "team": _TEAM_REF,
            "addons_controls": _bool(
                "Set true to enforce the team's allowed add-on services list."
            ),
        },
        required=("team", "addons_controls"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_team_spaces",
        "List private spaces owned by a team.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "list_team_permissions",
        "List the app permissions each team member has.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "list_team_identity_providers",
        "List SAML identity providers configured for a team.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
        scopes=("global",),
    ),
    _cap(
        "create_team_identity_provider",
        "Configure SAML single sign-on for a team.",
        {"team": _TEAM_REF, **_IDP_FIELDS},
        required=("team", "certificate", "entity_id", "sso_target_url"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "update_team_identity_provider",
        "Change a team's SAML identity provider settings.",
        {"team": _TEAM_REF, "identity_provider": _IDP_REF, **_IDP_FIELDS},
        required=("team", "identity_provider"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "delete_team_identity_provider",
        "Remove a team's SAML identity provider.",
        {"team": _TEAM_REF, "identity_provider": _IDP_REF},
        required=("team", "identity_provider"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_team_addons",
        "List add-ons on a team's apps.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "list_team_allowed_addon_services",
        "List add-on services a team allows its members to install.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "add_team_allowed_addon_service",
        "Allow an add-on service for a team.",
        {"team": _TEAM_REF, "addon_service": _ADDON_SERVICE_REF},
        required=("team", "addon_service"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "remove_team_allowed_addon_service",
        "Remove an add-on service from a team's allowed list.",
        {
            "team": _TEAM_REF,
            "allowed_addon_service": _ref(
                "Allowed service UUID or name. Pick from list_team_allowed_addon_services.",
                "list_team_allowed_addon_services",
                "$.allowed_addon_services[*].id",
                "$.allowed_addon_services[*].addon_service.name",
                team="team",
            ),
        },
        required=("team", "allowed_addon_service"),
        scopes=("global",),
        destructive=True,
    ),
    _cap(
        "list_team_pipeline_couplings",
        "List pipeline couplings for a team's apps.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
    _cap(
        "list_team_generations",
        "List platform generations available to a team.",
        {"team": _TEAM_REF, "range": _RANGE},
        required=("team",),
    ),
]


# ---- private spaces and networking -----------------------------------------

_SPACE_REF = _ref(
    "Private space name or UUID. Pick from list_spaces results.",
    "list_spaces",
    "$.spaces[*].name",
)
_SPACE_MEMBER_REF = _ref(
    "Member email or UUID. Pick from list_space_members results.",
    "list_space_members",
    "$.members[*].user.email",
    space="space",
)
_PEERING_REF = _ref(
    "AWS peering connection ID (pcx-...). Pick from list_space_peerings results.",
    "list_space_peerings",
    "$.peerings[*].pcx_id",
    space="space",
)
_VPN_REF = _ref(
    "VPN connection name or UUID. Pick from list_vpn_connections results.",
    "list_vpn_connections",
    "$.vpn_connections[*].id",
    "$.vpn_connections[*].name",
    space="space",
)
_CIDRS = _strs("CIDR blocks routed over the VPN (e.g. 172.16.0.0/16).")

CAPABILITIES += [
    _cap("list_spaces", "List private spaces the token can see.", {"range": _RANGE}),
    _cap(
        "get_space",
        "Fetch one private space.",
        {"space": _SPACE_REF},
        required=("space",),
    ),
    _cap(
        "create_space",
        "Create a private space for a team. Billed while it exists.",
        {
            "name": _str("Unique space name."),
            "team": _TEAM_REF,
            "region": _str(
                "Region name (e.g. virginia or frankfurt), from list_regions."
            ),
            "shield": _bool(
                "Set true to create a Shield space with stricter compliance controls."
            ),
            "cidr": _str(
                "Optional RFC1918 CIDR for the space's dynos (e.g. 10.0.0.0/16)."
            ),
            "data_cidr": _str("Optional RFC1918 CIDR for the space's data services."),
            "log_drain_url": _str("Optional URL that receives space-level logs."),
            "generation": _str(
                "Optional platform generation name (e.g. cedar or fir), from list_generations."
            ),
        },
        required=("name", "team"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_space",
        "Rename a private space.",
        {"space": _SPACE_REF, "name": _str("New space name.")},
        required=("space", "name"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_space",
        "Delete a private space. The space must have no apps.",
        {"space": _SPACE_REF},
        required=("space",),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "transfer_space",
        "Move a private space to another team.",
        {
            "space": _SPACE_REF,
            "new_owner": _str(
                "Name of the team to receive the space, from list_teams."
            ),
        },
        required=("space", "new_owner"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_space_members",
        "List users with access to a private space and their permissions.",
        {"space": _SPACE_REF, "range": _RANGE},
        required=("space",),
    ),
    _cap(
        "get_space_member",
        "Fetch one user's permissions in a private space.",
        {"space": _SPACE_REF, "user": _SPACE_MEMBER_REF},
        required=("space", "user"),
    ),
    _cap(
        "update_space_member",
        "Set a user's permissions in a private space.",
        {
            "space": _SPACE_REF,
            "user": _SPACE_MEMBER_REF,
            "permissions": _strs("Permission names to grant (e.g. create_apps)."),
        },
        required=("space", "user", "permissions"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_space_nat",
        "Show the outbound NAT IP addresses of a private space.",
        {"space": _SPACE_REF},
        required=("space",),
    ),
    _cap(
        "get_space_topology",
        "Show the dyno and process topology of a private space.",
        {"space": _SPACE_REF},
        required=("space",),
    ),
    _cap(
        "get_space_inbound_ruleset",
        "Fetch the current inbound IP rules of a private space.",
        {"space": _SPACE_REF},
        required=("space",),
    ),
    _cap(
        "list_space_inbound_rulesets",
        "List past and current inbound rulesets of a private space.",
        {"space": _SPACE_REF, "range": _RANGE},
        required=("space",),
    ),
    _cap(
        "get_space_inbound_ruleset_version",
        "Fetch one past inbound ruleset of a private space.",
        {
            "space": _SPACE_REF,
            "ruleset_id": _ref(
                "Ruleset UUID. Pick from list_space_inbound_rulesets results.",
                "list_space_inbound_rulesets",
                "$.inbound_rulesets[*].id",
                "$.inbound_rulesets[*].created_at",
                space="space",
            ),
        },
        required=("space", "ruleset_id"),
    ),
    _cap(
        "update_space_inbound_ruleset",
        "Replace the inbound IP rules of a private space.",
        {
            "space": _SPACE_REF,
            "rules": {
                "type": "array",
                "description": "Rules in order. Each has action (allow or deny) and source CIDR.",
                "items": {
                    "type": "object",
                    "required": ["action", "source"],
                    "properties": {
                        "action": {
                            "type": "string",
                            "enum": ["allow", "deny"],
                            "description": "allow or deny.",
                        },
                        "source": {
                            "type": "string",
                            "description": "Source CIDR (e.g. 10.0.0.0/16).",
                        },
                    },
                },
            },
        },
        required=("space", "rules"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "get_space_peering_info",
        "Show the AWS account and VPC details needed to peer with a space.",
        {"space": _SPACE_REF},
        required=("space",),
    ),
    _cap(
        "list_space_peerings",
        "List VPC peering connections of a private space.",
        {"space": _SPACE_REF, "range": _RANGE},
        required=("space",),
    ),
    _cap(
        "get_space_peering",
        "Fetch one VPC peering connection.",
        {"space": _SPACE_REF, "pcx_id": _PEERING_REF},
        required=("space", "pcx_id"),
    ),
    _cap(
        "accept_space_peering",
        "Accept a pending VPC peering request into a private space.",
        {"space": _SPACE_REF, "pcx_id": _PEERING_REF},
        required=("space", "pcx_id"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_space_peering",
        "Delete a VPC peering connection.",
        {"space": _SPACE_REF, "pcx_id": _PEERING_REF},
        required=("space", "pcx_id"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_vpn_connections",
        "List IPsec VPN connections of a private space. Pre-shared keys are removed.",
        {"space": _SPACE_REF, "range": _RANGE},
        required=("space",),
    ),
    _cap(
        "get_vpn_connection",
        "Fetch one VPN connection with tunnel status. Pre-shared keys are removed.",
        {"space": _SPACE_REF, "vpn_connection": _VPN_REF},
        required=("space", "vpn_connection"),
    ),
    _cap(
        "create_vpn_connection",
        "Create an IPsec VPN connection from a private space to your network.",
        {
            "space": _SPACE_REF,
            "name": _str("VPN connection name."),
            "public_ip": _str("Public IPv4 address of your VPN gateway."),
            "routable_cidrs": _CIDRS,
        },
        required=("space", "name", "public_ip", "routable_cidrs"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "update_vpn_connection",
        "Change the CIDR blocks routed over a VPN connection.",
        {"space": _SPACE_REF, "vpn_connection": _VPN_REF, "routable_cidrs": _CIDRS},
        required=("space", "vpn_connection", "routable_cidrs"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "delete_vpn_connection",
        "Delete a VPN connection.",
        {"space": _SPACE_REF, "vpn_connection": _VPN_REF},
        required=("space", "vpn_connection"),
        scopes=("write",),
        destructive=True,
    ),
    _cap(
        "list_space_telemetry_drains",
        "List telemetry drains on a private space. Exporter header values are masked.",
        {"space": _SPACE_REF, "range": _RANGE},
        required=("space",),
    ),
]
