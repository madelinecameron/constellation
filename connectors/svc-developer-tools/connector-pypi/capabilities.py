"""PyPI capability declarations.

PyPI uses an API-token auth flow with HTTP Basic (username '__token__',
password = the 'pypi-...' macaroon). Most read endpoints are public and do
not consume the token; writes (yank/unyank/delete/upload) hit
upload.pypi.org/legacy/. Token scope (project vs account) is enforced
upstream, not via OAuth scopes, so destructive capabilities are flagged
via ``destructive: True`` for capability-level deny.
"""

_PROJECT_NAME_PATTERN = "^[A-Za-z0-9][A-Za-z0-9._-]*$"

_PROJECT_NAME_FREE = {
    "type": "string",
    "pattern": _PROJECT_NAME_PATTERN,
    "description": "PyPI distribution name as published (e.g. 'requests').",
}

_PROJECT_NAME_OWNED = {
    "type": "string",
    "pattern": _PROJECT_NAME_PATTERN,
    "description": "PyPI project the configured token can write to.",
    "x-enum-from": "pypi.list_my_projects",
    "x-enum-value-path": "$.projects[*]",
    "x-enum-label-path": "$.projects[*]",
}

_VERSION = {
    "type": "string",
    "description": "Release version string as published (e.g. '2.31.0').",
}

_FILENAME = {
    "type": "string",
    "pattern": "^[A-Za-z0-9][A-Za-z0-9._+!-]*$",
    "description": "Distribution filename from pypi.list_release_files (e.g. 'demo-1.0.tar.gz').",
}


