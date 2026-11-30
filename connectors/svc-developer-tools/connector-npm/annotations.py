"""Effect and scope annotations for the npm Registry capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "npm organization or user",
        "description": "Org or user scope whose members, teams or package list the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "package",
        "label": "npm package",
        "description": "Package name, including its @scope if it has one",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "npm.add_maintainer": {"effect": "write", "scopes": {"package_name": "package"}},
    "npm.add_team_member": {"effect": "write", "scopes": {"org_name": "account"}},
    "npm.add_trusted_publisher": {
        "effect": "write",
        "scopes": {"package_name": "package"},
    },
    "npm.bulk_advisories": {"effect": "read"},
    "npm.create_team": {"effect": "write", "scopes": {"org_name": "account"}},
    "npm.delete_dist_tag": {
        "effect": "destructive",
        "scopes": {"package_name": "package"},
    },
    "npm.delete_team": {"effect": "destructive", "scopes": {"org_name": "account"}},
    "npm.deprecate_version": {"effect": "write", "scopes": {"package_name": "package"}},
    "npm.get_attestations": {"effect": "read", "scopes": {"package_name": "package"}},
    "npm.get_downloads_bulk": {"effect": "read"},
    "npm.get_downloads_point": {
        "effect": "read",
        "scopes": {"package_name": "package"},
    },
    "npm.get_downloads_range": {
        "effect": "read",
        "scopes": {"package_name": "package"},
    },
    "npm.get_package": {"effect": "read", "scopes": {"package_name": "package"}},
    "npm.get_package_access": {"effect": "read", "scopes": {"package_name": "package"}},
    "npm.get_package_version": {
        "effect": "read",
        "scopes": {"package_name": "package"},
    },
    "npm.get_package_visibility": {
        "effect": "read",
        "scopes": {"package_name": "package"},
    },
    "npm.get_profile": {"effect": "read", "unscoped": True},
    "npm.get_user": {"effect": "read"},
    "npm.get_version_downloads": {
        "effect": "read",
        "scopes": {"package_name": "package"},
    },
    "npm.grant_package_access": {
        "effect": "write",
        "scopes": {"package_name": "package"},
    },
    "npm.list_dist_tags": {"effect": "read", "scopes": {"package_name": "package"}},
    "npm.list_maintainers": {"effect": "read", "scopes": {"package_name": "package"}},
    "npm.list_org_members": {"effect": "read", "scopes": {"org_name": "account"}},
    "npm.list_org_packages": {"effect": "read", "scopes": {"org_name": "account"}},
    "npm.list_org_teams": {"effect": "read", "scopes": {"org_name": "account"}},
    "npm.list_package_collaborators": {
        "effect": "read",
        "scopes": {"package_name": "package"},
    },
    "npm.list_registry_keys": {"effect": "read", "unscoped": True},
    "npm.list_team_members": {"effect": "read", "scopes": {"org_name": "account"}},
    "npm.list_team_packages": {"effect": "read", "scopes": {"org_name": "account"}},
    "npm.list_tokens": {"effect": "read"},
    "npm.list_trusted_publishers": {
        "effect": "read",
        "scopes": {"package_name": "package"},
    },
    "npm.list_user_orgs": {"effect": "read"},
    "npm.list_user_packages": {"effect": "read", "scopes": {"username": "account"}},
    "npm.list_versions": {"effect": "read", "scopes": {"package_name": "package"}},
    "npm.ping": {"effect": "read", "unscoped": True},
    "npm.remove_maintainer": {
        "effect": "destructive",
        "scopes": {"package_name": "package"},
    },
    "npm.remove_org_member": {
        "effect": "destructive",
        "scopes": {"org_name": "account"},
    },
    "npm.remove_team_member": {
        "effect": "destructive",
        "scopes": {"org_name": "account"},
    },
    "npm.revoke_package_access": {
        "effect": "destructive",
        "scopes": {"package_name": "package"},
    },
    "npm.revoke_token": {"effect": "destructive"},
    "npm.revoke_trusted_publisher": {
        "effect": "destructive",
        "scopes": {"package_name": "package"},
    },
    "npm.search": {"effect": "read"},
    "npm.security_audit": {"effect": "read"},
    "npm.set_dist_tag": {"effect": "write", "scopes": {"package_name": "package"}},
    "npm.set_org_member_role": {"effect": "write", "scopes": {"org_name": "account"}},
    "npm.set_package_access": {
        "effect": "write",
        "scopes": {"package_name": "package"},
    },
    "npm.set_package_mfa": {"effect": "write", "scopes": {"package_name": "package"}},
    "npm.star_package": {"effect": "write", "scopes": {"package_name": "package"}},
    "npm.unpublish_package": {
        "effect": "destructive",
        "scopes": {"package_name": "package"},
    },
    "npm.unpublish_version": {
        "effect": "destructive",
        "scopes": {"package_name": "package"},
    },
    "npm.unstar_package": {"effect": "write", "scopes": {"package_name": "package"}},
    "npm.update_profile": {"effect": "write"},
    "npm.whoami": {"effect": "read", "unscoped": True},
}
