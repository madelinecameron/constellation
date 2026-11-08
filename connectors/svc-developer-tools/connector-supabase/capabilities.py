"""Supabase capability declarations.

Supabase uses ``FlowConnectServer`` with two stored fields: ``project_url``
and the ``service_role_key`` JWT. There are no OAuth scopes; the JWT carries
full project access, so destructive capabilities are flagged
``destructive: True``.
"""

_TABLE = {
    "type": "string",
    "description": "Table or view name in the selected schema.",
    "x-enum-from": "supabase.list_tables",
    "x-enum-value-path": "$.tables[*].name",
    "x-enum-label-path": "$.tables[*].name",
}

_BUCKET = {
    "type": "string",
    "description": "Storage bucket name.",
    "x-enum-from": "supabase.list_buckets",
    "x-enum-value-path": "$.buckets[*].name",
    "x-enum-label-path": "$.buckets[*].name",
}

_SCHEMA = {
    "type": "string",
    "default": "public",
    "description": "Postgres schema name (sent in Accept-Profile or Content-Profile header).",
}

_FILTER = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "PostgREST filters keyed by column, values like 'eq.42' or 'in.(a,b)'.",
}


_OBJECT_PATH = {
    "type": "string",
    "description": "Object key inside the bucket, e.g. 'avatars/u1.png', from list_storage_objects.",
}

_OBJECT_BODY_PROPS = {
    "content": {
        "type": "string",
        "description": "Object body; treated as utf-8 unless content_encoding=base64.",
    },
    "content_encoding": {
        "type": "string",
        "enum": ["utf8", "base64"],
        "default": "utf8",
        "description": "How content is encoded; use base64 for binary files.",
    },
    "content_type": {
        "type": "string",
        "default": "application/octet-stream",
        "description": "MIME type stored with the object, e.g. 'image/png'.",
    },
    "cache_control": {
        "type": "integer",
        "minimum": 0,
        "description": "Cache-Control max-age in seconds served with the object.",
    },
}

_EXPIRES_IN = {
    "type": "integer",
    "minimum": 1,
    "maximum": 604800,
    "description": "URL lifetime in seconds (max 7 days).",
}

_SORT_BY = {
    "type": "object",
    "description": "Sort column and direction for the listing.",
    "properties": {
        "column": {
            "type": "string",
            "enum": ["name", "updated_at", "created_at"],
            "description": "Column to sort by.",
        },
        "order": {
            "type": "string",
            "enum": ["asc", "desc"],
            "description": "Sort direction.",
        },
    },
}

_TRANSFER_PROPS = {
    "bucket": _BUCKET,
    "source_version_id": {
        "type": "string",
        "description": "Version ID of the source object for versioned buckets; latest when omitted.",
    },
    "source_path": {
        "type": "string",
        "description": "Current object key, from list_storage_objects.",
    },
    "destination_path": {
        "type": "string",
        "description": "New object key, e.g. 'archive/report.pdf'.",
    },
    "destination_bucket": {
        "type": "string",
        "description": "Target bucket name from list_buckets; defaults to the source bucket.",
        "x-enum-from": "supabase.list_buckets",
        "x-enum-value-path": "$.buckets[*].name",
        "x-enum-label-path": "$.buckets[*].name",
    },
}

_TRANSFORM = {
    "type": "object",
    "description": "Image resize options; when set the image is rendered on the fly.",
    "properties": {
        "width": {
            "type": "integer",
            "minimum": 1,
            "maximum": 2500,
            "description": "Target width in pixels.",
        },
        "height": {
            "type": "integer",
            "minimum": 1,
            "maximum": 2500,
            "description": "Target height in pixels.",
        },
        "resize": {
            "type": "string",
            "enum": ["cover", "contain", "fill"],
            "description": "How the image fits the target box.",
        },
        "format": {
            "type": "string",
            "enum": ["origin"],
            "description": "Set to 'origin' to keep the source format instead of WebP.",
        },
        "quality": {
            "type": "integer",
            "minimum": 20,
            "maximum": 100,
            "description": "Output quality from 20 to 100.",
        },
    },
}

_VERSION_ID = {
    "type": "string",
    "description": "Object version ID for versioned buckets, from list_storage_objects_v2.",
}

_VERSION_LISTING_PROPS = {
    "noncurrent_versions": {
        "type": "string",
        "enum": ["exclude", "include", "only"],
        "description": "Whether to list previous object versions in versioned buckets.",
    },
    "delete_markers": {
        "type": "string",
        "enum": ["exclude", "include", "only"],
        "description": "Whether to list delete markers in versioned buckets.",
    },
}

_TRANSFORMATIONS_ONLY = {
    "type": "boolean",
    "default": False,
    "description": "Set to true to purge only resized image variants, keeping the original.",
}

_IDEMPOTENCY_KEY = {
    "type": "string",
    "description": "Optional unique key so retries are not applied twice; generated when omitted.",
}

_ANALYTICS_BUCKET = {
    "type": "string",
    "description": "Analytics bucket (Iceberg warehouse) name from list_analytics_buckets.",
    "x-enum-from": "supabase.list_analytics_buckets",
    "x-enum-value-path": "$.buckets[*].name",
    "x-enum-label-path": "$.buckets[*].name",
}

_ICEBERG_NAMESPACE = {
    "type": "string",
    "description": "Iceberg namespace name from list_iceberg_namespaces.",
    "x-enum-from": "supabase.list_iceberg_namespaces",
    "x-enum-value-path": "$.namespaces[*].name",
    "x-enum-label-path": "$.namespaces[*].label",
}

_ICEBERG_TABLE = {
    "type": "string",
    "description": "Iceberg table name from list_iceberg_tables.",
    "x-enum-from": "supabase.list_iceberg_tables",
    "x-enum-value-path": "$.tables[*].name",
    "x-enum-label-path": "$.tables[*].name",
}

_ICEBERG_PAGE_PROPS = {
    "page_size": {
        "type": "integer",
        "minimum": 1,
        "description": "Maximum entries per page; the server defaults to 100.",
    },
    "page_token": {
        "type": "string",
        "description": "next_page_token from the previous page.",
    },
}

_VECTOR_BUCKET = {
    "type": "string",
    "description": "Vector bucket name from list_vector_buckets.",
    "x-enum-from": "supabase.list_vector_buckets",
    "x-enum-value-path": "$.buckets[*].vectorBucketName",
    "x-enum-label-path": "$.buckets[*].vectorBucketName",
}

