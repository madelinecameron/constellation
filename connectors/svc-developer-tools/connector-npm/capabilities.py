"""npm Registry capability declarations.

npm tokens carry permissions at mint time (granular scope or classic), not as
OAuth scopes the adapter can negotiate. Capability-level deny is the operator
lever, so destructive capabilities (writes, lifecycle, access, stars) are
flagged via ``destructive: True``.

Not covered:
    - Publish and staged publish (PUT /{pkg} with a base64 tarball in
      ``_attachments``): binary package uploads do not fit the JSON contract.
    - Token creation (POST /-/npm/v1/tokens) and password or 2FA changes:
      they need the account password, which the connector never holds.
    - Login and adduser flows, hooks (sunset), the CouchDB changes feed
      (different host, deprecated) and org creation or billing (website only).
"""

_PACKAGE_NAME = {
    "type": "string",
    "description": "Scoped (@scope/name) or unscoped package name.",
    "x-enum-from": "npm.list_user_packages",
    "x-enum-value-path": "$.packages[*].name",
    "x-enum-label-path": "$.packages[*].name",
}

_TEAM_NAME = {
    "type": "string",
    "description": "Team name from the org's team list. An org: prefix is accepted.",
}

_ORG_NAME = {
    "type": "string",
    "description": "npm organisation name.",
    "x-enum-from": "npm.list_user_orgs",
    "x-enum-value-path": "$.orgs[*].name",
    "x-enum-label-path": "$.orgs[*].name",
}

_USERNAME = {
    "type": "string",
    "description": "npm username, as shown on the user's npmjs.com profile.",
}

_PAGE = {
    "type": "integer",
    "minimum": 0,
    "default": 0,
    "description": "Zero-based page number from the previous response's next_page.",
}

_PER_PAGE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 25,
    "description": "Number of tokens per page.",
}

_TRUST_ID = {
    "type": "string",
    "description": "Trusted publisher ID from the package's trusted publisher list.",
    "x-enum-from": "npm.list_trusted_publishers",
    "x-enum-from-args": {"package_name": "$param:package_name"},
    "x-enum-depends-on": ["package_name"],
    "x-enum-value-path": "$.trusted_publishers[*].id",
    "x-enum-label-path": "$.trusted_publishers[*].type",
}

_OTP = {
    "type": "string",
    "description": "Current one-time password from the account's authenticator app.",
}