CAPABILITIES = [
    {
        "capability_id": "pypi.get_project",
        "provider": "pypi",
        "description": "Fetch project metadata (info, urls, releases summary).",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name"],
            "properties": {"project_name": _PROJECT_NAME_FREE},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_release",
        "provider": "pypi",
        "description": "Fetch metadata and files for a specific release.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version"],
            "properties": {
                "project_name": _PROJECT_NAME_FREE,
                "version": _VERSION,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_releases",
        "provider": "pypi",
        "description": "List all versions of a project including yanked ones.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name"],
            "properties": {"project_name": _PROJECT_NAME_FREE},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_release_files",
        "provider": "pypi",
        "description": "List artifact files (wheel, sdist) for a release.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version"],
            "properties": {
                "project_name": _PROJECT_NAME_FREE,
                "version": _VERSION,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_latest_version",
        "provider": "pypi",
        "description": "Resolve the latest non-yanked version of a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name"],
            "properties": {"project_name": _PROJECT_NAME_FREE},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.simple_index",
        "provider": "pypi",
        "description": "PEP 691 simple index listing artifacts for a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name"],
            "properties": {"project_name": _PROJECT_NAME_FREE},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.search_xmlrpc",
        "provider": "pypi",
        "description": "Best-effort keyword search via the PyPI search HTML page.",
        "parameter_schema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Keywords to match against project name, summary, and description.",
                },
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 1,
                    "description": "Result page (50 entries per page).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_project_stats",
        "provider": "pypi",
        "description": "Download counts via the pypistats.org public API.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name"],
            "properties": {
                "project_name": _PROJECT_NAME_FREE,
                "period": {
                    "type": "string",
                    "enum": ["day", "week", "month"],
                    "default": "month",
                    "description": "Rollup window for the 'recent' totals.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_user_projects",
        "provider": "pypi",
        "description": "List projects published under a PyPI user account.",
        "parameter_schema": {
            "type": "object",
            "required": ["username"],
            "properties": {
                "username": {
                    "type": "string",
                    "description": "PyPI username as shown on the profile page URL.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_my_projects",
        "provider": "pypi",
        "description": "Projects the configured token can write to (parsed from token scope).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.yank_release",
        "provider": "pypi",
        "description": "Yank a release so new installs skip it. Existing installs still resolve.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version"],
            "properties": {
                "project_name": _PROJECT_NAME_OWNED,
                "version": _VERSION,
                "reason": {
                    "type": "string",
                    "maxLength": 200,
                    "description": "Public reason shown on the release page.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.unyank_release",
        "provider": "pypi",
        "description": "Reverse a yank so new installs can resolve the release again.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version"],
            "properties": {
                "project_name": _PROJECT_NAME_OWNED,
                "version": _VERSION,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.delete_release",
        "provider": "pypi",
        "description": "Permanently delete a release. PyPI blocks re-uploading the same version. Prefer yank.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version"],
            "properties": {
                "project_name": _PROJECT_NAME_OWNED,
                "version": _VERSION,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.upload_release",
        "provider": "pypi",
        "description": "Upload a wheel or sdist artifact fetched from a pre-signed URL.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version", "filetype", "file_url"],
            "properties": {
                "project_name": _PROJECT_NAME_OWNED,
                "version": _VERSION,
                "filetype": {
                    "type": "string",
                    "enum": ["sdist", "bdist_wheel"],
                    "description": "Artifact kind: 'sdist' for source, 'bdist_wheel' for wheel.",
                },
                "python_version": {
                    "type": "string",
                    "description": "Python tag (e.g. 'source' for sdist, 'py3' for universal wheels).",
                },
                "file_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Pre-signed URL the connector fetches the artifact from before forwarding.",
                },
                "sha256_digest": {
                    "type": "string",
                    "pattern": "^[a-f0-9]{64}$",
                    "description": "Lowercase hex SHA-256 of the artifact. Computed from the fetched bytes if omitted.",
                },
                "metadata_version": {
                    "type": "string",
                    "default": "2.1",
                    "description": "Core metadata version from the artifact's METADATA file (e.g. '2.4').",
                },
                "summary": {
                    "type": "string",
                    "maxLength": 512,
                    "description": "One-line project summary from the artifact metadata.",
                },
                "requires_python": {
                    "type": "string",
                    "description": "Requires-Python specifier from the artifact metadata (e.g. '>=3.9').",
                },
                "attestations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "PEP 740 attestation objects for the artifact, from your build pipeline.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_vulnerabilities",
        "provider": "pypi",
        "description": "Known OSV vulnerabilities for a release.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version"],
            "properties": {
                "project_name": _PROJECT_NAME_FREE,
                "version": _VERSION,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_classifiers",
        "provider": "pypi",
        "description": "Return the PyPI trove classifier list.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_journal",
        "provider": "pypi",
        "description": "Recent registry events from the PyPI RSS feed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "pattern": _PROJECT_NAME_PATTERN,
                    "description": "Optional. Narrows to a single project's release feed.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_file_core_metadata",
        "provider": "pypi",
        "description": "Read the PEP 658 core metadata (dependencies, Python range) of one release file.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version", "filename"],
            "properties": {
                "project_name": _PROJECT_NAME_FREE,
                "version": _VERSION,
                "filename": _FILENAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_file_provenance",
        "provider": "pypi",
        "description": "Fetch PEP 740 provenance (attestations and publisher identity) for a release file.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name", "version", "filename"],
            "properties": {
                "project_name": _PROJECT_NAME_FREE,
                "version": _VERSION,
                "filename": _FILENAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_project_roles",
        "provider": "pypi",
        "description": "List the owning organization and users with Owner or Maintainer roles on a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name"],
            "properties": {"project_name": _PROJECT_NAME_FREE},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_index_stats",
        "provider": "pypi",
        "description": "Total PyPI storage size and the 100 largest projects by size.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_download_history",
        "provider": "pypi",
        "description": "Daily download time series for the last 180 days via pypistats.org.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_name"],
            "properties": {
                "project_name": _PROJECT_NAME_FREE,
                "breakdown": {
                    "type": "string",
                    "enum": ["overall", "python_major", "python_minor", "system"],
                    "default": "overall",
                    "description": "How to split the series: total, Python major, Python minor, or OS.",
                },
                "mirrors": {
                    "type": "boolean",
                    "description": "Overall only. True counts mirror downloads, false excludes them.",
                },
                "python_version": {
                    "type": "string",
                    "pattern": "^[0-9]+(\\.[0-9]+)?$",
                    "description": "Python breakdowns only. Keep one version, e.g. '3' or '3.12'.",
                },
                "os": {
                    "type": "string",
                    "enum": ["windows", "linux", "darwin", "other"],
                    "description": "System breakdown only. Keep one operating system.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_new_projects",
        "provider": "pypi",
        "description": "Newest projects registered on PyPI, from the packages RSS feed.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.get_last_serial",
        "provider": "pypi",
        "description": "Current PyPI changelog serial, the starting point for change tracking.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "pypi.list_changelog_since_serial",
        "provider": "pypi",
        "description": "Registry change events after a serial. Each call reads up to 50,000 upstream rows.",
        "parameter_schema": {
            "type": "object",
            "required": ["since_serial"],
            "properties": {
                "since_serial": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Serial to start after, from pypi.get_last_serial or a prior next_serial.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5000,
                    "default": 500,
                    "description": "Maximum number of events to return in this page.",
                },
            },
        },
        "required_scopes": [],
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