_VECTOR_INDEX = {
    "type": "string",
    "description": "Vector index name from list_vector_indexes.",
    "x-enum-from": "supabase.list_vector_indexes",
    "x-enum-value-path": "$.indexes[*].indexName",
    "x-enum-label-path": "$.indexes[*].indexName",
}

_VECTOR_KEYS = {
    "type": "array",
    "items": {"type": "string", "minLength": 1, "maxLength": 1024},
    "minItems": 1,
    "description": "Vector keys, as given to put_vectors or returned by list_vectors.",
}

_VECTOR_RETURN_PROPS = {
    "return_data": {
        "type": "boolean",
        "default": False,
        "description": "Set to true to include each vector's float32 values.",
    },
    "return_metadata": {
        "type": "boolean",
        "default": False,
        "description": "Set to true to include each vector's metadata.",
    },
}

_VECTOR_PAGE_PROPS = {
    "max_results": {
        "type": "integer",
        "minimum": 1,
        "maximum": 1000,
        "description": "Maximum entries per page.",
    },
    "next_token": {
        "type": "string",
        "description": "next_token from the previous page.",
    },
}

_VECTOR_LIST_PAGE_PROPS = {
    **_VECTOR_PAGE_PROPS,
    "max_results": {**_VECTOR_PAGE_PROPS["max_results"], "maximum": 500},
}

_PASSWORD_HASH = {
    "type": "string",
    "description": "Existing bcrypt or argon2 hash to import instead of a plain password.",
}

_AUTH_ROLE = {
    "type": "string",
    "description": "Postgres role placed in the user's JWT; defaults to 'authenticated'.",
}

_USER_ID = {
    "type": "string",
    "format": "uuid",
    "description": "Auth user ID from list_auth_users.",
    "x-enum-from": "supabase.list_auth_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].email",
}

_REDIRECT_TO = {
    "type": "string",
    "format": "uri",
    "description": "URL the email link sends the user to; must be in the project's redirect allow list.",
}

_SSO_PROVIDER_ID = {
    "type": "string",
    "format": "uuid",
    "description": "SSO provider ID from list_sso_providers.",
    "x-enum-from": "supabase.list_sso_providers",
    "x-enum-value-path": "$.providers[*].id",
    "x-enum-label-path": "$.providers[*].id",
}

_OAUTH_CLIENT_ID = {
    "type": "string",
    "description": "OAuth client ID from list_oauth_clients.",
    "x-enum-from": "supabase.list_oauth_clients",
    "x-enum-value-path": "$.clients[*].client_id",
    "x-enum-label-path": "$.clients[*].client_name",
}

_CUSTOM_PROVIDER_ID = {
    "type": "string",
    "description": "Provider identifier like 'custom:acme', from list_custom_oauth_providers.",
    "x-enum-from": "supabase.list_custom_oauth_providers",
    "x-enum-value-path": "$.providers[*].identifier",
    "x-enum-label-path": "$.providers[*].name",
}

_PAGE = {
    "type": "integer",
    "minimum": 1,
    "default": 1,
    "description": "Page number, starting at 1.",
}

_PER_PAGE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 1000,
    "default": 50,
    "description": "Results per page.",
}

_SSO_PROPS = {
    "metadata_url": {
        "type": "string",
        "format": "uri",
        "description": "HTTPS URL of the IdP SAML metadata; use this or metadata_xml.",
    },
    "metadata_xml": {
        "type": "string",
        "description": "Raw IdP SAML metadata XML; use this or metadata_url.",
    },
    "domains": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Email domains routed to this IdP, e.g. 'acme.com'.",
    },
    "attribute_mapping": {
        "type": "object",
        "description": "SAML attribute mapping object, e.g. {'keys': {'email': {'name': 'mail'}}}.",
    },
    "name_id_format": {
        "type": "string",
        "enum": ["persistent", "emailAddress", "transient", "unspecified"],
        "description": "SAML NameID format requested from the IdP; kept as is on update when left out.",
    },
    "resource_id": {
        "type": "string",
        "description": "Your own stable identifier for this provider.",
    },
    "disabled": {
        "type": "boolean",
        "description": "Set to true to block sign-ins through this provider.",
    },
}

_GRANT_TYPES = {
    "type": "array",
    "items": {"type": "string", "enum": ["authorization_code", "refresh_token"]},
    "description": "OAuth grant types the client may use.",
}

_AUTH_METHOD = {
    "type": "string",
    "enum": ["none", "client_secret_basic", "client_secret_post"],
    "description": "How the client authenticates at the token endpoint; 'none' for public clients.",
}

_REDIRECT_URIS = {
    "type": "array",
    "items": {"type": "string", "format": "uri"},
    "minItems": 1,
    "description": "Allowed redirect URIs for the client.",
}

_CUSTOM_PROVIDER_PROPS = {
    "name": {
        "type": "string",
        "description": "Display name shown on the sign-in button.",
    },
    "client_id": {
        "type": "string",
        "description": "Client ID issued by the upstream OAuth provider.",
    },
    "client_secret": {
        "type": "string",
        "description": "Client secret issued by the upstream provider; write only, never returned.",
    },
    "acceptable_client_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Extra client IDs accepted in ID token audiences.",
    },
    "scopes": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Scopes requested from the upstream provider.",
    },
    "custom_claims_allowlist": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Upstream claims copied into the user's identity data.",
    },
    "pkce_enabled": {
        "type": "boolean",
        "description": "Set to true to use PKCE with the provider.",
    },
    "attribute_mapping": {
        "type": "object",
        "description": "Maps upstream claims to user fields.",
    },
    "authorization_params": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Extra query params added to the authorize request.",
    },
    "enabled": {
        "type": "boolean",
        "description": "Set to false to hide the provider from sign-in.",
    },
    "email_optional": {
        "type": "boolean",
        "description": "Set to true to allow sign-in when the provider returns no email.",
    },
    "issuer": {
        "type": "string",
        "description": "OIDC issuer URL; OIDC providers only.",
    },
    "discovery_url": {
        "type": "string",
        "format": "uri",
        "description": "OIDC discovery document URL; OIDC providers only.",
    },
    "skip_nonce_check": {
        "type": "boolean",
        "description": "Set to true to skip the OIDC nonce check.",
    },
    "authorization_url": {
        "type": "string",
        "format": "uri",
        "description": "OAuth2 authorize endpoint; OAuth2 providers only.",
    },
    "token_url": {
        "type": "string",
        "format": "uri",
        "description": "OAuth2 token endpoint; OAuth2 providers only.",
    },
    "userinfo_url": {
        "type": "string",
        "format": "uri",
        "description": "OAuth2 userinfo endpoint; OAuth2 providers only.",
    },
    "jwks_uri": {
        "type": "string",
        "format": "uri",
        "description": "JWKS URL used to verify ID tokens.",
    },
}