_UUID_PATTERN = (
    "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


CAPABILITIES = [
    {
        "capability_id": "npm.whoami",
        "provider": "npm",
        "description": "Return the username the access token belongs to.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_user_packages",
        "provider": "npm",
        "description": "List packages the authenticated token's user maintains or owns.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "npm username; omit to derive from the token's whoami.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_user_orgs",
        "provider": "npm",
        "description": "List orgs the authenticated user belongs to.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_package",
        "provider": "npm",
        "description": "Fetch the full package metadata document (versions, dist-tags, maintainers).",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "abbreviated": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true to fetch the smaller install-only metadata document.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_package_version",
        "provider": "npm",
        "description": "Fetch the manifest for a specific package version or dist-tag.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "version"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "version": {
                    "type": "string",
                    "description": "Semver string, or a dist-tag like 'latest'.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_versions",
        "provider": "npm",
        "description": "List all published versions of a package with publish timestamps.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_dist_tags",
        "provider": "npm",
        "description": "List dist-tags for a package (e.g. latest, next, beta).",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.set_dist_tag",
        "provider": "npm",
        "description": "Point a dist-tag at a specific version.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "tag", "version"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "tag": {
                    "type": "string",
                    "pattern": "^[A-Za-z][A-Za-z0-9_.-]*$",
                    "description": "Dist-tag name (e.g. latest, next, beta).",
                },
                "version": {
                    "type": "string",
                    "description": "Semver version the tag should point at.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.delete_dist_tag",
        "provider": "npm",
        "description": "Remove a dist-tag from a package. The 'latest' tag cannot be removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "tag"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "tag": {
                    "type": "string",
                    "pattern": "^[A-Za-z][A-Za-z0-9_.-]*$",
                    "description": "Dist-tag name to remove.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.deprecate_version",
        "provider": "npm",
        "description": "Mark a published version as deprecated. Pass an empty message to clear deprecation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "version", "message"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "version": {
                    "type": "string",
                    "description": "Semver range or exact version to deprecate.",
                },
                "message": {
                    "type": "string",
                    "description": "Deprecation message shown to installers. Empty string un-deprecates.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.unpublish_version",
        "provider": "npm",
        "description": "Unpublish a single version. npm only allows unpublish within 72h of publish.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "version"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "version": {
                    "type": "string",
                    "description": "Exact semver version to unpublish.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_maintainers",
        "provider": "npm",
        "description": "List the maintainers of a package.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.add_maintainer",
        "provider": "npm",
        "description": "Add a maintainer with read-write access to a package.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "username"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "username": {
                    "type": "string",
                    "description": "npm username to grant maintainer access.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.remove_maintainer",
        "provider": "npm",
        "description": "Remove a maintainer from a package.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "username"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "username": {
                    "type": "string",
                    "description": "npm username to revoke from the package.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.search",
        "provider": "npm",
        "description": "Full-text search across the public npm registry.",
        "parameter_schema": {
            "type": "object",
            "required": ["text"],
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Search query (package name, keyword, or author).",
                },
                "size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 20,
                    "description": "Maximum results to return.",
                },
                "from": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Offset for pagination.",
                },
                "quality": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Relative weight for the quality score.",
                },
                "popularity": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Relative weight for the popularity score.",
                },
                "maintenance": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Relative weight for the maintenance score.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_downloads_point",
        "provider": "npm",
        "description": "Total downloads for a package over a preset period or date range.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "period"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "period": {
                    "type": "string",
                    "description": "Preset period or YYYY-MM-DD:YYYY-MM-DD range.",
                    "enum": ["last-day", "last-week", "last-month"],
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_downloads_range",
        "provider": "npm",
        "description": "Per-day download counts for a package over a range (max 540 days).",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "start", "end"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "start": {
                    "type": "string",
                    "format": "date",
                    "description": "Range start date (YYYY-MM-DD).",
                },
                "end": {
                    "type": "string",
                    "format": "date",
                    "description": "Range end date (YYYY-MM-DD).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_org_members",
        "provider": "npm",
        "description": "List members of an org with their roles.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {"org_name": _ORG_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.set_org_member_role",
        "provider": "npm",
        "description": "Add a user to an org or change their role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "username", "role"],
            "properties": {
                "org_name": _ORG_NAME,
                "username": {
                    "type": "string",
                    "description": "npm username to add or update.",
                },
                "role": {
                    "type": "string",
                    "enum": ["owner", "admin", "developer"],
                    "description": "Org role to assign.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.remove_org_member",
        "provider": "npm",
        "description": "Remove a user from an org.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "username"],
            "properties": {
                "org_name": _ORG_NAME,
                "username": {
                    "type": "string",
                    "description": "npm username to remove from the org.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_package_access",
        "provider": "npm",
        "description": "Show whether a package is public or restricted and list collaborators.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.set_package_access",
        "provider": "npm",
        "description": "Toggle a scoped package between public and restricted.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "access"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "access": {
                    "type": "string",
                    "enum": ["public", "restricted"],
                    "description": "New access level for the package.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.grant_package_access",
        "provider": "npm",
        "description": "Grant a user or team read-only or read-write access to a scoped package.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "permissions"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "permissions": {
                    "type": "string",
                    "enum": ["read-only", "read-write"],
                    "description": "Access level to grant.",
                },
                "username": {
                    "type": "string",
                    "description": "Grantee username. Provide this or (org_name + team_name).",
                },
                "org_name": {
                    "type": "string",
                    "description": "Org owning the team. Use with team_name.",
                },
                "team_name": {
                    "type": "string",
                    "description": "Team to grant access. Use with org_name.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.revoke_package_access",
        "provider": "npm",
        "description": "Revoke a user's or team's access to a scoped package.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "username": {
                    "type": "string",
                    "description": "Grantee username. Provide this or (org_name + team_name).",
                },
                "org_name": {
                    "type": "string",
                    "description": "Org owning the team. Use with team_name.",
                },
                "team_name": {
                    "type": "string",
                    "description": "Team to revoke access from. Use with org_name.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_org_teams",
        "provider": "npm",
        "description": "List teams within an org.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {"org_name": _ORG_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_team_members",
        "provider": "npm",
        "description": "List members of a team within an org.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": {
                    "type": "string",
                    "description": "Team slug within the org.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.security_audit",
        "provider": "npm",
        "description": "Run a security audit against a lockfile-derived dependency tree.",
        "parameter_schema": {
            "type": "object",
            "required": ["audit_payload"],
            "properties": {
                "audit_payload": {
                    "type": "object",
                    "description": "Audit request body derived from package-lock.json.",
                },
                "quick": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true to use the quick endpoint (advisory ids only).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.star_package",
        "provider": "npm",
        "description": "Star a package as the authenticated user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {
                "package_name": _PACKAGE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.unstar_package",
        "provider": "npm",
        "description": "Remove a star from a package.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {
                "package_name": _PACKAGE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.ping",
        "provider": "npm",
        "description": "Check that the npm registry is reachable and the token is accepted.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_registry_keys",
        "provider": "npm",
        "description": "List the public keys the registry uses to sign package tarballs.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_user",
        "provider": "npm",
        "description": "Fetch the public registry record for an npm user.",
        "parameter_schema": {
            "type": "object",
            "required": ["username"],
            "properties": {"username": _USERNAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_profile",
        "provider": "npm",
        "description": "Fetch the authenticated user's profile, including email and 2FA status.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "npm.update_profile",
        "provider": "npm",
        "description": "Update public profile fields of the authenticated user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fullname": {
                    "type": "string",
                    "description": "Display name. Empty string clears it.",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Account email address. Cannot be cleared. npm sends a confirmation mail.",
                },
                "homepage": {
                    "type": "string",
                    "description": "Homepage URL. Empty string clears it.",
                },
                "twitter": {
                    "type": "string",
                    "description": "Twitter or X handle without the @. Empty string clears it.",
                },
                "github": {
                    "type": "string",
                    "description": "GitHub username. Empty string clears it.",
                },
                "freenode": {
                    "type": "string",
                    "description": "IRC nick. Empty string clears it.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_tokens",
        "provider": "npm",
        "description": "List access tokens on the authenticated account. Token values are never returned.",
        "parameter_schema": {
            "type": "object",
            "properties": {"page": _PAGE, "per_page": _PER_PAGE},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.revoke_token",
        "provider": "npm",
        "description": "Revoke an access token on the authenticated account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["token_key"],
            "properties": {
                "token_key": {
                    "type": "string",
                    "pattern": "^[A-Za-z0-9_-]+$",
                    "description": "Token key from the token list.",
                    "x-enum-from": "npm.list_tokens",
                    "x-enum-value-path": "$.tokens[*].key",
                    "x-enum-label-path": "$.tokens[*].name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.unpublish_package",
        "provider": "npm",
        "description": "Unpublish every version of a package. Subject to npm's unpublish policy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "confirm_package_name"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "confirm_package_name": {
                    "type": "string",
                    "description": "Type the package name again to confirm removal.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_package_visibility",
        "provider": "npm",
        "description": "Show whether a package is public or private.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_package_collaborators",
        "provider": "npm",
        "description": "List users with access to a package and their permission level.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.set_package_mfa",
        "provider": "npm",
        "description": "Set whether publishing a package requires two-factor authentication.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "mfa"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "mfa": {
                    "type": "string",
                    "enum": ["none", "publish", "automation"],
                    "description": "none, publish (2FA required), or automation (2FA or automation token).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_org_packages",
        "provider": "npm",
        "description": "List packages in an org or user scope with the access level of each.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {"org_name": _ORG_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.create_team",
        "provider": "npm",
        "description": "Add a team to an org, optionally with a description. Requires org owner or admin.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": {
                    "type": "string",
                    "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]*$",
                    "description": "Name for the new team.",
                },
                "description": {
                    "type": "string",
                    "description": "Short description of the team.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.delete_team",
        "provider": "npm",
        "description": "Delete an org team. Members lose any package access granted through it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {"org_name": _ORG_NAME, "team_name": _TEAM_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.add_team_member",
        "provider": "npm",
        "description": "Add an org member to a team.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name", "username"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": _TEAM_NAME,
                "username": _USERNAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.remove_team_member",
        "provider": "npm",
        "description": "Remove a user from a team. They keep org membership but lose the team's package access.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name", "username"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": _TEAM_NAME,
                "username": _USERNAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_team_packages",
        "provider": "npm",
        "description": "List packages a team can access with the team's permission on each.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {"org_name": _ORG_NAME, "team_name": _TEAM_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.list_trusted_publishers",
        "provider": "npm",
        "description": "List CI providers trusted to publish a package through OIDC. The registry may ask for a one-time password.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME, "otp": _OTP},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.add_trusted_publisher",
        "provider": "npm",
        "description": "Trust a GitHub Actions, GitLab CI/CD, or CircleCI pipeline to publish a package. Needs a token without bypass-2FA and a one-time password.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "provider_type"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "provider_type": {
                    "type": "string",
                    "enum": ["github", "gitlab", "circleci"],
                    "description": "CI provider that will publish the package.",
                },
                "repository": {
                    "type": "string",
                    "pattern": "^[^/\\s]+/[^/\\s]+$",
                    "description": "GitHub repository as owner/repo. Required for github.",
                },
                "project": {
                    "type": "string",
                    "description": "GitLab project path as group/project. Required for gitlab.",
                },
                "file": {
                    "type": "string",
                    "description": "Workflow file name (github, .yml or .yaml) or pipeline file name (gitlab).",
                },
                "environment": {
                    "type": "string",
                    "description": "CI environment to restrict publishing to (github and gitlab only).",
                },
                "circleci_org_id": {
                    "type": "string",
                    "pattern": _UUID_PATTERN,
                    "description": "CircleCI organization UUID from CircleCI settings. Required for circleci.",
                },
                "circleci_project_id": {
                    "type": "string",
                    "pattern": _UUID_PATTERN,
                    "description": "CircleCI project UUID from CircleCI settings. Required for circleci.",
                },
                "circleci_pipeline_definition_id": {
                    "type": "string",
                    "pattern": _UUID_PATTERN,
                    "description": "CircleCI pipeline definition UUID. Required for circleci.",
                },
                "circleci_vcs_origin": {
                    "type": "string",
                    "pattern": "^[^/:\\s]+(/[^/\\s]+){2,}$",
                    "description": "Repository origin as host/owner/repo, for example github.com/acme/app.",
                },
                "circleci_context_ids": {
                    "type": "array",
                    "items": {"type": "string", "pattern": _UUID_PATTERN},
                    "description": "CircleCI context UUIDs to match. Optional.",
                },
                "allow_publish": {
                    "type": "boolean",
                    "default": True,
                    "description": "Allow this publisher to publish new versions.",
                },
                "allow_stage_publish": {
                    "type": "boolean",
                    "default": False,
                    "description": "Allow this publisher to stage versions for later release.",
                },
                "otp": _OTP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.revoke_trusted_publisher",
        "provider": "npm",
        "description": "Stop a CI provider from publishing a package through OIDC. Needs a 2FA one-time password.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "trust_id"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "trust_id": _TRUST_ID,
                "otp": _OTP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_downloads_bulk",
        "provider": "npm",
        "description": "Total downloads for up to 128 unscoped packages over a preset period.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_names", "period"],
            "properties": {
                "package_names": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 128,
                    "items": {"type": "string"},
                    "description": "Unscoped package names. Scoped packages are not supported in bulk.",
                },
                "period": {
                    "type": "string",
                    "enum": ["last-day", "last-week", "last-month", "last-year"],
                    "description": "Preset period to total downloads over.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_version_downloads",
        "provider": "npm",
        "description": "Per-version download counts for a package over the last week.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name"],
            "properties": {"package_name": _PACKAGE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.bulk_advisories",
        "provider": "npm",
        "description": "Look up security advisories for a set of package versions.",
        "parameter_schema": {
            "type": "object",
            "required": ["packages"],
            "properties": {
                "packages": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "description": "Map of package name to the installed versions to check.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "npm.get_attestations",
        "provider": "npm",
        "description": "Fetch provenance and publish attestations for a package version.",
        "parameter_schema": {
            "type": "object",
            "required": ["package_name", "version"],
            "properties": {
                "package_name": _PACKAGE_NAME,
                "version": {
                    "type": "string",
                    "description": "Exact semver version, from the package's version list.",
                },
            },
        },
        "required_scopes": [],
    },
]
