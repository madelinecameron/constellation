"""Effect and scope annotations for the PyPI capabilities."""

SCOPE_ROLES = [
    {
        "name": "project",
        "label": "PyPI project",
        "description": "Package name on PyPI that the call reads or changes",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "pypi.delete_release": {
        "effect": "destructive",
        "scopes": {"project_name": "project"},
    },
    "pypi.get_download_history": {
        "effect": "read",
        "scopes": {"project_name": "project"},
    },
    "pypi.get_file_core_metadata": {
        "effect": "read",
        "scopes": {"project_name": "project"},
    },
    "pypi.get_file_provenance": {
        "effect": "read",
        "scopes": {"project_name": "project"},
    },
    "pypi.get_index_stats": {"effect": "read", "unscoped": True},
    "pypi.get_last_serial": {"effect": "read", "unscoped": True},
    "pypi.get_latest_version": {
        "effect": "read",
        "scopes": {"project_name": "project"},
    },
    "pypi.get_project": {"effect": "read", "scopes": {"project_name": "project"}},
    "pypi.get_project_stats": {"effect": "read", "scopes": {"project_name": "project"}},
    "pypi.get_release": {"effect": "read", "scopes": {"project_name": "project"}},
    "pypi.get_vulnerabilities": {
        "effect": "read",
        "scopes": {"project_name": "project"},
    },
    "pypi.list_changelog_since_serial": {"effect": "read"},
    "pypi.list_classifiers": {"effect": "read", "unscoped": True},
    "pypi.list_journal": {"effect": "read", "scopes": {"project_name": "project"}},
    "pypi.list_my_projects": {"effect": "read"},
    "pypi.list_new_projects": {"effect": "read"},
    "pypi.list_project_roles": {
        "effect": "read",
        "scopes": {"project_name": "project"},
    },
    "pypi.list_release_files": {
        "effect": "read",
        "scopes": {"project_name": "project"},
    },
    "pypi.list_releases": {"effect": "read", "scopes": {"project_name": "project"}},
    "pypi.list_user_projects": {"effect": "read"},
    "pypi.search_xmlrpc": {"effect": "read"},
    "pypi.simple_index": {"effect": "read", "scopes": {"project_name": "project"}},
    "pypi.unyank_release": {"effect": "write", "scopes": {"project_name": "project"}},
    "pypi.upload_release": {"effect": "write", "scopes": {"project_name": "project"}},
    "pypi.yank_release": {"effect": "write", "scopes": {"project_name": "project"}},
}