CAPABILITIES = [
    # ---- data (PostgREST) -------------------------------------------------
    {
        "capability_id": "supabase.query_table",
        "provider": "supabase",
        "description": "Run a PostgREST select against a table or view.",
        "parameter_schema": {
            "type": "object",
            "required": ["table"],
            "properties": {
                "schema": _SCHEMA,
                "table": _TABLE,
                "select": {
                    "type": "string",
                    "default": "*",
                    "description": "PostgREST select clause, e.g. 'id,name,email' or '*'.",
                },
                "filter": _FILTER,
                "order": {
                    "type": "string",
                    "description": "PostgREST order clause, e.g. 'created_at.desc'.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.insert_rows",
        "provider": "supabase",
        "description": "Insert one or many rows into a table.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["table", "rows"],
            "properties": {
                "schema": _SCHEMA,
                "table": _TABLE,
                "rows": {
                    "type": "array",
                    "items": {"type": "object"},
                    "minItems": 1,
                    "description": "Row objects to insert.",
                },
                "upsert": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to use Prefer: resolution=merge-duplicates.",
                },
                "on_conflict": {
                    "type": "string",
                    "description": "Column name(s) for conflict resolution when upsert=true.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_rows",
        "provider": "supabase",
        "description": "Update rows matched by a non-empty PostgREST filter.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["table", "filter", "patch"],
            "properties": {
                "schema": _SCHEMA,
                "table": _TABLE,
                "filter": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "minProperties": 1,
                    "description": "Required filter; the adapter rejects an empty filter.",
                },
                "patch": {
                    "type": "object",
                    "description": "Columns and new values to write.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_rows",
        "provider": "supabase",
        "description": "Delete rows matched by a non-empty filter.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["table", "filter"],
            "properties": {
                "schema": _SCHEMA,
                "table": _TABLE,
                "filter": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "minProperties": 1,
                    "description": "Required filter; the adapter rejects an empty filter.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.call_rpc",
        "provider": "supabase",
        "description": "Invoke a Postgres function via PostgREST. It runs as service_role and may write data.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["function_name"],
            "properties": {
                "schema": _SCHEMA,
                "function_name": {
                    "type": "string",
                    "description": "Function name in the selected schema.",
                    "x-enum-from": "supabase.list_functions",
                    "x-enum-value-path": "$.functions[*].name",
                    "x-enum-label-path": "$.functions[*].name",
                },
                "args": {
                    "type": "object",
                    "description": "Named arguments forwarded to the function.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_tables",
        "provider": "supabase",
        "description": "List tables and views in a schema via the PostgREST OpenAPI doc.",
        "parameter_schema": {
            "type": "object",
            "properties": {"schema": _SCHEMA},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_functions",
        "provider": "supabase",
        "description": "List Postgres functions exposed via PostgREST.",
        "parameter_schema": {
            "type": "object",
            "properties": {"schema": _SCHEMA},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.count_rows",
        "provider": "supabase",
        "description": "Count rows in a table or view matching an optional filter.",
        "parameter_schema": {
            "type": "object",
            "required": ["table"],
            "properties": {
                "schema": _SCHEMA,
                "table": _TABLE,
                "filter": _FILTER,
                "count": {
                    "type": "string",
                    "enum": ["exact", "planned", "estimated"],
                    "default": "exact",
                    "description": "Counting method; planned and estimated are faster on big tables.",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- auth (GoTrue) ----------------------------------------------------
    {
        "capability_id": "supabase.list_auth_users",
        "provider": "supabase",
        "description": "Paginate auth users (GoTrue admin API).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": "Only return users whose email, phone, or name contains this text.",
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 50,
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_auth_user",
        "provider": "supabase",
        "description": "Get a single auth user by ID.",
        "parameter_schema": {
            "type": "object",
            "required": ["user_id"],
            "properties": {"user_id": {"type": "string", "format": "uuid"}},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_auth_user",
        "provider": "supabase",
        "description": "Create an auth user with email or phone, plus optional metadata.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {"type": "string", "format": "email"},
                "phone": {"type": "string"},
                "password": {"type": "string"},
                "email_confirm": {"type": "boolean", "default": False},
                "phone_confirm": {"type": "boolean", "default": False},
                "user_metadata": {"type": "object"},
                "app_metadata": {"type": "object"},
                "id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "UUID to give the new user; generated when omitted.",
                },
                "password_hash": _PASSWORD_HASH,
                "role": _AUTH_ROLE,
                "ban_duration": {
                    "type": "string",
                    "description": "Go duration like '24h' to create the user banned.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_auth_user",
        "provider": "supabase",
        "description": "Update an auth user (password, metadata, or ban duration).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["user_id"],
            "properties": {
                "user_id": {"type": "string", "format": "uuid"},
                "email": {"type": "string", "format": "email"},
                "phone": {"type": "string"},
                "password": {"type": "string"},
                "user_metadata": {"type": "object"},
                "app_metadata": {"type": "object"},
                "ban_duration": {
                    "type": "string",
                    "description": "Go duration like '24h', or 'none' to lift a ban.",
                },
                "role": _AUTH_ROLE,
                "email_confirm": {
                    "type": "boolean",
                    "description": "Set to true to mark the email as confirmed.",
                },
                "phone_confirm": {
                    "type": "boolean",
                    "description": "Set to true to mark the phone as confirmed.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_auth_user",
        "provider": "supabase",
        "description": "Delete an auth user permanently.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["user_id"],
            "properties": {
                "user_id": {"type": "string", "format": "uuid"},
                "should_soft_delete": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to soft delete: the user is anonymized but the row is kept.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.invite_user_by_email",
        "provider": "supabase",
        "description": "Send a passwordless invite email to onboard a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["email"],
            "properties": {
                "email": {"type": "string", "format": "email"},
                "data": {
                    "type": "object",
                    "description": "user_metadata to set on the invited user.",
                },
                "redirect_to": {"type": "string", "format": "uri"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.generate_link",
        "provider": "supabase",
        "description": "Build a signup, invite, magic, recovery, or email-change link without emailing it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["type", "email"],
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "signup",
                        "invite",
                        "magiclink",
                        "recovery",
                        "email_change_current",
                        "email_change_new",
                    ],
                    "description": "Link kind; signup and invite also create the user if missing.",
                },
                "email": {"type": "string", "format": "email"},
                "new_email": {
                    "type": "string",
                    "format": "email",
                    "description": "Required for email_change_current and email_change_new.",
                },
                "password": {"type": "string"},
                "data": {"type": "object"},
                "redirect_to": {"type": "string", "format": "uri"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_auth_user_factors",
        "provider": "supabase",
        "description": "List a user's MFA factors (TOTP, phone, WebAuthn).",
        "parameter_schema": {
            "type": "object",
            "required": ["user_id"],
            "properties": {"user_id": _USER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_auth_user_factor",
        "provider": "supabase",
        "description": "Rename a user's MFA factor or change a phone factor's number.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["user_id", "factor_id"],
            "properties": {
                "user_id": _USER_ID,
                "factor_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "MFA factor ID from list_auth_user_factors.",
                    "x-enum-from": "supabase.list_auth_user_factors",
                    "x-enum-value-path": "$.factors[*].id",
                    "x-enum-label-path": "$.factors[*].friendly_name",
                },
                "friendly_name": {
                    "type": "string",
                    "description": "New display name for the factor.",
                },
                "phone": {
                    "type": "string",
                    "description": "New E.164 phone number; phone factors only.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_auth_user_factor",
        "provider": "supabase",
        "description": "Remove an MFA factor from a user, e.g. after a lost device.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["user_id", "factor_id"],
            "properties": {
                "user_id": _USER_ID,
                "factor_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "MFA factor ID from list_auth_user_factors.",
                    "x-enum-from": "supabase.list_auth_user_factors",
                    "x-enum-value-path": "$.factors[*].id",
                    "x-enum-label-path": "$.factors[*].friendly_name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_auth_user_passkeys",
        "provider": "supabase",
        "description": "List a user's registered passkeys.",
        "parameter_schema": {
            "type": "object",
            "required": ["user_id"],
            "properties": {"user_id": _USER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_auth_user_passkey",
        "provider": "supabase",
        "description": "Delete one of a user's passkeys; they can no longer sign in with it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["user_id", "passkey_id"],
            "properties": {
                "user_id": _USER_ID,
                "passkey_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Passkey ID from list_auth_user_passkeys.",
                    "x-enum-from": "supabase.list_auth_user_passkeys",
                    "x-enum-value-path": "$.passkeys[*].id",
                    "x-enum-label-path": "$.passkeys[*].friendly_name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_auth_audit_logs",
        "provider": "supabase",
        "description": "Page through the Auth audit log (sign-ins, sign-ups, admin changes).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "query": {
                    "type": "string",
                    "pattern": "^(author|action|type):.+$",
                    "description": "Filter as scope:value, e.g. 'action:login' or 'author:a@b.com'.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_sso_providers",
        "provider": "supabase",
        "description": "List SAML SSO identity providers configured for the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_id": {
                    "type": "string",
                    "description": "Only return the provider with this resource_id.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_sso_provider",
        "provider": "supabase",
        "description": "Get one SAML SSO provider with its domains and attribute mapping.",
        "parameter_schema": {
            "type": "object",
            "required": ["provider_id"],
            "properties": {"provider_id": _SSO_PROVIDER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_sso_provider",
        "provider": "supabase",
        "description": "Register a SAML 2.0 identity provider for SSO sign-in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _SSO_PROPS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_sso_provider",
        "provider": "supabase",
        "description": "Update a SAML SSO provider's metadata, domains, or mapping.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["provider_id"],
            "properties": {"provider_id": _SSO_PROVIDER_ID, **_SSO_PROPS},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_sso_provider",
        "provider": "supabase",
        "description": "Delete a SAML SSO provider; its users can no longer sign in through it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["provider_id"],
            "properties": {"provider_id": _SSO_PROVIDER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_oauth_clients",
        "provider": "supabase",
        "description": "List every OAuth client registered with the project's OAuth 2.1 server, newest first.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_oauth_client",
        "provider": "supabase",
        "description": "Get one OAuth client's settings. The client secret is never returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["client_id"],
            "properties": {"client_id": _OAUTH_CLIENT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_oauth_client",
        "provider": "supabase",
        "description": "Register an OAuth client. Secrets are withheld; copy a confidential client's from the dashboard.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["redirect_uris"],
            "properties": {
                "client_name": {
                    "type": "string",
                    "description": "Name shown on the consent screen.",
                },
                "redirect_uris": _REDIRECT_URIS,
                "client_uri": {
                    "type": "string",
                    "format": "uri",
                    "description": "Homepage of the client app.",
                },
                "logo_uri": {
                    "type": "string",
                    "format": "uri",
                    "description": "Logo URL shown on the consent screen.",
                },
                "grant_types": _GRANT_TYPES,
                "client_type": {
                    "type": "string",
                    "enum": ["public", "confidential"],
                    "description": "Confidential clients get a secret; inferred from the auth method if unset.",
                },
                "token_endpoint_auth_method": _AUTH_METHOD,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_oauth_client",
        "provider": "supabase",
        "description": "Update an OAuth client's name, URIs, or grant types.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["client_id"],
            "properties": {
                "client_id": _OAUTH_CLIENT_ID,
                "client_name": {
                    "type": "string",
                    "description": "Name shown on the consent screen.",
                },
                "client_uri": {
                    "type": "string",
                    "format": "uri",
                    "description": "Homepage of the client app.",
                },
                "logo_uri": {
                    "type": "string",
                    "format": "uri",
                    "description": "Logo URL shown on the consent screen.",
                },
                "redirect_uris": _REDIRECT_URIS,
                "grant_types": _GRANT_TYPES,
                "token_endpoint_auth_method": _AUTH_METHOD,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_oauth_client",
        "provider": "supabase",
        "description": "Delete an OAuth client and revoke its access.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["client_id"],
            "properties": {"client_id": _OAUTH_CLIENT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_custom_oauth_providers",
        "provider": "supabase",
        "description": "List custom OAuth2 and OIDC sign-in providers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider_type": {
                    "type": "string",
                    "enum": ["oauth2", "oidc"],
                    "description": "Only return providers of this type.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_custom_oauth_provider",
        "provider": "supabase",
        "description": "Get one custom OAuth2 or OIDC provider. The client secret is never returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["identifier"],
            "properties": {"identifier": _CUSTOM_PROVIDER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_custom_oauth_provider",
        "provider": "supabase",
        "description": "Add a custom OAuth2 or OIDC sign-in provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "provider_type",
                "identifier",
                "name",
                "client_id",
                "client_secret",
            ],
            "properties": {
                "provider_type": {
                    "type": "string",
                    "enum": ["oauth2", "oidc"],
                    "description": "Protocol the upstream provider speaks.",
                },
                "identifier": {
                    "type": "string",
                    "pattern": "^custom:[A-Za-z0-9_-]+$",
                    "description": "Unique identifier like 'custom:acme'; cannot be changed later.",
                },
                **_CUSTOM_PROVIDER_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_custom_oauth_provider",
        "provider": "supabase",
        "description": "Update a custom OAuth2 or OIDC provider's settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["identifier"],
            "properties": {"identifier": _CUSTOM_PROVIDER_ID, **_CUSTOM_PROVIDER_PROPS},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_custom_oauth_provider",
        "provider": "supabase",
        "description": "Delete a custom OAuth2 or OIDC provider; users can no longer sign in with it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["identifier"],
            "properties": {"identifier": _CUSTOM_PROVIDER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_auth_settings",
        "provider": "supabase",
        "description": "Get public Auth settings: enabled providers, signup and autoconfirm flags.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_auth_health",
        "provider": "supabase",
        "description": "Check the Auth service health and version.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.send_magic_link",
        "provider": "supabase",
        "description": "Email a user a magic sign-in link (or OTP code, per the email template).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["email"],
            "properties": {
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Address to send the link to.",
                },
                "create_user": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to sign up the address if no user exists.",
                },
                "data": {
                    "type": "object",
                    "description": "user_metadata applied when create_user makes a new user.",
                },
                "redirect_to": _REDIRECT_TO,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.send_password_recovery",
        "provider": "supabase",
        "description": "Email a user a password reset link.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["email"],
            "properties": {
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Address of the user who needs a reset.",
                },
                "redirect_to": _REDIRECT_TO,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.resend_auth_email",
        "provider": "supabase",
        "description": "Resend a signup confirmation, email change, or phone OTP message.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["type"],
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["signup", "email_change", "sms", "phone_change"],
                    "description": "Which message to resend; signup and email_change need email.",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Recipient address for signup or email_change.",
                },
                "phone": {
                    "type": "string",
                    "description": "Recipient E.164 phone number for sms or phone_change.",
                },
                "redirect_to": _REDIRECT_TO,
            },
        },
        "required_scopes": [],
    },
    # ---- storage ----------------------------------------------------------
    {
        "capability_id": "supabase.list_buckets",
        "provider": "supabase",
        "description": "List Storage buckets in the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum buckets to return; omit for all.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of buckets to skip.",
                },
                "search": {
                    "type": "string",
                    "description": "Only return buckets whose name contains this text.",
                },
                "sort_column": {
                    "type": "string",
                    "enum": ["id", "name", "created_at", "updated_at"],
                    "description": "Column to sort by.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort direction.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_bucket",
        "provider": "supabase",
        "description": "Create a Storage bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {"type": "string"},
                "public": {"type": "boolean", "default": False},
                "file_size_limit": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Per-object size cap in bytes.",
                },
                "allowed_mime_types": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "versioning_status": {
                    "type": "string",
                    "enum": ["DISABLED", "ENABLED"],
                    "description": "Set to ENABLED to keep previous versions of overwritten objects.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_storage_objects",
        "provider": "supabase",
        "description": "List objects under a prefix in a bucket.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {
                "bucket": _BUCKET,
                "prefix": {"type": "string", "default": ""},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "sort_by": {
                    "type": "object",
                    "properties": {
                        "column": {
                            "type": "string",
                            "enum": [
                                "name",
                                "updated_at",
                                "created_at",
                                "last_accessed_at",
                            ],
                        },
                        "order": {
                            "type": "string",
                            "enum": ["asc", "desc"],
                        },
                    },
                },
                "search": {
                    "type": "string",
                    "description": "Only return objects whose name contains this text.",
                },
                "exact_match": {
                    "type": "boolean",
                    "description": "Set to true to only return the object whose key equals prefix.",
                },
                **_VERSION_LISTING_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.upload_storage_object",
        "provider": "supabase",
        "description": "Upload a text or base64-encoded binary object to Storage.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "path", "content"],
            "properties": {
                "bucket": _BUCKET,
                "path": {
                    "type": "string",
                    "description": "Object key within the bucket.",
                },
                "content": {
                    "type": "string",
                    "description": "Object body; treated as utf-8 unless content_encoding=base64.",
                },
                "content_encoding": {
                    "type": "string",
                    "enum": ["utf8", "base64"],
                    "default": "utf8",
                },
                "content_type": {
                    "type": "string",
                    "default": "application/octet-stream",
                },
                "upsert": {"type": "boolean", "default": False},
                "cache_control": _OBJECT_BODY_PROPS["cache_control"],
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.download_storage_object",
        "provider": "supabase",
        "description": "Download an object; returns text or base64 depending on 'as'.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "path"],
            "properties": {
                "bucket": _BUCKET,
                "path": {"type": "string"},
                "as": {
                    "type": "string",
                    "enum": ["text", "base64"],
                    "default": "text",
                },
                "transform": _TRANSFORM,
                "version_id": _VERSION_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_storage_object",
        "provider": "supabase",
        "description": "Delete one or more objects from a bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "paths"],
            "properties": {
                "bucket": _BUCKET,
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.sign_storage_url",
        "provider": "supabase",
        "description": "Generate a time-limited signed URL for an object; signed_url is the full link.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "path", "expires_in"],
            "properties": {
                "bucket": _BUCKET,
                "path": {"type": "string"},
                "expires_in": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 604800,
                    "description": "URL lifetime in seconds (max 7 days).",
                },
                "download": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true so the link makes browsers download the file.",
                },
                "transform": _TRANSFORM,
                "version_id": _VERSION_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_bucket",
        "provider": "supabase",
        "description": "Get a Storage bucket's settings (public flag, size limit, MIME types).",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_bucket",
        "provider": "supabase",
        "description": "Change a bucket's public flag, file size limit, or allowed MIME types.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {
                "bucket": _BUCKET,
                "public": {
                    "type": "boolean",
                    "description": "Set to true to serve objects without auth.",
                },
                "file_size_limit": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Per-object size cap in bytes.",
                },
                "allowed_mime_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "MIME types accepted on upload, e.g. 'image/*'.",
                },
                "versioning_status": {
                    "type": "string",
                    "enum": ["ENABLED", "SUSPENDED"],
                    "description": "Turn object versioning on, or suspend it once enabled.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.empty_bucket",
        "provider": "supabase",
        "description": "Delete every object in a bucket, keeping the bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_bucket",
        "provider": "supabase",
        "description": "Delete an empty Storage bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_storage_objects_v2",
        "provider": "supabase",
        "description": "List objects and folders under a prefix with cursor paging.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {
                "bucket": _BUCKET,
                "prefix": {
                    "type": "string",
                    "default": "",
                    "description": "Key prefix to list under, e.g. 'avatars/'.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum entries per page.",
                },
                "cursor": {
                    "type": "string",
                    "description": "next_cursor from the previous page.",
                },
                "with_delimiter": {
                    "type": "boolean",
                    "default": True,
                    "description": "Set to false to list every nested object instead of folders.",
                },
                "sort_by": _SORT_BY,
                **_VERSION_LISTING_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_storage_object",
        "provider": "supabase",
        "description": "Replace the contents of an existing Storage object.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "path", "content"],
            "properties": {
                "bucket": _BUCKET,
                "path": _OBJECT_PATH,
                **_OBJECT_BODY_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_storage_object_info",
        "provider": "supabase",
        "description": "Get an object's size, MIME type, ETag, and timestamps without downloading it.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "path"],
            "properties": {
                "bucket": _BUCKET,
                "path": _OBJECT_PATH,
                "version_id": _VERSION_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.move_storage_object",
        "provider": "supabase",
        "description": "Move or rename an object, optionally into another bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "source_path", "destination_path"],
            "properties": _TRANSFER_PROPS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.copy_storage_object",
        "provider": "supabase",
        "description": "Copy an object to a new key, optionally in another bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "source_path", "destination_path"],
            "properties": {
                **_TRANSFER_PROPS,
                "copy_metadata": {
                    "type": "boolean",
                    "description": "Set to false to drop the source object's custom metadata.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.sign_storage_urls",
        "provider": "supabase",
        "description": "Generate signed URLs for several objects at once; each signed_url is the full link.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "paths", "expires_in"],
            "properties": {
                "bucket": _BUCKET,
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 1000,
                    "description": "Object keys to sign, from list_storage_objects.",
                },
                "expires_in": _EXPIRES_IN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_signed_upload_url",
        "provider": "supabase",
        "description": "Create a full signed URL and token a client can upload one object to (valid 2 hours).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "path"],
            "properties": {
                "bucket": _BUCKET,
                "path": {
                    "type": "string",
                    "description": "Object key the upload will be written to.",
                },
                "upsert": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to let the upload overwrite an existing object.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_storage_object_versions",
        "provider": "supabase",
        "description": "Permanently delete specific versions of objects in a versioned bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "versions"],
            "properties": {
                "bucket": _BUCKET,
                "versions": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Object versions to delete.",
                    "items": {
                        "type": "object",
                        "required": ["path", "version_id"],
                        "properties": {
                            "path": _OBJECT_PATH,
                            "version_id": _VERSION_ID,
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_bucket_lifecycle",
        "provider": "supabase",
        "description": "Get a bucket's lifecycle rules for expiring old object versions.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.update_bucket_lifecycle",
        "provider": "supabase",
        "description": "Replace a bucket's lifecycle rules that expire noncurrent object versions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "rules"],
            "properties": {
                "bucket": _BUCKET,
                "rules": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "description": "Full rule set; replaces any stored rules.",
                    "items": {
                        "type": "object",
                        "required": ["noncurrent_days"],
                        "properties": {
                            "id": {
                                "type": "string",
                                "description": "Unique rule ID; generated when omitted.",
                            },
                            "status": {
                                "type": "string",
                                "enum": ["Enabled", "Disabled"],
                                "default": "Enabled",
                                "description": "Set to Disabled to keep the rule stored but inactive.",
                            },
                            "noncurrent_days": {
                                "type": "integer",
                                "minimum": 1,
                                "description": "Days a version must be noncurrent before it expires.",
                            },
                            "newer_noncurrent_versions": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 100,
                                "description": "How many newest noncurrent versions to keep regardless of age.",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_bucket_lifecycle",
        "provider": "supabase",
        "description": "Remove all lifecycle rules from a bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.purge_bucket_cache",
        "provider": "supabase",
        "description": "Invalidate the Smart CDN cache for every object in a bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {
                "bucket": _BUCKET,
                "transformations_only": _TRANSFORMATIONS_ONLY,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.purge_storage_object_cache",
        "provider": "supabase",
        "description": "Invalidate the Smart CDN cache for one object.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "path"],
            "properties": {
                "bucket": _BUCKET,
                "path": _OBJECT_PATH,
                "transformations_only": _TRANSFORMATIONS_ONLY,
            },
        },
        "required_scopes": [],
    },
    # ---- storage analytics (iceberg) --------------------------------------
    {
        "capability_id": "supabase.list_analytics_buckets",
        "provider": "supabase",
        "description": "List analytics buckets (Iceberg warehouses) in the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum buckets to return.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of buckets to skip.",
                },
                "search": {
                    "type": "string",
                    "description": "Only return buckets whose name contains this text.",
                },
                "sort_column": {
                    "type": "string",
                    "enum": ["name", "created_at", "updated_at"],
                    "description": "Column to sort by.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort direction.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_analytics_bucket",
        "provider": "supabase",
        "description": "Create an analytics bucket backed by an Iceberg catalog.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name for the new analytics bucket, e.g. 'analytics-data'.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_analytics_bucket",
        "provider": "supabase",
        "description": "Delete an empty analytics bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _ANALYTICS_BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_iceberg_catalog_config",
        "provider": "supabase",
        "description": "Get the Iceberg REST catalog config for an analytics bucket.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _ANALYTICS_BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_iceberg_namespaces",
        "provider": "supabase",
        "description": "List Iceberg namespaces in an analytics bucket.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "parent": {
                    "type": "string",
                    "description": "Parent namespace name from list_iceberg_namespaces to list its children.",
                },
                **_ICEBERG_PAGE_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_iceberg_namespace",
        "provider": "supabase",
        "description": "Create an Iceberg namespace in an analytics bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": {
                    "type": "string",
                    "description": "Name for the new namespace, e.g. 'default'.",
                },
                "properties": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "String properties stored on the namespace, e.g. {'owner': 'data'}.",
                },
                "idempotency_key": _IDEMPOTENCY_KEY,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_iceberg_namespace",
        "provider": "supabase",
        "description": "Get an Iceberg namespace and its properties.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": _ICEBERG_NAMESPACE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.drop_iceberg_namespace",
        "provider": "supabase",
        "description": "Drop an empty Iceberg namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": _ICEBERG_NAMESPACE,
                "idempotency_key": _IDEMPOTENCY_KEY,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_iceberg_tables",
        "provider": "supabase",
        "description": "List table names in an Iceberg namespace, with page token paging.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": _ICEBERG_NAMESPACE,
                **_ICEBERG_PAGE_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_iceberg_table",
        "provider": "supabase",
        "description": "Create an Iceberg table with a schema in a namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace", "name", "schema"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": _ICEBERG_NAMESPACE,
                "name": {
                    "type": "string",
                    "description": "Name for the new table, e.g. 'events'.",
                },
                "schema": {
                    "type": "object",
                    "required": ["type", "fields"],
                    "description": "Iceberg struct schema: {'type': 'struct', 'fields': [...]}.",
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["struct"],
                            "description": "Always 'struct'.",
                        },
                        "fields": {
                            "type": "array",
                            "description": "Columns, each with id, name, type, and required.",
                            "items": {
                                "type": "object",
                                "required": ["id", "name", "type", "required"],
                                "properties": {
                                    "id": {
                                        "type": "integer",
                                        "description": "Unique field ID.",
                                    },
                                    "name": {
                                        "type": "string",
                                        "description": "Column name.",
                                    },
                                    "type": {
                                        "description": "Iceberg type like 'long' or 'string', or a nested type object.",
                                    },
                                    "required": {
                                        "type": "boolean",
                                        "description": "Set to true for a non-nullable column.",
                                    },
                                    "doc": {
                                        "type": "string",
                                        "description": "Column comment.",
                                    },
                                },
                            },
                        },
                        "schema-id": {
                            "type": "integer",
                            "description": "Schema ID; usually 0 for a new table.",
                        },
                        "identifier-field-ids": {
                            "type": "array",
                            "items": {"type": "integer"},
                            "description": "Field IDs that identify a row.",
                        },
                    },
                },
                "location": {
                    "type": "string",
                    "description": "Table storage location; the server picks one when omitted.",
                },
                "partition_spec": {
                    "type": "object",
                    "description": "Iceberg partition spec: {'spec-id': 0, 'fields': [...]}.",
                },
                "write_order": {
                    "type": "object",
                    "description": "Iceberg sort order: {'order-id': 0, 'fields': [...]}.",
                },
                "properties": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Table properties, e.g. {'write.format.default': 'parquet'}.",
                },
                "stage_create": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to stage the table without committing it.",
                },
                "idempotency_key": _IDEMPOTENCY_KEY,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_iceberg_table",
        "provider": "supabase",
        "description": "Load an Iceberg table's metadata (schema, snapshots, location).",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace", "table"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": _ICEBERG_NAMESPACE,
                "table": _ICEBERG_TABLE,
                "snapshots": {
                    "type": "string",
                    "enum": ["all", "refs"],
                    "description": "Return all snapshots, or only those referenced by branches and tags.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.commit_iceberg_table",
        "provider": "supabase",
        "description": "Commit schema, property, or snapshot updates to an Iceberg table.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace", "table", "updates"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": _ICEBERG_NAMESPACE,
                "table": _ICEBERG_TABLE,
                "requirements": {
                    "type": "array",
                    "description": "Iceberg assertions checked before applying, e.g. assert-current-schema-id.",
                    "items": {
                        "type": "object",
                        "required": ["type"],
                        "properties": {
                            "type": {
                                "type": "string",
                                "description": "Requirement type, e.g. 'assert-table-uuid'.",
                            },
                        },
                    },
                },
                "updates": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Iceberg metadata updates, e.g. {'action': 'set-properties', ...}.",
                    "items": {
                        "type": "object",
                        "required": ["action"],
                        "properties": {
                            "action": {
                                "type": "string",
                                "description": "Update action, e.g. 'add-schema' or 'set-properties'.",
                            },
                        },
                    },
                },
                "idempotency_key": _IDEMPOTENCY_KEY,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.drop_iceberg_table",
        "provider": "supabase",
        "description": "Drop an Iceberg table, optionally purging its data files.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "namespace", "table"],
            "properties": {
                "bucket": _ANALYTICS_BUCKET,
                "namespace": _ICEBERG_NAMESPACE,
                "table": _ICEBERG_TABLE,
                "purge": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to permanently delete the table's data files.",
                },
                "idempotency_key": _IDEMPOTENCY_KEY,
            },
        },
        "required_scopes": [],
    },
    # ---- storage vectors --------------------------------------------------
    {
        "capability_id": "supabase.list_vector_buckets",
        "provider": "supabase",
        "description": "List vector buckets, optionally by name prefix, up to 500 per page with token paging.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prefix": {
                    "type": "string",
                    "description": "Only return buckets whose name starts with this text.",
                },
                **_VECTOR_LIST_PAGE_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_vector_bucket",
        "provider": "supabase",
        "description": "Create a vector bucket to hold vector indexes.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name for the new vector bucket, e.g. 'embeddings'.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_vector_bucket",
        "provider": "supabase",
        "description": "Get a vector bucket's details.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _VECTOR_BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_vector_bucket",
        "provider": "supabase",
        "description": "Delete a vector bucket that has no indexes.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {"bucket": _VECTOR_BUCKET},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_vector_indexes",
        "provider": "supabase",
        "description": "List vector indexes in a vector bucket.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket"],
            "properties": {
                "bucket": _VECTOR_BUCKET,
                "prefix": {
                    "type": "string",
                    "description": "Only return indexes whose name starts with this text.",
                },
                **_VECTOR_LIST_PAGE_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.create_vector_index",
        "provider": "supabase",
        "description": "Create a vector index with a fixed dimension and distance metric.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index", "dimension", "distance_metric"],
            "properties": {
                "bucket": _VECTOR_BUCKET,
                "index": {
                    "type": "string",
                    "minLength": 3,
                    "maxLength": 45,
                    "pattern": "^[a-z0-9](?:[a-z0-9.-]{1,61})?[a-z0-9]$",
                    "description": "Name for the new index: lowercase letters, digits, dots, and hyphens.",
                },
                "dimension": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 4096,
                    "description": "Number of values in each vector, e.g. 1536.",
                },
                "distance_metric": {
                    "type": "string",
                    "enum": ["cosine", "euclidean"],
                    "description": "Similarity metric used by query_vectors.",
                },
                "data_type": {
                    "type": "string",
                    "enum": ["float32"],
                    "default": "float32",
                    "description": "Vector value type; only float32 is supported.",
                },
                "non_filterable_metadata_keys": {
                    "type": "array",
                    "items": {"type": "string", "minLength": 1, "maxLength": 63},
                    "minItems": 1,
                    "maxItems": 10,
                    "uniqueItems": True,
                    "description": "Metadata keys stored but not usable in query filters.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_vector_index",
        "provider": "supabase",
        "description": "Get a vector index's dimension, metric, and metadata settings.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index"],
            "properties": {"bucket": _VECTOR_BUCKET, "index": _VECTOR_INDEX},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_vector_index",
        "provider": "supabase",
        "description": "Delete a vector index and every vector in it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index"],
            "properties": {"bucket": _VECTOR_BUCKET, "index": _VECTOR_INDEX},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.put_vectors",
        "provider": "supabase",
        "description": "Insert or replace vectors in an index by key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index", "vectors"],
            "properties": {
                "bucket": _VECTOR_BUCKET,
                "index": _VECTOR_INDEX,
                "vectors": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 500,
                    "description": "Vectors to write; an existing key is overwritten.",
                    "items": {
                        "type": "object",
                        "required": ["key", "data"],
                        "properties": {
                            "key": {
                                "type": "string",
                                "minLength": 1,
                                "maxLength": 1024,
                                "description": "Unique key for the vector, e.g. a document ID.",
                            },
                            "data": {
                                "type": "array",
                                "items": {"type": "number"},
                                "minItems": 1,
                                "description": "float32 values; length must match the index dimension.",
                            },
                            "metadata": {
                                "type": "object",
                                "description": "String, number, or boolean metadata used in query filters.",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.get_vectors",
        "provider": "supabase",
        "description": "Fetch up to 100 vectors by key; values and metadata come back only when requested.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index", "keys"],
            "properties": {
                "bucket": _VECTOR_BUCKET,
                "index": _VECTOR_INDEX,
                "keys": {**_VECTOR_KEYS, "maxItems": 100},
                **_VECTOR_RETURN_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.list_vectors",
        "provider": "supabase",
        "description": "List vectors in an index with token paging.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index"],
            "properties": {
                "bucket": _VECTOR_BUCKET,
                "index": _VECTOR_INDEX,
                **_VECTOR_PAGE_PROPS,
                **_VECTOR_RETURN_PROPS,
                "segment_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 16,
                    "description": "Split the listing into this many segments for parallel scans.",
                },
                "segment_index": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 15,
                    "description": "Which segment to list, from 0 to segment_count minus 1.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.query_vectors",
        "provider": "supabase",
        "description": "Find the nearest vectors to a query vector, with optional metadata filter.",
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index", "query_vector", "top_k"],
            "properties": {
                "bucket": _VECTOR_BUCKET,
                "index": _VECTOR_INDEX,
                "query_vector": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 1,
                    "description": "float32 query values; length must match the index dimension.",
                },
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Number of nearest results to return.",
                },
                "filter": {
                    "type": "object",
                    "description": "Metadata filter using $eq, $in, $gt, $and, $or, etc.",
                },
                "return_distance": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to include each match's distance.",
                },
                "return_metadata": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set to true to include each match's metadata.",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page of results.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "supabase.delete_vectors",
        "provider": "supabase",
        "description": "Permanently delete the vectors with the given keys from an index.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["bucket", "index", "keys"],
            "properties": {
                "bucket": _VECTOR_BUCKET,
                "index": _VECTOR_INDEX,
                "keys": {**_VECTOR_KEYS, "maxItems": 500},
            },
        },
        "required_scopes": [],
    },
    # ---- edge functions ---------------------------------------------------
    {
        "capability_id": "supabase.invoke_edge_function",
        "provider": "supabase",
        "description": "Invoke a deployed Edge Function with an optional JSON body. "
        "The function may have side effects.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["function_slug"],
            "properties": {
                "function_slug": {
                    "type": "string",
                    "description": "Edge Function slug, optionally with a sub-path or query, e.g. 'api/users?id=1'.",
                },
                "body": {
                    "description": "JSON body passed to the function (any shape).",
                },
                "headers": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Extra request headers; Authorization is set by the adapter.",
                },
                "method": {
                    "type": "string",
                    "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"],
                    "default": "POST",
                    "description": "HTTP method the function expects; GET cannot carry a body.",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- realtime ---------------------------------------------------------
    {
        "capability_id": "supabase.broadcast_realtime_message",
        "provider": "supabase",
        "description": "Send Realtime Broadcast messages to channel subscribers over REST.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["messages"],
            "properties": {
                "messages": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Messages to broadcast, each sent to its own channel topic.",
                    "items": {
                        "type": "object",
                        "required": ["topic", "event"],
                        "properties": {
                            "topic": {
                                "type": "string",
                                "description": "Channel topic subscribers joined, e.g. 'room:42'.",
                            },
                            "event": {
                                "type": "string",
                                "description": "Event name listeners filter on, e.g. 'new_message'.",
                            },
                            "payload": {
                                "type": "object",
                                "description": "JSON payload delivered to subscribers.",
                            },
                            "private": {
                                "type": "boolean",
                                "default": False,
                                "description": "Set to true for private channels guarded by RLS.",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
]
