"""GCP capability declarations across the Google Cloud REST APIs listed in
adapter.py.

GCP is brokered through Google OAuth. The two scopes below are the only ones
Google's OAuth server accepts for a generic GCP integration — cloud-platform
(full access) or cloud-platform.read-only. Service-specific scopes
(devstorage.*, bigquery.*, etc.) are also valid but we don't expose them
because the surface area would explode and the user can't reason about it.
"""

SCOPE_CLOUD_PLATFORM = "https://www.googleapis.com/auth/cloud-platform"
SCOPE_CLOUD_PLATFORM_READONLY = (
    "https://www.googleapis.com/auth/cloud-platform.read-only"
)

_PROJECT = {
    "type": "string",
    "description": "Project ID from gcp.projects.list; defaults to the connected project",
    "x-enum-from": "gcp.projects.list",
}
_PAGE_TOKEN = {
    "type": "string",
    "description": "next_page_token returned by the previous call",
}
_BUCKET = {
    "type": "string",
    "description": "Bucket name from gcp.storage.list_buckets",
    "x-enum-from": "gcp.storage.list_buckets",
}
_ZONE = {
    "type": "string",
    "description": "Zone from gcp.compute.list_zones, e.g. us-central1-a",
    "x-enum-from": "gcp.compute.list_zones",
}
_REGION = {
    "type": "string",
    "description": "Region from gcp.compute.list_regions, e.g. us-central1",
    "x-enum-from": "gcp.compute.list_regions",
}
_LOCATION = {
    "type": "string",
    "description": "Region of the resource, e.g. us-central1",
}
_LABELS = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Key/value labels to set on the resource",
}
_IAM_BINDINGS = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "role": {"type": "string", "description": "Role, e.g. roles/viewer"},
            "members": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Principals, e.g. user:ana@example.com",
            },
            "condition": {
                "type": "object",
                "description": "Optional IAM condition with title and expression",
            },
        },
        "required": ["role", "members"],
    },
    "description": "Full list of role bindings; replaces the current bindings",
}
_GCS_OBJECT = {
    "type": "string",
    "description": "Object name from gcp.storage.list_objects",
}
_GCS_NOTIFICATION = {
    "type": "string",
    "description": "Notification ID from gcp.storage.list_notifications",
    "x-enum-from": "gcp.storage.list_notifications",
}
_ACL_ENTITY = {
    "type": "string",
    "description": "Who gets access, e.g. user-ana@example.com, group-x@example.com, allUsers",
}
_OBJECT_ACL_ROLE = {
    "type": "string",
    "enum": ["OWNER", "READER"],
    "description": "Access level to grant on objects",
}
_INSTANCE = {
    "type": "string",
    "description": "Instance name from gcp.compute.list_instances",
    "x-enum-from": "gcp.compute.list_instances",
}
_DISK = {
    "type": "string",
    "description": "Disk name from gcp.compute.list_disks",
    "x-enum-from": "gcp.compute.list_disks",
}
_NETWORK = {
    "type": "string",
    "description": "VPC network from gcp.compute.list_networks; default when left out",
    "x-enum-from": "gcp.compute.list_networks",
}
_SHARED_NETWORK = {
    **_NETWORK,
    "description": "Network from gcp.compute.list_networks, or a Shared VPC host's full network name",
}
_METADATA = {
    "type": "object",
    "additionalProperties": {"type": ["string", "null"]},
    "description": "Metadata key/value pairs, e.g. startup-script",
}
_REQUEST_ID = {
    "type": "string",
    "description": "UUID that makes a retried create safe; one is generated when left out",
}
_TEMPLATE = {
    "type": "string",
    "description": "Template name from gcp.compute.list_instance_templates",
    "x-enum-from": "gcp.compute.list_instance_templates",
}
_MIG = {
    "type": "string",
    "description": "Group name from gcp.compute.list_instance_group_managers",
    "x-enum-from": "gcp.compute.list_instance_group_managers",
}
_RUN_SERVICE = {
    "type": "string",
    "description": "Service name from gcp.run.list_services",
    "x-enum-from": "gcp.run.list_services",
}
_RUN_CONTAINER = {
    "image": {
        "type": "string",
        "description": "Container image, e.g. us-docker.pkg.dev/proj/repo/app:tag",
    },
    "env": {
        "type": "object",
        "additionalProperties": {"type": ["string", "null"]},
        "description": "Environment variables to set; a null value removes that variable",
    },
    "args": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Arguments passed to the container entrypoint",
    },
    "command": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Entrypoint override for the container",
    },
    "cpu": {"type": "string", "description": "CPU limit, e.g. 1 or 2"},
    "memory": {"type": "string", "description": "Memory limit, e.g. 512Mi or 2Gi"},
    "timeout_seconds": {
        "type": "integer",
        "minimum": 1,
        "description": "Request or task timeout in seconds",
    },
    "service_account_email": {
        "type": "string",
        "description": "Service account from gcp.iam.list_service_accounts to run as",
    },
}
_RUN_SERVICE_FIELDS = {
    **_RUN_CONTAINER,
    "port": {
        "type": "integer",
        "minimum": 1,
        "maximum": 65535,
        "description": "Port the container listens on; 8080 by default",
    },
    "min_instances": {
        "type": "integer",
        "minimum": 0,
        "description": "Instances kept warm at all times",
    },
    "max_instances": {
        "type": "integer",
        "minimum": 1,
        "description": "Upper limit on instances",
    },
    "concurrency": {
        "type": "integer",
        "minimum": 1,
        "maximum": 1000,
        "description": "Maximum concurrent requests per instance",
    },
    "ingress": {
        "type": "string",
        "enum": [
            "INGRESS_TRAFFIC_ALL",
            "INGRESS_TRAFFIC_INTERNAL_ONLY",
            "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER",
        ],
        "description": "Which network sources may reach the service",
    },
    "labels": _LABELS,
}
_RUN_JOB_FIELDS = {
    **_RUN_CONTAINER,
    "task_count": {
        "type": "integer",
        "minimum": 1,
        "description": "Number of tasks each execution runs",
    },
    "parallelism": {
        "type": "integer",
        "minimum": 0,
        "description": "Tasks that may run at once; 0 means no limit",
    },
    "max_retries": {
        "type": "integer",
        "minimum": 0,
        "description": "Retries per failed task",
    },
    "labels": _LABELS,
}
_RUN_WORKER_POOL_FIELDS = {
    **{k: v for k, v in _RUN_CONTAINER.items() if k != "timeout_seconds"},
    "instance_count": {
        "type": "integer",
        "minimum": 0,
        "description": "Number of instances to keep running; 0 stops the pool",
    },
    "labels": _LABELS,
}
_FUNCTION_FIELDS = {
    "runtime": {
        "type": "string",
        "description": "Runtime from gcp.functions.list_runtimes, e.g. python312",
    },
    "entry_point": {
        "type": "string",
        "description": "Name of the function in the source code to run",
    },
    "source_bucket": {
        **_BUCKET,
        "description": "Bucket holding the zipped source, from gcp.storage.list_buckets",
    },
    "source_object": {
        "type": "string",
        "description": "Object name of the source zip from gcp.storage.list_objects",
    },
    "memory": {"type": "string", "description": "Memory per instance, e.g. 256M or 1G"},
    "timeout_seconds": {
        "type": "integer",
        "minimum": 1,
        "maximum": 3600,
        "description": "Request timeout in seconds",
    },
    "min_instances": {
        "type": "integer",
        "minimum": 0,
        "description": "Instances kept warm at all times",
    },
    "max_instances": {
        "type": "integer",
        "minimum": 1,
        "description": "Upper limit on instances",
    },
    "service_account_email": {
        "type": "string",
        "description": "Service account from gcp.iam.list_service_accounts to run as",
    },
    "ingress": {
        "type": "string",
        "enum": ["ALLOW_ALL", "ALLOW_INTERNAL_ONLY", "ALLOW_INTERNAL_AND_GCLB"],
        "description": "Which network sources may call the function",
    },
    "environment_variables": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Runtime environment variables; replaces the current set",
    },
    "labels": _LABELS,
}
_BQ_FIELDS = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Column name"},
            "type": {
                "type": "string",
                "description": "Column type, e.g. STRING, INT64, TIMESTAMP, RECORD",
            },
            "mode": {
                "type": "string",
                "enum": ["NULLABLE", "REQUIRED", "REPEATED"],
                "description": "Column mode; defaults to NULLABLE",
            },
            "description": {"type": "string", "description": "Column description"},
            "fields": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Nested columns for RECORD type",
            },
        },
        "required": ["name", "type"],
    },
    "description": "Table columns",
}
_HMAC_ACCESS_ID = {
    "type": "string",
    "description": "Access ID from gcp.storage.list_hmac_keys",
    "x-enum-from": "gcp.storage.list_hmac_keys",
}


def _page_size(maximum: int) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "description": "Maximum number of results to return in one page",
    }


def _filter(example: str) -> dict:
    return {
        "type": "string",
        "description": f"Server-side filter expression, e.g. {example}",
    }


CAPABILITIES = [
    # --- Cloud Storage ---
    {
        "capability_id": "gcp.storage.list_buckets",
        "provider": "gcp",
        "description": "List Cloud Storage buckets in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID (falls back to credentials.project_id)",
                },
                "prefix": {"type": "string"},
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
        "scope_options": [
            {
                "scope": SCOPE_CLOUD_PLATFORM_READONLY,
                "label": "Read resources across Google Cloud services",
                "capabilities": [
                    "gcp.storage.list_buckets",
                    "gcp.storage.list_objects",
                    "gcp.storage.get_object_metadata",
                    "gcp.logging.list_log_entries",
                    "gcp.projects.list",
                    "gcp.projects.get",
                ],
                "default": True,
            },
            {
                "scope": SCOPE_CLOUD_PLATFORM,
                "label": "Full access: create, change, and delete Google Cloud resources",
                "capabilities": [
                    "gcp.storage.delete_object",
                    "gcp.compute.start_instance",
                    "gcp.compute.stop_instance",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "gcp.storage.list_objects",
        "provider": "gcp",
        "description": "List objects in a Cloud Storage bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string"},
                "prefix": {"type": "string"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.get_object_metadata",
        "provider": "gcp",
        "description": "Get metadata for a Cloud Storage object",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string"},
                "object": {"type": "string"},
            },
            "required": ["bucket", "object"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.delete_object",
        "provider": "gcp",
        "description": "Delete a Cloud Storage object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string"},
                "object": {"type": "string"},
            },
            "required": ["bucket", "object"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Compute Engine ---
    {
        "capability_id": "gcp.compute.list_instances",
        "provider": "gcp",
        "description": "List Compute Engine instances in a zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "zone": {"type": "string", "description": "e.g. us-central1-a"},
                "filter": {"type": "string"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 500},
                "page_token": {"type": "string"},
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_instance",
        "provider": "gcp",
        "description": "Get a Compute Engine instance",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "zone": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.start_instance",
        "provider": "gcp",
        "description": "Start a Compute Engine instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "zone": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.stop_instance",
        "provider": "gcp",
        "description": "Stop a Compute Engine instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "zone": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Functions ---
    {
        "capability_id": "gcp.functions.list",
        "provider": "gcp",
        "description": "List Cloud Functions (Gen 2) in a project / location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "location": {"type": "string", "description": "Region or '-' for all"},
                "page_size": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.functions.get",
        "provider": "gcp",
        "description": "Get a Cloud Function by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "location": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Logging ---
    {
        "capability_id": "gcp.logging.list_log_entries",
        "provider": "gcp",
        "description": "List Cloud Logging entries for a project with optional filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "filter": {
                    "type": "string",
                    "description": "Cloud Logging filter syntax",
                },
                "order_by": {"type": "string", "description": "e.g. 'timestamp desc'"},
                "page_size": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Resource Manager ---
    {
        "capability_id": "gcp.projects.list",
        "provider": "gcp",
        "description": "List projects accessible to the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent": {
                    "type": "string",
                    "description": "Parent resource (folder/organization)",
                },
                "page_size": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.projects.get",
        "provider": "gcp",
        "description": "Get a project's metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": {"type": "string"}},
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Storage extras ---
    {
        "capability_id": "gcp.storage.get_object",
        "provider": "gcp",
        "description": "Download a Cloud Storage object body (size-capped, base64 if binary)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string", "x-enum-from": "gcp.storage.list_buckets"},
                "object": {"type": "string"},
                "range": {
                    "type": "string",
                    "description": "HTTP Range header value (e.g. bytes=0-1023)",
                },
                "as": {
                    "type": "string",
                    "enum": ["text", "base64"],
                    "description": "Force decoding mode",
                },
            },
            "required": ["bucket", "object"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.put_object",
        "provider": "gcp",
        "description": "Upload an object to Cloud Storage. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string", "x-enum-from": "gcp.storage.list_buckets"},
                "object": {"type": "string"},
                "content": {
                    "type": "string",
                    "description": "Object content (UTF-8 or base64 — see content_encoding)",
                },
                "content_encoding": {"type": "string", "enum": ["utf8", "base64"]},
                "content_type": {"type": "string"},
                "metadata": {"type": "object"},
            },
            "required": ["bucket", "object", "content"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.create_bucket",
        "provider": "gcp",
        "description": "Create a Cloud Storage bucket. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "name": {"type": "string"},
                "location": {"type": "string"},
                "storage_class": {
                    "type": "string",
                    "enum": ["STANDARD", "NEARLINE", "COLDLINE", "ARCHIVE"],
                },
            },
            "required": ["project_id", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.delete_bucket",
        "provider": "gcp",
        "description": "Delete an empty Cloud Storage bucket. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string", "x-enum-from": "gcp.storage.list_buckets"},
            },
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Compute extras ---
    {
        "capability_id": "gcp.compute.reset_instance",
        "provider": "gcp",
        "description": "Reset (hard-reboot) a Compute Engine instance. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "zone": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_zones",
        "provider": "gcp",
        "description": "List zones in a project (resolver)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "filter": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_regions",
        "provider": "gcp",
        "description": "List regions in a project (resolver)",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": {"type": "string"}},
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_disks",
        "provider": "gcp",
        "description": "List persistent disks in a zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "zone": {"type": "string"},
                "filter": {"type": "string"},
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.create_snapshot",
        "provider": "gcp",
        "description": "Snapshot a persistent disk. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "zone": {"type": "string"},
                "disk": {"type": "string"},
                "snapshot_name": {"type": "string"},
            },
            "required": ["zone", "disk", "snapshot_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Functions call ---
    {
        "capability_id": "gcp.functions.call",
        "provider": "gcp",
        "description": "Call a 1st gen Cloud Function with a JSON payload; 2nd gen functions are not supported",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "location": {"type": "string"},
                "name": {"type": "string"},
                "data": {
                    "type": "object",
                    "description": "JSON body sent to the function",
                },
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Run ---
    {
        "capability_id": "gcp.run.list_services",
        "provider": "gcp",
        "description": "List Cloud Run services in a region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "location": {"type": "string"},
                "page_size": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.get_service",
        "provider": "gcp",
        "description": "Get a Cloud Run service",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "location": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- BigQuery ---
    {
        "capability_id": "gcp.bigquery.list_datasets",
        "provider": "gcp",
        "description": "List BigQuery datasets in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.list_tables",
        "provider": "gcp",
        "description": "List tables in a BigQuery dataset",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "dataset_id": {"type": "string"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 1000},
            },
            "required": ["dataset_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.query",
        "provider": "gcp",
        "description": "Run a synchronous BigQuery SQL query (returns rows)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "query": {"type": "string"},
                "use_legacy_sql": {"type": "boolean", "default": False},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 10000},
                "timeout_ms": {"type": "integer", "minimum": 0, "maximum": 60000},
            },
            "required": ["query"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Pub/Sub ---
    {
        "capability_id": "gcp.pubsub.list_topics",
        "provider": "gcp",
        "description": "List Pub/Sub topics in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "page_size": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.publish",
        "provider": "gcp",
        "description": "Publish a message to a Pub/Sub topic. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "topic": {
                    "type": "string",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "data": {
                    "type": "string",
                    "description": "Message payload (will be base64-encoded)",
                },
                "attributes": {"type": "object"},
            },
            "required": ["topic", "data"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.list_subscriptions",
        "provider": "gcp",
        "description": "List Pub/Sub subscriptions on a topic (or all in the project)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "topic": {
                    "type": "string",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "page_size": {"type": "integer", "minimum": 1, "maximum": 1000},
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Storage: buckets and object management ---
    {
        "capability_id": "gcp.storage.get_bucket",
        "provider": "gcp",
        "description": "Get a Cloud Storage bucket's settings",
        "parameter_schema": {
            "type": "object",
            "properties": {"bucket": _BUCKET},
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.update_bucket",
        "provider": "gcp",
        "description": "Update labels, versioning, storage class or uniform access on a bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the bucket's labels",
                },
                "versioning_enabled": {
                    "type": "boolean",
                    "description": "Turn object versioning on or off",
                },
                "storage_class": {
                    "type": "string",
                    "enum": ["STANDARD", "NEARLINE", "COLDLINE", "ARCHIVE"],
                    "description": "Default storage class for new objects",
                },
                "uniform_access": {
                    "type": "boolean",
                    "description": "Turn uniform bucket-level access on or off",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.get_bucket_iam_policy",
        "provider": "gcp",
        "description": "Show which principals hold which roles on a bucket, with the etag needed to change it",
        "parameter_schema": {
            "type": "object",
            "properties": {"bucket": _BUCKET},
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.copy_object",
        "provider": "gcp",
        "description": "Copy an object to a new name or bucket (server-side rewrite)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_bucket": {
                    **_BUCKET,
                    "description": "Bucket holding the source object",
                },
                "source_object": {
                    "type": "string",
                    "description": "Source object name from gcp.storage.list_objects",
                },
                "destination_bucket": {
                    **_BUCKET,
                    "description": "Bucket to copy the object into",
                },
                "destination_object": {
                    "type": "string",
                    "description": "Name for the copied object",
                },
                "rewrite_token": {
                    "type": "string",
                    "description": "rewrite_token from a previous call when done was false",
                },
            },
            "required": [
                "source_bucket",
                "source_object",
                "destination_bucket",
                "destination_object",
            ],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.compose_object",
        "provider": "gcp",
        "description": "Concatenate up to 32 objects in a bucket into one object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "source_objects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 32,
                    "description": "Object names to join, in order, from gcp.storage.list_objects",
                },
                "destination_object": {
                    "type": "string",
                    "description": "Name of the composed object to write",
                },
                "content_type": {
                    "type": "string",
                    "description": "MIME type for the composed object",
                },
            },
            "required": ["bucket", "source_objects", "destination_object"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.update_object_metadata",
        "provider": "gcp",
        "description": "Update custom metadata, content type or cache control of an object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "object": {
                    "type": "string",
                    "description": "Object name from gcp.storage.list_objects",
                },
                "metadata": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Custom metadata key/value pairs to set",
                },
                "content_type": {
                    "type": "string",
                    "description": "New MIME type for the object",
                },
                "cache_control": {
                    "type": "string",
                    "description": "Cache-Control header value, e.g. public, max-age=3600",
                },
            },
            "required": ["bucket", "object"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.list_notifications",
        "provider": "gcp",
        "description": "List Pub/Sub notification configs on a bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {"bucket": _BUCKET},
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Compute Engine: lifecycle, disks, snapshots, network ---
    {
        "capability_id": "gcp.compute.aggregated_list_instances",
        "provider": "gcp",
        "description": "List Compute Engine instances across all zones of a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("status = RUNNING"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_instance",
        "provider": "gcp",
        "description": "Permanently remove a VM; boot disks marked auto-delete go with it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": {
                    "type": "string",
                    "description": "Instance name from gcp.compute.list_instances",
                    "x-enum-from": "gcp.compute.list_instances",
                },
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.suspend_instance",
        "provider": "gcp",
        "description": "Pause a running VM and keep its memory state, so it can resume where it left off",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": {
                    "type": "string",
                    "description": "Instance name from gcp.compute.list_instances",
                    "x-enum-from": "gcp.compute.list_instances",
                },
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.resume_instance",
        "provider": "gcp",
        "description": "Bring a suspended VM back to RUNNING with its memory state restored",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": {
                    "type": "string",
                    "description": "Instance name from gcp.compute.list_instances",
                    "x-enum-from": "gcp.compute.list_instances",
                },
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.set_instance_labels",
        "provider": "gcp",
        "description": "Replace every label on a VM with the given key/value set",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": {
                    "type": "string",
                    "description": "Instance name from gcp.compute.list_instances",
                    "x-enum-from": "gcp.compute.list_instances",
                },
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces all existing labels",
                },
            },
            "required": ["zone", "name", "labels"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.set_machine_type",
        "provider": "gcp",
        "description": "Change the machine type of a stopped Compute Engine instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": {
                    "type": "string",
                    "description": "Instance name from gcp.compute.list_instances",
                    "x-enum-from": "gcp.compute.list_instances",
                },
                "machine_type": {
                    "type": "string",
                    "description": "Machine type from gcp.compute.list_machine_types, e.g. e2-medium",
                    "x-enum-from": "gcp.compute.list_machine_types",
                },
            },
            "required": ["zone", "name", "machine_type"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_serial_port_output",
        "provider": "gcp",
        "description": "Read serial console output from a Compute Engine instance",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": {
                    "type": "string",
                    "description": "Instance name from gcp.compute.list_instances",
                    "x-enum-from": "gcp.compute.list_instances",
                },
                "port": {
                    "type": "integer",
                    "description": "Serial port number, 1 to 4; defaults to 1",
                    "minimum": 1,
                    "maximum": 4,
                },
                "start": {
                    "type": "integer",
                    "description": "Byte offset to start from; use next from the previous call",
                    "minimum": 0,
                },
            },
            "required": ["zone", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_disk",
        "provider": "gcp",
        "description": "Show a disk's size, type, status and the VMs it is attached to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "disk": {
                    "type": "string",
                    "description": "Disk name from gcp.compute.list_disks",
                    "x-enum-from": "gcp.compute.list_disks",
                },
            },
            "required": ["zone", "disk"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.resize_disk",
        "provider": "gcp",
        "description": "Grow a persistent disk to a larger size",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "disk": {
                    "type": "string",
                    "description": "Disk name from gcp.compute.list_disks",
                    "x-enum-from": "gcp.compute.list_disks",
                },
                "size_gb": {
                    "type": "integer",
                    "description": "New size in GB; must be larger than the current size",
                    "minimum": 1,
                },
            },
            "required": ["zone", "disk", "size_gb"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_disk",
        "provider": "gcp",
        "description": "Delete a persistent disk that is not attached",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "disk": {
                    "type": "string",
                    "description": "Disk name from gcp.compute.list_disks",
                    "x-enum-from": "gcp.compute.list_disks",
                },
            },
            "required": ["zone", "disk"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_snapshots",
        "provider": "gcp",
        "description": "List disk snapshots in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = snap-1"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_snapshot",
        "provider": "gcp",
        "description": "Show a snapshot's source disk, size, storage location and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "snapshot": {
                    "type": "string",
                    "description": "Snapshot name from gcp.compute.list_snapshots",
                    "x-enum-from": "gcp.compute.list_snapshots",
                },
            },
            "required": ["snapshot"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_snapshot",
        "provider": "gcp",
        "description": "Permanently remove a snapshot; disks already made from it are not affected",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "snapshot": {
                    "type": "string",
                    "description": "Snapshot name from gcp.compute.list_snapshots",
                    "x-enum-from": "gcp.compute.list_snapshots",
                },
            },
            "required": ["snapshot"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_images",
        "provider": "gcp",
        "description": "List disk images in a project or a public image project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "image_project": {
                    "type": "string",
                    "description": "Image project, e.g. debian-cloud; defaults to project_id",
                },
                "filter": _filter("family = debian-12"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_machine_types",
        "provider": "gcp",
        "description": "List machine types available in a zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "filter": _filter("guestCpus = 2"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_networks",
        "provider": "gcp",
        "description": "List VPC networks in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = default"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_subnetworks",
        "provider": "gcp",
        "description": "Show each subnet's IP range, network and private Google access setting",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "filter": _filter("name = default"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["region"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_firewalls",
        "provider": "gcp",
        "description": "List VPC firewall rules in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("network : default"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.create_firewall",
        "provider": "gcp",
        "description": "Create a VPC firewall rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "name": {
                    "type": "string",
                    "description": "Name for the new firewall rule",
                },
                "network": {
                    "type": "string",
                    "description": "Network name from gcp.compute.list_networks; defaults to default",
                    "x-enum-from": "gcp.compute.list_networks",
                },
                "direction": {
                    "type": "string",
                    "enum": ["INGRESS", "EGRESS"],
                    "description": "Traffic direction; defaults to INGRESS",
                },
                "allowed": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "protocol": {
                                "type": "string",
                                "description": "IP protocol, e.g. tcp, udp, icmp or all",
                            },
                            "ports": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Ports or ranges, e.g. 22 or 8000-8080",
                            },
                        },
                        "required": ["protocol"],
                    },
                    "description": "Traffic to allow, as protocol and ports",
                },
                "denied": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "protocol": {
                                "type": "string",
                                "description": "IP protocol, e.g. tcp, udp, icmp or all",
                            },
                            "ports": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Ports or ranges, e.g. 22 or 8000-8080",
                            },
                        },
                        "required": ["protocol"],
                    },
                    "description": "Traffic to deny, as protocol and ports",
                },
                "source_ranges": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Source CIDR ranges for ingress, e.g. 10.0.0.0/8",
                },
                "destination_ranges": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Destination CIDR ranges for egress",
                },
                "source_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Network tags of source instances",
                },
                "target_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Network tags of instances the rule applies to",
                },
                "priority": {
                    "type": "integer",
                    "description": "Rule priority from 0 to 65535; lower wins",
                    "minimum": 0,
                    "maximum": 65535,
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description of the rule",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_firewall",
        "provider": "gcp",
        "description": "Delete a VPC firewall rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "firewall": {
                    "type": "string",
                    "description": "Firewall rule name from gcp.compute.list_firewalls",
                    "x-enum-from": "gcp.compute.list_firewalls",
                },
            },
            "required": ["firewall"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_addresses",
        "provider": "gcp",
        "description": "List reserved IP addresses, regional or global",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": {
                    **_REGION,
                    "description": "Region from gcp.compute.list_regions; omit for global addresses",
                },
                "filter": _filter("status = IN_USE"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_operation",
        "provider": "gcp",
        "description": "Check whether a Compute write has finished and whether it failed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "operation": {
                    "type": "string",
                    "description": "Operation name returned by a Compute Engine write capability",
                },
                "zone": {
                    **_ZONE,
                    "description": "Zone of a zonal operation; omit for regional or global",
                },
                "region": {
                    **_REGION,
                    "description": "Region of a regional operation; omit for zonal or global",
                },
            },
            "required": ["operation"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Functions: management ---
    {
        "capability_id": "gcp.functions.delete",
        "provider": "gcp",
        "description": "Remove a function and stop serving its trigger",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": {
                    "type": "string",
                    "description": "Function name from gcp.functions.list",
                    "x-enum-from": "gcp.functions.list",
                },
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.functions.list_runtimes",
        "provider": "gcp",
        "description": "List Cloud Functions runtimes available in a region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "filter": _filter('environment="GEN_2"'),
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Run: revisions, jobs, executions ---
    {
        "capability_id": "gcp.run.delete_service",
        "provider": "gcp",
        "description": "Delete a Cloud Run service and all its revisions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": {
                    "type": "string",
                    "description": "Service name from gcp.run.list_services",
                    "x-enum-from": "gcp.run.list_services",
                },
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.list_revisions",
        "provider": "gcp",
        "description": "Show the deployed versions of a service with their image and readiness",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "service": {
                    "type": "string",
                    "description": "Service name from gcp.run.list_services",
                    "x-enum-from": "gcp.run.list_services",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.get_revision",
        "provider": "gcp",
        "description": "Show one deployed version of a service: image, scaling and readiness",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "service": {
                    "type": "string",
                    "description": "Service name from gcp.run.list_services",
                    "x-enum-from": "gcp.run.list_services",
                },
                "revision": {
                    "type": "string",
                    "description": "Revision name from gcp.run.list_revisions",
                    "x-enum-from": "gcp.run.list_revisions",
                },
            },
            "required": ["location", "service", "revision"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.delete_revision",
        "provider": "gcp",
        "description": "Delete a Cloud Run revision that is not serving traffic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "service": {
                    "type": "string",
                    "description": "Service name from gcp.run.list_services",
                    "x-enum-from": "gcp.run.list_services",
                },
                "revision": {
                    "type": "string",
                    "description": "Revision name from gcp.run.list_revisions",
                    "x-enum-from": "gcp.run.list_revisions",
                },
            },
            "required": ["location", "service", "revision"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.list_jobs",
        "provider": "gcp",
        "description": "Show the batch jobs in a region with their image and last run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.get_job",
        "provider": "gcp",
        "description": "Show a job's image, task count and the state of its latest run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.run_job",
        "provider": "gcp",
        "description": "Start an execution of a Cloud Run job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
                "args": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Container arguments that replace the job's defaults for this run",
                },
                "task_count": {
                    "type": "integer",
                    "description": "Number of tasks to run; defaults to the job's setting",
                    "minimum": 1,
                    "maximum": 10000,
                },
                "timeout_seconds": {
                    "type": "integer",
                    "description": "Per-task timeout in seconds for this run",
                    "minimum": 1,
                    "maximum": 604800,
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.delete_job",
        "provider": "gcp",
        "description": "Remove a job together with all of its past runs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.list_executions",
        "provider": "gcp",
        "description": "Show past and running runs of a job with their task counts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.get_execution",
        "provider": "gcp",
        "description": "Show how many tasks of one run succeeded, failed or are still running",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
                "execution": {
                    "type": "string",
                    "description": "Execution name from gcp.run.list_executions",
                    "x-enum-from": "gcp.run.list_executions",
                },
            },
            "required": ["location", "job", "execution"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.cancel_execution",
        "provider": "gcp",
        "description": "Cancel a running Cloud Run job execution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
                "execution": {
                    "type": "string",
                    "description": "Execution name from gcp.run.list_executions",
                    "x-enum-from": "gcp.run.list_executions",
                },
            },
            "required": ["location", "job", "execution"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Logging: logs, sinks, metrics ---
    {
        "capability_id": "gcp.logging.write_entry",
        "provider": "gcp",
        "description": "Append a text or JSON entry to a log, with optional severity and labels",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "log_id": {
                    "type": "string",
                    "description": "Log ID to write to, e.g. my-app; created if missing",
                },
                "severity": {
                    "type": "string",
                    "enum": [
                        "DEFAULT",
                        "DEBUG",
                        "INFO",
                        "NOTICE",
                        "WARNING",
                        "ERROR",
                        "CRITICAL",
                        "ALERT",
                        "EMERGENCY",
                    ],
                    "description": "Entry severity; defaults to DEFAULT",
                },
                "text": {
                    "type": "string",
                    "description": "Plain text message; use this or json_payload",
                },
                "json_payload": {
                    "type": "object",
                    "description": "Structured JSON message; use this or text",
                },
                "labels": {
                    **_LABELS,
                    "description": "Key/value labels to attach to the entry",
                },
                "resource_type": {
                    "type": "string",
                    "description": "Monitored resource type, e.g. global or gce_instance; defaults to global",
                },
                "resource_labels": {
                    **_LABELS,
                    "description": "Labels identifying the monitored resource",
                },
            },
            "required": ["log_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.list_logs",
        "provider": "gcp",
        "description": "List log names that have entries in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.delete_log",
        "provider": "gcp",
        "description": "Delete all entries in a log",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "log_id": {
                    "type": "string",
                    "description": "Log ID or full log name from gcp.logging.list_logs",
                    "x-enum-from": "gcp.logging.list_logs",
                },
            },
            "required": ["log_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.list_sinks",
        "provider": "gcp",
        "description": "List log sinks (exports) in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.get_sink",
        "provider": "gcp",
        "description": "Show where a sink routes logs, its filter and the identity that writes them",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "sink": {
                    "type": "string",
                    "description": "Sink name from gcp.logging.list_sinks",
                    "x-enum-from": "gcp.logging.list_sinks",
                },
            },
            "required": ["sink"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.delete_sink",
        "provider": "gcp",
        "description": "Stop routing logs to a sink's destination and remove the sink",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "sink": {
                    "type": "string",
                    "description": "Sink name from gcp.logging.list_sinks",
                    "x-enum-from": "gcp.logging.list_sinks",
                },
            },
            "required": ["sink"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.list_metrics",
        "provider": "gcp",
        "description": "List log-based metrics in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Resource Manager: projects, folders, organizations ---
    {
        "capability_id": "gcp.projects.search",
        "provider": "gcp",
        "description": "Search projects you can see, with an optional query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query, e.g. labels.env:prod or parent:folders/123",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.projects.get_iam_policy",
        "provider": "gcp",
        "description": "Show which principals hold which roles on a project, with the etag needed to change it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.projects.test_iam_permissions",
        "provider": "gcp",
        "description": "Check which of the given IAM permissions you hold on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "permissions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Permissions to test, e.g. compute.instances.start",
                    "minItems": 1,
                },
            },
            "required": ["permissions"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.projects.update",
        "provider": "gcp",
        "description": "Change a project's display name or labels",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "display_name": {
                    "type": "string",
                    "description": "New display name for the project",
                },
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the project's labels",
                },
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.delete",
        "provider": "gcp",
        "description": "Mark a project for deletion; it can be restored for 30 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
            },
            "required": ["project_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.undelete",
        "provider": "gcp",
        "description": "Restore a project that is pending deletion",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
            },
            "required": ["project_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.folders.list",
        "provider": "gcp",
        "description": "List folders directly under an organization or folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent": {
                    "type": "string",
                    "description": "Parent as organizations/{id} or folders/{id}",
                },
                "show_deleted": {
                    "type": "boolean",
                    "description": "Include folders pending deletion",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["parent"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.folders.get",
        "provider": "gcp",
        "description": "Show a folder's display name, parent and lifecycle state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from gcp.folders.list, e.g. 123456789",
                    "x-enum-from": "gcp.folders.list",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.organizations.search",
        "provider": "gcp",
        "description": "List organizations you can see",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query, e.g. domain:example.com",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.organizations.get",
        "provider": "gcp",
        "description": "Show an organization's display name, domain and lifecycle state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID from gcp.organizations.search",
                    "x-enum-from": "gcp.organizations.search",
                },
            },
            "required": ["organization_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- BigQuery: datasets, tables, rows, jobs ---
    {
        "capability_id": "gcp.bigquery.get_dataset",
        "provider": "gcp",
        "description": "Get a BigQuery dataset's settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
            },
            "required": ["dataset_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.create_dataset",
        "provider": "gcp",
        "description": "Add an empty dataset in a chosen location to hold tables",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "ID for the new dataset; letters, numbers and underscores",
                },
                "location": {
                    "type": "string",
                    "description": "Dataset location, e.g. US, EU or us-central1",
                },
                "friendly_name": {
                    "type": "string",
                    "description": "Human-readable name",
                },
                "description": {"type": "string", "description": "Dataset description"},
                "labels": _LABELS,
                "default_table_expiration_ms": {
                    "type": "integer",
                    "description": "Default lifetime for new tables in milliseconds",
                    "minimum": 3600000,
                },
            },
            "required": ["dataset_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.delete_dataset",
        "provider": "gcp",
        "description": "Remove a dataset; set delete_contents to also drop its tables",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "delete_contents": {
                    "type": "boolean",
                    "description": "Also delete all tables in the dataset; fails on non-empty if false",
                },
            },
            "required": ["dataset_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.get_table",
        "provider": "gcp",
        "description": "Get a BigQuery table's schema and stats",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
            },
            "required": ["dataset_id", "table_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.create_table",
        "provider": "gcp",
        "description": "Add an empty table with the given column schema",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {"type": "string", "description": "ID for the new table"},
                "fields": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Column name"},
                            "type": {
                                "type": "string",
                                "description": "Column type, e.g. STRING, INT64, TIMESTAMP, RECORD",
                            },
                            "mode": {
                                "type": "string",
                                "enum": ["NULLABLE", "REQUIRED", "REPEATED"],
                                "description": "Column mode; defaults to NULLABLE",
                            },
                            "description": {
                                "type": "string",
                                "description": "Column description",
                            },
                            "fields": {
                                "type": "array",
                                "items": {"type": "object"},
                                "description": "Nested columns for RECORD type",
                            },
                        },
                        "required": ["name", "type"],
                    },
                    "description": "Table columns",
                },
                "description": {"type": "string", "description": "Table description"},
                "labels": _LABELS,
                "partition_field": {
                    "type": "string",
                    "description": "TIMESTAMP or DATE column to partition by",
                },
                "partition_type": {
                    "type": "string",
                    "enum": ["HOUR", "DAY", "MONTH", "YEAR"],
                    "description": "Partition granularity; defaults to DAY",
                },
                "expiration_ms": {
                    "type": "integer",
                    "description": "Table expiry as epoch milliseconds",
                    "minimum": 0,
                },
            },
            "required": ["dataset_id", "table_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.delete_table",
        "provider": "gcp",
        "description": "Permanently drop a table and its rows",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
            },
            "required": ["dataset_id", "table_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.list_table_data",
        "provider": "gcp",
        "description": "Read rows from a BigQuery table without running a query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum rows to return",
                    "minimum": 1,
                    "maximum": 10000,
                },
                "page_token": _PAGE_TOKEN,
                "start_index": {
                    "type": "integer",
                    "description": "Zero-based row to start reading from",
                    "minimum": 0,
                },
                "selected_fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Columns to return; defaults to all",
                },
            },
            "required": ["dataset_id", "table_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.insert_rows",
        "provider": "gcp",
        "description": "Stream rows into a BigQuery table",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "rows": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "json": {
                                "type": "object",
                                "description": "Row values keyed by column name",
                            },
                            "insert_id": {
                                "type": "string",
                                "description": "Unique ID so BigQuery can drop duplicate retries",
                            },
                        },
                        "required": ["json"],
                    },
                    "description": "Rows to insert",
                    "minItems": 1,
                    "maxItems": 10000,
                },
                "skip_invalid_rows": {
                    "type": "boolean",
                    "description": "Insert valid rows even if some rows are invalid",
                },
                "ignore_unknown_values": {
                    "type": "boolean",
                    "description": "Ignore values for columns not in the schema",
                },
            },
            "required": ["dataset_id", "table_id", "rows"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.list_jobs",
        "provider": "gcp",
        "description": "Show recent query, load, copy and export jobs with their state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "all_users": {
                    "type": "boolean",
                    "description": "Include jobs from all users, not only yours",
                },
                "state_filter": {
                    "type": "string",
                    "enum": ["done", "pending", "running"],
                    "description": "Only jobs in this state",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum jobs to return",
                    "minimum": 1,
                    "maximum": 1000,
                },
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.get_job",
        "provider": "gcp",
        "description": "Get a BigQuery job's status and stats",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "job_id": {
                    "type": "string",
                    "description": "Job ID from gcp.bigquery.list_jobs",
                    "x-enum-from": "gcp.bigquery.list_jobs",
                },
                "location": {
                    "type": "string",
                    "description": "Job location, e.g. US or EU; needed for jobs outside US and EU",
                },
            },
            "required": ["job_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.cancel_job",
        "provider": "gcp",
        "description": "Request cancellation of a running BigQuery job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "job_id": {
                    "type": "string",
                    "description": "Job ID from gcp.bigquery.list_jobs",
                    "x-enum-from": "gcp.bigquery.list_jobs",
                },
                "location": {
                    "type": "string",
                    "description": "Job location, e.g. US or EU; needed for jobs outside US and EU",
                },
            },
            "required": ["job_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.get_query_results",
        "provider": "gcp",
        "description": "Get result rows of a finished BigQuery query job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "job_id": {
                    "type": "string",
                    "description": "Job ID from gcp.bigquery.list_jobs",
                    "x-enum-from": "gcp.bigquery.list_jobs",
                },
                "location": {
                    "type": "string",
                    "description": "Job location, e.g. US or EU; needed for jobs outside US and EU",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum rows to return",
                    "minimum": 1,
                    "maximum": 10000,
                },
                "page_token": _PAGE_TOKEN,
                "timeout_ms": {
                    "type": "integer",
                    "description": "How long to wait for the job to finish, in milliseconds",
                    "minimum": 0,
                    "maximum": 60000,
                },
            },
            "required": ["job_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Pub/Sub: topic and subscription management ---
    {
        "capability_id": "gcp.pubsub.get_topic",
        "provider": "gcp",
        "description": "Show a topic's labels, retention and attached schema",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "topic": {
                    "type": "string",
                    "description": "Topic ID or full name from gcp.pubsub.list_topics",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
            },
            "required": ["topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.create_topic",
        "provider": "gcp",
        "description": "Add a topic that publishers can send messages to",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "topic": {"type": "string", "description": "ID for the new topic"},
                "labels": _LABELS,
                "message_retention_seconds": {
                    "type": "integer",
                    "description": "How long to keep messages, in seconds, from 600 to 2678400",
                    "minimum": 600,
                    "maximum": 2678400,
                },
            },
            "required": ["topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.delete_topic",
        "provider": "gcp",
        "description": "Delete a Pub/Sub topic; its subscriptions stay but detach",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "topic": {
                    "type": "string",
                    "description": "Topic ID or full name from gcp.pubsub.list_topics",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
            },
            "required": ["topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.get_subscription",
        "provider": "gcp",
        "description": "Show a subscription's topic, ack deadline, push endpoint and filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
            },
            "required": ["subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.create_subscription",
        "provider": "gcp",
        "description": "Create a pull or push subscription on a Pub/Sub topic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "ID for the new subscription",
                },
                "topic": {
                    "type": "string",
                    "description": "Topic ID or full name from gcp.pubsub.list_topics",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "ack_deadline_seconds": {
                    "type": "integer",
                    "description": "Seconds a subscriber has to ack a message, 10 to 600",
                    "minimum": 10,
                    "maximum": 600,
                },
                "push_endpoint": {
                    "type": "string",
                    "description": "HTTPS URL to push messages to; omit for a pull subscription",
                },
                "filter": {
                    "type": "string",
                    "description": 'Attribute filter, e.g. attributes.type = "order"',
                },
                "retain_acked_messages": {
                    "type": "boolean",
                    "description": "Keep acked messages for replay with seek",
                },
                "message_retention_seconds": {
                    "type": "integer",
                    "description": "How long to keep messages, in seconds, from 600 to 2678400",
                    "minimum": 600,
                    "maximum": 2678400,
                },
                "enable_message_ordering": {
                    "type": "boolean",
                    "description": "Deliver messages with the same ordering key in order",
                },
                "labels": _LABELS,
            },
            "required": ["subscription", "topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.delete_subscription",
        "provider": "gcp",
        "description": "Remove a subscription and drop its unacknowledged messages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
            },
            "required": ["subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.pull",
        "provider": "gcp",
        "description": "Pull messages from a subscription; they redeliver unless acknowledged",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
                "max_messages": {
                    "type": "integer",
                    "description": "Maximum messages to return; defaults to 10",
                    "minimum": 1,
                    "maximum": 1000,
                },
            },
            "required": ["subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.acknowledge",
        "provider": "gcp",
        "description": "Acknowledge pulled messages so they are not redelivered",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
                "ack_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "ack_id values from gcp.pubsub.pull",
                    "minItems": 1,
                },
            },
            "required": ["subscription", "ack_ids"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Secret Manager: secret and version metadata ---
    {
        "capability_id": "gcp.secrets.list",
        "provider": "gcp",
        "description": "List Secret Manager secrets in a project (metadata only, no values)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("labels.env=prod"),
                "page_size": _page_size(25000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.get",
        "provider": "gcp",
        "description": "Get a Secret Manager secret's metadata (no value)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID or full name from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
            },
            "required": ["secret"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.create",
        "provider": "gcp",
        "description": "Create an empty Secret Manager secret; add a value with add_version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret_id": {
                    "type": "string",
                    "description": "ID for the new secret; letters, numbers, dashes, underscores",
                },
                "replica_locations": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Regions to store the secret in; omit for automatic replication",
                },
                "labels": _LABELS,
                "ttl_seconds": {
                    "type": "integer",
                    "description": "Delete the secret automatically after this many seconds",
                    "minimum": 1,
                },
            },
            "required": ["secret_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.delete",
        "provider": "gcp",
        "description": "Delete a Secret Manager secret and all its versions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID or full name from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
            },
            "required": ["secret"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.list_versions",
        "provider": "gcp",
        "description": "List versions of a secret and their state (no values)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID or full name from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "filter": _filter("state:ENABLED"),
                "page_size": _page_size(25000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["secret"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.add_version",
        "provider": "gcp",
        "description": "Store a new value as the latest version of a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID or full name from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "value": {
                    "type": "string",
                    "description": "Secret value to store; it is not returned",
                },
                "value_encoding": {
                    "type": "string",
                    "enum": ["utf8", "base64"],
                    "description": "Set to base64 when value is base64-encoded binary",
                },
            },
            "required": ["secret", "value"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.disable_version",
        "provider": "gcp",
        "description": "Disable a secret version so it cannot be read",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID or full name from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.secrets.list_versions, or latest",
                    "x-enum-from": "gcp.secrets.list_versions",
                },
            },
            "required": ["secret", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.enable_version",
        "provider": "gcp",
        "description": "Re-enable a disabled secret version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID or full name from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.secrets.list_versions, or latest",
                    "x-enum-from": "gcp.secrets.list_versions",
                },
            },
            "required": ["secret", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.destroy_version",
        "provider": "gcp",
        "description": "Permanently destroy a secret version's value",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID or full name from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.secrets.list_versions, or latest",
                    "x-enum-from": "gcp.secrets.list_versions",
                },
            },
            "required": ["secret", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- IAM: service accounts and roles ---
    {
        "capability_id": "gcp.iam.list_service_accounts",
        "provider": "gcp",
        "description": "Show the service accounts in a project with their email and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(100),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.get_service_account",
        "provider": "gcp",
        "description": "Show a service account's email, display name and disabled state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.create_service_account",
        "provider": "gcp",
        "description": "Add a service account identity that workloads can run as",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "account_id": {
                    "type": "string",
                    "description": "Account ID, 6 to 30 lowercase letters, digits or dashes",
                },
                "display_name": {
                    "type": "string",
                    "description": "Human-readable name",
                },
                "description": {
                    "type": "string",
                    "description": "What the account is for",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.delete_service_account",
        "provider": "gcp",
        "description": "Remove a service account; workloads using it lose access",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.disable_service_account",
        "provider": "gcp",
        "description": "Disable a service account so it cannot authenticate",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.enable_service_account",
        "provider": "gcp",
        "description": "Re-enable a disabled service account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.list_service_account_keys",
        "provider": "gcp",
        "description": "List a service account's keys (metadata only, no key material)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
                "key_type": {
                    "type": "string",
                    "enum": ["USER_MANAGED", "SYSTEM_MANAGED"],
                    "description": "Only keys of this type",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.list_roles",
        "provider": "gcp",
        "description": "List predefined IAM roles, or a project's custom roles",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "custom": {
                    "type": "boolean",
                    "description": "List the project's custom roles instead of predefined roles",
                },
                "include_permissions": {
                    "type": "boolean",
                    "description": "Include each role's permissions",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.get_role",
        "provider": "gcp",
        "description": "Show a role's title, stage and the permissions it grants",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "description": "Role name from gcp.iam.list_roles, e.g. roles/viewer",
                    "x-enum-from": "gcp.iam.list_roles",
                },
            },
            "required": ["role"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Service Usage: enable and disable APIs ---
    {
        "capability_id": "gcp.serviceusage.list_services",
        "provider": "gcp",
        "description": "List Google Cloud APIs for a project and whether each is enabled",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "state": {
                    "type": "string",
                    "enum": ["ENABLED", "DISABLED"],
                    "description": "Only services in this state",
                },
                "page_size": _page_size(200),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.serviceusage.get_service",
        "provider": "gcp",
        "description": "Get whether one Google Cloud API is enabled for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "API service name from gcp.serviceusage.list_services, e.g. compute.googleapis.com",
                    "x-enum-from": "gcp.serviceusage.list_services",
                },
            },
            "required": ["service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.serviceusage.enable_service",
        "provider": "gcp",
        "description": "Enable a Google Cloud API for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "API service name from gcp.serviceusage.list_services, e.g. compute.googleapis.com",
                    "x-enum-from": "gcp.serviceusage.list_services",
                },
            },
            "required": ["service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.serviceusage.disable_service",
        "provider": "gcp",
        "description": "Disable a Google Cloud API for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "API service name from gcp.serviceusage.list_services, e.g. compute.googleapis.com",
                    "x-enum-from": "gcp.serviceusage.list_services",
                },
                "disable_dependent_services": {
                    "type": "boolean",
                    "description": "Also disable services that depend on this one",
                },
                "check_usage": {
                    "type": "boolean",
                    "description": "Refuse if the API was used recently; defaults to true",
                },
            },
            "required": ["service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Monitoring: metrics and alerting ---
    {
        "capability_id": "gcp.monitoring.list_time_series",
        "provider": "gcp",
        "description": "Read metric data points for a time window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": {
                    "type": "string",
                    "description": 'Metric filter, e.g. metric.type="compute.googleapis.com/instance/cpu/utilization"',
                },
                "start_time": {
                    "type": "string",
                    "description": "Window start as RFC 3339, e.g. 2026-01-01T00:00:00Z",
                },
                "end_time": {
                    "type": "string",
                    "description": "Window end as RFC 3339; defaults to now",
                },
                "alignment_period_seconds": {
                    "type": "integer",
                    "description": "Bucket size in seconds for aligning points",
                    "minimum": 60,
                },
                "per_series_aligner": {
                    "type": "string",
                    "enum": [
                        "ALIGN_NONE",
                        "ALIGN_DELTA",
                        "ALIGN_RATE",
                        "ALIGN_INTERPOLATE",
                        "ALIGN_NEXT_OLDER",
                        "ALIGN_MIN",
                        "ALIGN_MAX",
                        "ALIGN_MEAN",
                        "ALIGN_COUNT",
                        "ALIGN_SUM",
                        "ALIGN_STDDEV",
                        "ALIGN_COUNT_TRUE",
                        "ALIGN_COUNT_FALSE",
                        "ALIGN_FRACTION_TRUE",
                        "ALIGN_PERCENTILE_99",
                        "ALIGN_PERCENTILE_95",
                        "ALIGN_PERCENTILE_50",
                        "ALIGN_PERCENTILE_05",
                        "ALIGN_PERCENT_CHANGE",
                    ],
                    "description": "How to align points in each bucket",
                },
                "cross_series_reducer": {
                    "type": "string",
                    "enum": [
                        "REDUCE_NONE",
                        "REDUCE_MEAN",
                        "REDUCE_MIN",
                        "REDUCE_MAX",
                        "REDUCE_SUM",
                        "REDUCE_STDDEV",
                        "REDUCE_COUNT",
                        "REDUCE_COUNT_TRUE",
                        "REDUCE_COUNT_FALSE",
                        "REDUCE_FRACTION_TRUE",
                        "REDUCE_PERCENTILE_99",
                        "REDUCE_PERCENTILE_95",
                        "REDUCE_PERCENTILE_50",
                        "REDUCE_PERCENTILE_05",
                    ],
                    "description": "How to combine series after aligning",
                },
                "group_by_fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Labels to keep when reducing, e.g. resource.labels.zone",
                },
                "headers_only": {
                    "type": "boolean",
                    "description": "Return series labels without data points",
                },
                "page_size": _page_size(100000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["filter", "start_time"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_metric_descriptors",
        "provider": "gcp",
        "description": "List metric types available in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter(
                    'metric.type = starts_with("compute.googleapis.com")'
                ),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_alert_policies",
        "provider": "gcp",
        "description": "List alerting policies in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("enabled = true"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- GKE: clusters and node pools ---
    {
        "capability_id": "gcp.container.list_clusters",
        "provider": "gcp",
        "description": "List GKE clusters in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone, or - for all locations; defaults to -",
                },
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.get_cluster",
        "provider": "gcp",
        "description": "Get a GKE cluster (credentials removed)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
            },
            "required": ["location", "cluster"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.list_node_pools",
        "provider": "gcp",
        "description": "List node pools of a GKE cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
            },
            "required": ["location", "cluster"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud SQL: instances, databases, backups ---
    {
        "capability_id": "gcp.sql.list_instances",
        "provider": "gcp",
        "description": "Show database instances with engine version, tier, state and IP addresses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("settings.tier:db-custom-*"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.get_instance",
        "provider": "gcp",
        "description": "Show an instance's engine version, tier, state, region and IP addresses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Cloud SQL instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.list_databases",
        "provider": "gcp",
        "description": "Show the databases on an instance with their charset and collation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Cloud SQL instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.restart_instance",
        "provider": "gcp",
        "description": "Restart the database server; open connections are dropped",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Cloud SQL instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.list_backup_runs",
        "provider": "gcp",
        "description": "Show past and scheduled backups of an instance with their status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Cloud SQL instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Build: builds and triggers ---
    {
        "capability_id": "gcp.cloudbuild.list_builds",
        "provider": "gcp",
        "description": "List Cloud Build builds, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "filter": _filter('status="FAILURE"'),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.get_build",
        "provider": "gcp",
        "description": "Get a Cloud Build build and its step status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "build_id": {
                    "type": "string",
                    "description": "Build ID from gcp.cloudbuild.list_builds",
                    "x-enum-from": "gcp.cloudbuild.list_builds",
                },
            },
            "required": ["build_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.cancel_build",
        "provider": "gcp",
        "description": "Stop a queued or running build",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "build_id": {
                    "type": "string",
                    "description": "Build ID from gcp.cloudbuild.list_builds",
                    "x-enum-from": "gcp.cloudbuild.list_builds",
                },
            },
            "required": ["build_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.list_triggers",
        "provider": "gcp",
        "description": "Show the triggers that start builds, with their source and filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.run_trigger",
        "provider": "gcp",
        "description": "Run a Cloud Build trigger, optionally on a branch, tag or commit",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "trigger_id": {
                    "type": "string",
                    "description": "Trigger ID from gcp.cloudbuild.list_triggers",
                    "x-enum-from": "gcp.cloudbuild.list_triggers",
                },
                "branch": {
                    "type": "string",
                    "description": "Branch to build, e.g. main",
                },
                "tag": {"type": "string", "description": "Tag to build, e.g. v1.2.0"},
                "commit_sha": {
                    "type": "string",
                    "description": "Exact commit SHA to build",
                },
            },
            "required": ["trigger_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Scheduler: cron jobs ---
    {
        "capability_id": "gcp.scheduler.list_jobs",
        "provider": "gcp",
        "description": "Show cron jobs in a region with their schedule, target and state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.scheduler.get_job",
        "provider": "gcp",
        "description": "Show a cron job's schedule, target, state and last attempt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.scheduler.list_jobs",
                    "x-enum-from": "gcp.scheduler.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.scheduler.pause_job",
        "provider": "gcp",
        "description": "Pause a Cloud Scheduler job so it stops firing",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.scheduler.list_jobs",
                    "x-enum-from": "gcp.scheduler.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.scheduler.resume_job",
        "provider": "gcp",
        "description": "Start running a paused cron job on its schedule again",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.scheduler.list_jobs",
                    "x-enum-from": "gcp.scheduler.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.scheduler.run_job",
        "provider": "gcp",
        "description": "Fire a Cloud Scheduler job now, outside its schedule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.scheduler.list_jobs",
                    "x-enum-from": "gcp.scheduler.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.scheduler.delete_job",
        "provider": "gcp",
        "description": "Remove a cron job so it never runs again",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.scheduler.list_jobs",
                    "x-enum-from": "gcp.scheduler.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Artifact Registry: repositories, packages, images ---
    {
        "capability_id": "gcp.artifactregistry.list_repositories",
        "provider": "gcp",
        "description": "Show repositories in a region with their format and mode",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "filter": _filter('name="projects/p/locations/us/repositories/app"'),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.list_packages",
        "provider": "gcp",
        "description": "Show the packages stored in a repository with their update times",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "filter": _filter(
                    'name="projects/p/locations/us/repositories/app/packages/web"'
                ),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "repository"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.list_docker_images",
        "provider": "gcp",
        "description": "Show container images in a repository with tags, size and upload time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field, e.g. update_time desc",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "repository"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Cloud DNS: zones and record sets ---
    {
        "capability_id": "gcp.dns.list_managed_zones",
        "provider": "gcp",
        "description": "Show DNS zones with their domain, visibility and name servers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dns_name": {
                    "type": "string",
                    "description": "Only the zone for this domain, e.g. example.com.",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.dns.get_managed_zone",
        "provider": "gcp",
        "description": "Get a Cloud DNS managed zone and its name servers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Managed zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.dns.list_record_sets",
        "provider": "gcp",
        "description": "List DNS record sets in a managed zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Managed zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
                "name": {
                    "type": "string",
                    "description": "Only records with this full name, e.g. www.example.com.",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "A",
                        "AAAA",
                        "CAA",
                        "CNAME",
                        "DNSKEY",
                        "DS",
                        "HTTPS",
                        "MX",
                        "NAPTR",
                        "NS",
                        "PTR",
                        "SOA",
                        "SPF",
                        "SRV",
                        "SSHFP",
                        "SVCB",
                        "TLSA",
                        "TXT",
                    ],
                    "description": "Only records of this type; needs name",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.dns.create_record_set",
        "provider": "gcp",
        "description": "Create a DNS record set in a managed zone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Managed zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
                "name": {
                    "type": "string",
                    "description": "Full record name, e.g. www.example.com.",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "A",
                        "AAAA",
                        "CAA",
                        "CNAME",
                        "DNSKEY",
                        "DS",
                        "HTTPS",
                        "MX",
                        "NAPTR",
                        "NS",
                        "PTR",
                        "SOA",
                        "SPF",
                        "SRV",
                        "SSHFP",
                        "SVCB",
                        "TLSA",
                        "TXT",
                    ],
                    "description": "Record type",
                },
                "ttl": {
                    "type": "integer",
                    "description": "Time to live in seconds; defaults to 300",
                    "minimum": 0,
                    "maximum": 2147483647,
                },
                "rrdatas": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Record values, e.g. 203.0.113.10 for an A record",
                    "minItems": 1,
                },
            },
            "required": ["zone", "name", "type", "rrdatas"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.delete_record_set",
        "provider": "gcp",
        "description": "Delete a DNS record set from a managed zone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Managed zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
                "name": {
                    "type": "string",
                    "description": "Full record name from gcp.dns.list_record_sets",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "A",
                        "AAAA",
                        "CAA",
                        "CNAME",
                        "DNSKEY",
                        "DS",
                        "HTTPS",
                        "MX",
                        "NAPTR",
                        "NS",
                        "PTR",
                        "SOA",
                        "SPF",
                        "SRV",
                        "SSHFP",
                        "SVCB",
                        "TLSA",
                        "TXT",
                    ],
                    "description": "Record type of the set to delete",
                },
            },
            "required": ["zone", "name", "type"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Billing: accounts and project linkage ---
    {
        "capability_id": "gcp.billing.list_accounts",
        "provider": "gcp",
        "description": "List Cloud Billing accounts you can see",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": _filter("open=true"),
                "page_size": _page_size(100),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.billing.get_project_billing_info",
        "provider": "gcp",
        "description": "Get which billing account a project uses and if billing is on",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Storage: IAM, retention, notifications, ACLs, HMAC keys ---
    {
        "capability_id": "gcp.storage.set_bucket_iam_policy",
        "provider": "gcp",
        "description": "Replace the IAM policy bindings on a Cloud Storage bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.storage.get_bucket_iam_policy to avoid lost updates",
                },
            },
            "required": ["bucket", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.test_bucket_iam_permissions",
        "provider": "gcp",
        "description": "Check which storage permissions you hold on a bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "permissions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Permissions to check, e.g. storage.objects.get",
                },
            },
            "required": ["bucket", "permissions"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.lock_retention_policy",
        "provider": "gcp",
        "description": "Permanently lock a bucket's retention policy (cannot be undone)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "metageneration": {
                    "type": "string",
                    "description": "metageneration from gcp.storage.get_bucket; lock fails if it changed",
                },
            },
            "required": ["bucket", "metageneration"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.get_notification",
        "provider": "gcp",
        "description": "Get one Pub/Sub notification config on a bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "notification_id": _GCS_NOTIFICATION,
            },
            "required": ["bucket", "notification_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.create_notification",
        "provider": "gcp",
        "description": "Send bucket object change events to a Pub/Sub topic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "bucket": _BUCKET,
                "topic": {
                    "type": "string",
                    "description": "Topic name or full path from gcp.pubsub.list_topics",
                },
                "event_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "OBJECT_FINALIZE",
                            "OBJECT_METADATA_UPDATE",
                            "OBJECT_DELETE",
                            "OBJECT_ARCHIVE",
                        ],
                    },
                    "description": "Events to send; all events when left out",
                },
                "payload_format": {
                    "type": "string",
                    "enum": ["JSON_API_V1", "NONE"],
                    "description": "Message body format; JSON_API_V1 sends object metadata",
                },
                "object_name_prefix": {
                    "type": "string",
                    "description": "Only send events for objects whose name starts with this",
                },
                "custom_attributes": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Extra attributes to add to every message",
                },
            },
            "required": ["bucket", "topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.delete_notification",
        "provider": "gcp",
        "description": "Delete a Pub/Sub notification config from a bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "notification_id": _GCS_NOTIFICATION,
            },
            "required": ["bucket", "notification_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.list_bucket_acl",
        "provider": "gcp",
        "description": "List the legacy access control entries on a bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {"bucket": _BUCKET},
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.grant_bucket_acl",
        "provider": "gcp",
        "description": "Add an access control entry to a bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "entity": _ACL_ENTITY,
                "role": {
                    "type": "string",
                    "enum": ["OWNER", "WRITER", "READER"],
                    "description": "Access level to grant on the bucket",
                },
            },
            "required": ["bucket", "entity", "role"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.revoke_bucket_acl",
        "provider": "gcp",
        "description": "Remove an access control entry from a bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "entity": {
                    **_ACL_ENTITY,
                    "description": "Entity from gcp.storage.list_bucket_acl",
                    "x-enum-from": "gcp.storage.list_bucket_acl",
                },
            },
            "required": ["bucket", "entity"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.list_default_object_acl",
        "provider": "gcp",
        "description": "List the default access entries applied to new objects in a bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {"bucket": _BUCKET},
            "required": ["bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.grant_default_object_acl",
        "provider": "gcp",
        "description": "Add a default access entry applied to new objects in a bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "entity": _ACL_ENTITY,
                "role": _OBJECT_ACL_ROLE,
            },
            "required": ["bucket", "entity", "role"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.revoke_default_object_acl",
        "provider": "gcp",
        "description": "Remove a default object access entry from a bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "entity": {
                    **_ACL_ENTITY,
                    "description": "Entity from gcp.storage.list_default_object_acl",
                    "x-enum-from": "gcp.storage.list_default_object_acl",
                },
            },
            "required": ["bucket", "entity"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.list_object_acl",
        "provider": "gcp",
        "description": "List the access control entries on an object",
        "parameter_schema": {
            "type": "object",
            "properties": {"bucket": _BUCKET, "object": _GCS_OBJECT},
            "required": ["bucket", "object"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.grant_object_acl",
        "provider": "gcp",
        "description": "Add an access control entry to an object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "object": _GCS_OBJECT,
                "entity": _ACL_ENTITY,
                "role": _OBJECT_ACL_ROLE,
            },
            "required": ["bucket", "object", "entity", "role"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.revoke_object_acl",
        "provider": "gcp",
        "description": "Remove an access control entry from an object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": _BUCKET,
                "object": _GCS_OBJECT,
                "entity": {
                    **_ACL_ENTITY,
                    "description": "Entity from gcp.storage.list_object_acl",
                    "x-enum-from": "gcp.storage.list_object_acl",
                },
            },
            "required": ["bucket", "object", "entity"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.list_hmac_keys",
        "provider": "gcp",
        "description": "List HMAC key metadata for service accounts in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service_account_email": {
                    "type": "string",
                    "description": "Only keys of this service account from gcp.iam.list_service_accounts",
                },
                "show_deleted": {
                    "type": "boolean",
                    "description": "Include keys that were deleted",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.get_hmac_key",
        "provider": "gcp",
        "description": "Get metadata of one HMAC key (never the secret)",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _PROJECT, "access_id": _HMAC_ACCESS_ID},
            "required": ["access_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.storage.update_hmac_key",
        "provider": "gcp",
        "description": "Activate or deactivate an HMAC key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "access_id": _HMAC_ACCESS_ID,
                "state": {
                    "type": "string",
                    "enum": ["ACTIVE", "INACTIVE"],
                    "description": "New key state; a key must be INACTIVE before delete",
                },
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.storage.get_hmac_key to avoid lost updates",
                },
            },
            "required": ["access_id", "state"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.storage.delete_hmac_key",
        "provider": "gcp",
        "description": "Permanently remove an HMAC key; it must be INACTIVE first",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _PROJECT, "access_id": _HMAC_ACCESS_ID},
            "required": ["access_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Compute Engine: provisioning, templates, groups, load balancing ---
    {
        "capability_id": "gcp.compute.create_instance",
        "provider": "gcp",
        "description": "Create a Compute Engine VM with a boot disk and one network interface",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": {"type": "string", "description": "Name for the new instance"},
                "machine_type": {
                    "type": "string",
                    "description": "Machine type from gcp.compute.list_machine_types, e.g. e2-small",
                },
                "source_image": {
                    "type": "string",
                    "description": "Boot image path, e.g. projects/debian-cloud/global/images/family/debian-12",
                },
                "disk_size_gb": {
                    "type": "integer",
                    "minimum": 10,
                    "description": "Boot disk size in GB; defaults to the image size",
                },
                "disk_type": {
                    "type": "string",
                    "description": "Boot disk type, e.g. pd-balanced or pd-ssd",
                },
                "network": _SHARED_NETWORK,
                "subnetwork": {
                    "type": "string",
                    "description": "Subnetwork from gcp.compute.list_subnetworks, or a host project's full subnetwork name",
                },
                "external_ip": {
                    "type": "boolean",
                    "description": "Give the VM an ephemeral public IP; true when left out",
                },
                "labels": _LABELS,
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Network tags used by firewall rules",
                },
                "metadata": _METADATA,
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run as",
                },
                "spot": {
                    "type": "boolean",
                    "description": "Create a Spot VM that Google can stop at any time",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["zone", "name", "machine_type", "source_image"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.set_instance_metadata",
        "provider": "gcp",
        "description": "Set metadata keys on an instance, merged with the existing keys",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": _INSTANCE,
                "metadata": {
                    **_METADATA,
                    "description": "Keys to set; a null value removes that key",
                },
                "replace": {
                    "type": "boolean",
                    "description": "Drop every key not listed instead of merging",
                },
            },
            "required": ["zone", "name", "metadata"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.set_instance_tags",
        "provider": "gcp",
        "description": "Replace the network tags on an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": _INSTANCE,
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Full list of network tags; an empty list removes all",
                },
            },
            "required": ["zone", "name", "tags"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.attach_disk",
        "provider": "gcp",
        "description": "Attach an existing persistent disk to an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": _INSTANCE,
                "disk": _DISK,
                "device_name": {
                    "type": "string",
                    "description": "Device name the guest sees; defaults to the disk name",
                },
                "mode": {
                    "type": "string",
                    "enum": ["READ_WRITE", "READ_ONLY"],
                    "description": "Attach mode; READ_WRITE when left out",
                },
                "auto_delete": {
                    "type": "boolean",
                    "description": "Delete the disk when the instance is deleted",
                },
            },
            "required": ["zone", "name", "disk"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.detach_disk",
        "provider": "gcp",
        "description": "Unplug a disk from a VM without deleting the disk",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "name": _INSTANCE,
                "device_name": {
                    "type": "string",
                    "description": "Device name of the attached disk from gcp.compute.get_instance",
                },
            },
            "required": ["zone", "name", "device_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.create_disk",
        "provider": "gcp",
        "description": "Create a persistent disk, blank or from an image or snapshot",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "disk": {"type": "string", "description": "Name for the new disk"},
                "size_gb": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Disk size in GB",
                },
                "type": {
                    "type": "string",
                    "description": "Disk type, e.g. pd-balanced or pd-ssd",
                },
                "source_image": {
                    "type": "string",
                    "description": "Image path to copy, e.g. projects/debian-cloud/global/images/family/debian-12",
                },
                "source_snapshot": {
                    "type": "string",
                    "description": "Snapshot from gcp.compute.list_snapshots to restore",
                    "x-enum-from": "gcp.compute.list_snapshots",
                },
                "labels": _LABELS,
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["zone", "disk"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_instance_templates",
        "provider": "gcp",
        "description": "Show the VM templates in a project with their machine type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_instance_template",
        "provider": "gcp",
        "description": "Show the machine type, disks and network a template creates VMs with",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _PROJECT, "template": _TEMPLATE},
            "required": ["template"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_instance_template",
        "provider": "gcp",
        "description": "Delete an instance template not used by any group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _PROJECT, "template": _TEMPLATE},
            "required": ["template"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_instance_group_managers",
        "provider": "gcp",
        "description": "List managed instance groups in a zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_instance_group_manager",
        "provider": "gcp",
        "description": "Get a managed instance group's size, template and status",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _PROJECT, "zone": _ZONE, "group": _MIG},
            "required": ["zone", "group"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.resize_instance_group_manager",
        "provider": "gcp",
        "description": "Change the target number of VMs in a managed instance group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "group": _MIG,
                "size": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "New target size; VMs are added or deleted to match",
                },
            },
            "required": ["zone", "group", "size"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_managed_instances",
        "provider": "gcp",
        "description": "List the VMs in a managed instance group with their status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "group": _MIG,
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone", "group"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_backend_services",
        "provider": "gcp",
        "description": "List global backend services used by load balancers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("protocol = HTTPS"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_backend_service",
        "provider": "gcp",
        "description": "Show a load balancer backend's groups, protocol and health checks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "backend_service": {
                    "type": "string",
                    "description": "Backend service name from gcp.compute.list_backend_services",
                    "x-enum-from": "gcp.compute.list_backend_services",
                },
            },
            "required": ["backend_service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_forwarding_rules",
        "provider": "gcp",
        "description": "List load balancer forwarding rules, regional or global",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": {
                    **_REGION,
                    "description": "Region from gcp.compute.list_regions; omit for global rules",
                },
                "filter": _filter("IPProtocol = TCP"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_routers",
        "provider": "gcp",
        "description": "List Cloud Routers and their NAT configs in a region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "filter": _filter("name = nat-router"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["region"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_router_status",
        "provider": "gcp",
        "description": "Get live BGP peer and NAT status of a Cloud Router",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "router": {
                    "type": "string",
                    "description": "Router name from gcp.compute.list_routers",
                    "x-enum-from": "gcp.compute.list_routers",
                },
            },
            "required": ["region", "router"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_routes",
        "provider": "gcp",
        "description": "List VPC routes in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter('network = "https://.../networks/default"'),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_route",
        "provider": "gcp",
        "description": "Delete a static VPC route",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "route": {
                    "type": "string",
                    "description": "Route name from gcp.compute.list_routes",
                    "x-enum-from": "gcp.compute.list_routes",
                },
            },
            "required": ["route"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_ssl_certificates",
        "provider": "gcp",
        "description": "List global SSL certificates used by load balancers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("type = MANAGED"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_health_checks",
        "provider": "gcp",
        "description": "Show the probes load balancers use, with their protocol and port",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("type = HTTP"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.create_network",
        "provider": "gcp",
        "description": "Add a VPC network in auto or custom subnet mode",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "name": {"type": "string", "description": "Name for the new network"},
                "auto_create_subnetworks": {
                    "type": "boolean",
                    "description": "Create one subnet per region automatically; false gives custom mode",
                },
                "routing_mode": {
                    "type": "string",
                    "enum": ["REGIONAL", "GLOBAL"],
                    "description": "Dynamic routing mode for Cloud Routers; REGIONAL by default",
                },
                "mtu": {
                    "type": "integer",
                    "minimum": 1300,
                    "maximum": 8896,
                    "description": "Maximum transmission unit in bytes",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_network",
        "provider": "gcp",
        "description": "Delete a VPC network that has no subnets or instances left",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "network": {
                    **_NETWORK,
                    "description": "Network name from gcp.compute.list_networks",
                },
            },
            "required": ["network"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.reserve_address",
        "provider": "gcp",
        "description": "Reserve a static IP address, regional or global",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": {
                    **_REGION,
                    "description": "Region from gcp.compute.list_regions; omit for a global address",
                },
                "name": {"type": "string", "description": "Name for the address"},
                "address_type": {
                    "type": "string",
                    "enum": ["EXTERNAL", "INTERNAL"],
                    "description": "EXTERNAL for a public IP, INTERNAL for a VPC IP",
                },
                "address": {
                    "type": "string",
                    "description": "Specific IP to reserve; Google picks one when left out",
                },
                "subnetwork": {
                    "type": "string",
                    "description": "Subnetwork from gcp.compute.list_subnetworks for INTERNAL addresses",
                },
                "network_tier": {
                    "type": "string",
                    "enum": ["PREMIUM", "STANDARD"],
                    "description": "Network tier of an external address",
                },
                "ip_version": {
                    "type": "string",
                    "enum": ["IPV4", "IPV6"],
                    "description": "IP version of a global address",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.release_address",
        "provider": "gcp",
        "description": "Release a reserved static IP address",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": {
                    **_REGION,
                    "description": "Region of the address; omit for a global address",
                },
                "address_name": {
                    "type": "string",
                    "description": "Address name from gcp.compute.list_addresses",
                    "x-enum-from": "gcp.compute.list_addresses",
                },
            },
            "required": ["address_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Functions and Cloud Run: create and update ---
    {
        "capability_id": "gcp.functions.create",
        "provider": "gcp",
        "description": "Deploy a new 2nd gen Cloud Function from a source zip in Cloud Storage",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": {"type": "string", "description": "Name for the new function"},
                **_FUNCTION_FIELDS,
                "trigger_topic": {
                    "type": "string",
                    "description": "Pub/Sub topic from gcp.pubsub.list_topics; HTTP trigger when left out",
                },
                "retry_on_failure": {
                    "type": "boolean",
                    "description": "Retry failed Pub/Sub triggered runs",
                },
            },
            "required": [
                "location",
                "name",
                "runtime",
                "entry_point",
                "source_bucket",
                "source_object",
            ],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.functions.update",
        "provider": "gcp",
        "description": "Redeploy or reconfigure a Cloud Function; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": {
                    "type": "string",
                    "description": "Function name from gcp.functions.list",
                    "x-enum-from": "gcp.functions.list",
                },
                **_FUNCTION_FIELDS,
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.create_service",
        "provider": "gcp",
        "description": "Deploy a new Cloud Run service from a container image",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": {"type": "string", "description": "Name for the new service"},
                **_RUN_SERVICE_FIELDS,
            },
            "required": ["location", "name", "image"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.update_service",
        "provider": "gcp",
        "description": "Deploy a new revision of a Cloud Run service; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": _RUN_SERVICE,
                **_RUN_SERVICE_FIELDS,
                "send_all_traffic_to_latest": {
                    "type": "boolean",
                    "description": "Route 100% of traffic to the newest revision",
                },
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.get_service_iam_policy",
        "provider": "gcp",
        "description": "Get who may invoke or manage a Cloud Run service",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": _RUN_SERVICE,
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.set_service_iam_policy",
        "provider": "gcp",
        "description": "Replace the IAM policy of a Cloud Run service, e.g. to make it public",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": _RUN_SERVICE,
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.run.get_service_iam_policy to avoid lost updates",
                },
            },
            "required": ["location", "name", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.create_job",
        "provider": "gcp",
        "description": "Create a Cloud Run job from a container image",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {"type": "string", "description": "Name for the new job"},
                **_RUN_JOB_FIELDS,
            },
            "required": ["location", "job", "image"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.update_job",
        "provider": "gcp",
        "description": "Change a Cloud Run job's image or settings; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
                **_RUN_JOB_FIELDS,
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Logging: sink writes, exclusions, metrics, log buckets ---
    {
        "capability_id": "gcp.logging.create_sink",
        "provider": "gcp",
        "description": "Create a log sink that routes matching entries to a destination",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "sink": {"type": "string", "description": "Name for the new sink"},
                "destination": {
                    "type": "string",
                    "description": "Where to route logs, e.g. storage.googleapis.com/my-bucket",
                },
                "filter": {
                    "type": "string",
                    "description": "Logging query that selects entries, e.g. severity>=ERROR",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Turn it off without deleting it",
                },
            },
            "required": ["sink", "destination"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.update_sink",
        "provider": "gcp",
        "description": "Change a log sink's destination, filter or state",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "sink": {
                    "type": "string",
                    "description": "Sink name from gcp.logging.list_sinks",
                    "x-enum-from": "gcp.logging.list_sinks",
                },
                "destination": {
                    "type": "string",
                    "description": "Where to route logs, e.g. storage.googleapis.com/my-bucket",
                },
                "filter": {
                    "type": "string",
                    "description": "Logging query that selects entries, e.g. severity>=ERROR",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Turn it off without deleting it",
                },
            },
            "required": ["sink"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.list_exclusions",
        "provider": "gcp",
        "description": "List project log exclusions that drop entries before storage",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.get_exclusion",
        "provider": "gcp",
        "description": "Show which entries an exclusion filter drops and whether it is on",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "exclusion": {
                    "type": "string",
                    "description": "Exclusion name from gcp.logging.list_exclusions",
                    "x-enum-from": "gcp.logging.list_exclusions",
                },
            },
            "required": ["exclusion"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.create_exclusion",
        "provider": "gcp",
        "description": "Create a log exclusion that drops matching entries",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "exclusion": {
                    "type": "string",
                    "description": "Name for the new exclusion",
                },
                "filter": {
                    "type": "string",
                    "description": "Logging query that selects entries, e.g. severity>=ERROR",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Turn it off without deleting it",
                },
            },
            "required": ["exclusion", "filter"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.update_exclusion",
        "provider": "gcp",
        "description": "Change a log exclusion's filter, description or state",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "exclusion": {
                    "type": "string",
                    "description": "Exclusion name from gcp.logging.list_exclusions",
                    "x-enum-from": "gcp.logging.list_exclusions",
                },
                "filter": {
                    "type": "string",
                    "description": "Logging query that selects entries, e.g. severity>=ERROR",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Turn it off without deleting it",
                },
            },
            "required": ["exclusion"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.delete_exclusion",
        "provider": "gcp",
        "description": "Stop dropping the entries an exclusion matches and remove it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "exclusion": {
                    "type": "string",
                    "description": "Exclusion name from gcp.logging.list_exclusions",
                    "x-enum-from": "gcp.logging.list_exclusions",
                },
            },
            "required": ["exclusion"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.get_metric",
        "provider": "gcp",
        "description": "Get a logs-based metric",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "metric": {
                    "type": "string",
                    "description": "Metric name from gcp.logging.list_metrics",
                    "x-enum-from": "gcp.logging.list_metrics",
                },
            },
            "required": ["metric"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.create_metric",
        "provider": "gcp",
        "description": "Create a counter logs-based metric",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "metric": {"type": "string", "description": "Name for the new metric"},
                "filter": {
                    "type": "string",
                    "description": "Logging query that selects entries, e.g. severity>=ERROR",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["metric", "filter"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.update_metric",
        "provider": "gcp",
        "description": "Change a logs-based metric's filter, description or state",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "metric": {
                    "type": "string",
                    "description": "Metric name from gcp.logging.list_metrics",
                    "x-enum-from": "gcp.logging.list_metrics",
                },
                "filter": {
                    "type": "string",
                    "description": "Logging query that selects entries, e.g. severity>=ERROR",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Turn it off without deleting it",
                },
            },
            "required": ["metric"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.delete_metric",
        "provider": "gcp",
        "description": "Delete a logs-based metric",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "metric": {
                    "type": "string",
                    "description": "Metric name from gcp.logging.list_metrics",
                    "x-enum-from": "gcp.logging.list_metrics",
                },
            },
            "required": ["metric"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.list_log_buckets",
        "provider": "gcp",
        "description": "List log storage buckets and their retention",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location to list, e.g. global; all locations when left out",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.get_log_bucket",
        "provider": "gcp",
        "description": "Show a log bucket's retention, lock state and analytics setting",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
            },
            "required": ["log_bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.create_log_bucket",
        "provider": "gcp",
        "description": "Add a bucket that stores routed logs for a set retention period",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "ID for the new log bucket",
                },
                "retention_days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 3650,
                    "description": "Days to keep logs",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "analytics_enabled": {
                    "type": "boolean",
                    "description": "Allow SQL queries over the bucket with Log Analytics",
                },
            },
            "required": ["log_bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.update_log_bucket",
        "provider": "gcp",
        "description": "Change a log bucket's retention or description",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "retention_days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 3650,
                    "description": "Days to keep logs",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "analytics_enabled": {
                    "type": "boolean",
                    "description": "Allow SQL queries over the bucket with Log Analytics",
                },
            },
            "required": ["log_bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.delete_log_bucket",
        "provider": "gcp",
        "description": "Delete a log storage bucket (kept 7 days before purge)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
            },
            "required": ["log_bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.list_log_views",
        "provider": "gcp",
        "description": "Show the views that limit which logs in a bucket a user can read",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["log_bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Resource Manager: project writes, IAM, folders, tags, liens ---
    {
        "capability_id": "gcp.projects.create",
        "provider": "gcp",
        "description": "Add a new project under an organization or folder",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "new_project_id": {
                    "type": "string",
                    "description": "Globally unique ID for the new project, 6 to 30 characters",
                },
                "display_name": {
                    "type": "string",
                    "description": "Human-readable project name",
                },
                "parent": {
                    "type": "string",
                    "description": "Parent like organizations/123 or folders/456, from gcp.organizations.search",
                },
                "labels": _LABELS,
            },
            "required": ["new_project_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.move",
        "provider": "gcp",
        "description": "Move a project under a different folder or organization",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "destination_parent": {
                    "type": "string",
                    "description": "Parent like organizations/123 or folders/456, from gcp.organizations.search",
                },
            },
            "required": ["destination_parent"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.set_iam_policy",
        "provider": "gcp",
        "description": "Replace a project's full IAM policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.projects.get_iam_policy; required so no change is lost",
                },
            },
            "required": ["bindings", "etag"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.add_iam_binding",
        "provider": "gcp",
        "description": "Grant one role to one principal on a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "role": {
                    "type": "string",
                    "description": "Role to grant, e.g. roles/viewer, from gcp.iam.list_roles",
                },
                "member": {
                    "type": "string",
                    "description": "Principal, e.g. user:ana@example.com or serviceAccount:bot@p.iam.gserviceaccount.com",
                },
            },
            "required": ["role", "member"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.remove_iam_binding",
        "provider": "gcp",
        "description": "Revoke one role from one principal on a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "role": {
                    "type": "string",
                    "description": "Role to grant, e.g. roles/viewer, from gcp.iam.list_roles",
                },
                "member": {
                    "type": "string",
                    "description": "Principal, e.g. user:ana@example.com or serviceAccount:bot@p.iam.gserviceaccount.com",
                },
            },
            "required": ["role", "member"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.list_liens",
        "provider": "gcp",
        "description": "List liens that block deletion of a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.projects.create_lien",
        "provider": "gcp",
        "description": "Place a lien that blocks a project from being deleted",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "reason": {
                    "type": "string",
                    "description": "Why the lien exists, shown to anyone who tries to delete",
                },
                "origin": {
                    "type": "string",
                    "description": "Who placed the lien; clawband when left out",
                },
                "restrictions": {
                    "type": "array",
                    "description": "Permissions to block; resourcemanager.projects.delete by default",
                    "items": {"type": "string"},
                },
            },
            "required": ["reason"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.projects.delete_lien",
        "provider": "gcp",
        "description": "Remove a lien so the project can be deleted again",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "lien": {
                    "type": "string",
                    "description": "Lien name from gcp.projects.list_liens",
                    "x-enum-from": "gcp.projects.list_liens",
                },
            },
            "required": ["lien"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.folders.create",
        "provider": "gcp",
        "description": "Create a folder under an organization or folder",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {
                    "type": "string",
                    "description": "Name for the new folder",
                },
                "parent": {
                    "type": "string",
                    "description": "Parent like organizations/123 or folders/456, from gcp.organizations.search",
                },
            },
            "required": ["display_name", "parent"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.folders.update",
        "provider": "gcp",
        "description": "Change a folder's display name",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from gcp.folders.list",
                    "x-enum-from": "gcp.folders.list",
                },
                "display_name": {"type": "string", "description": "New folder name"},
            },
            "required": ["folder_id", "display_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.folders.move",
        "provider": "gcp",
        "description": "Move a folder under a different folder or organization",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from gcp.folders.list",
                    "x-enum-from": "gcp.folders.list",
                },
                "destination_parent": {
                    "type": "string",
                    "description": "Parent like organizations/123 or folders/456, from gcp.organizations.search",
                },
            },
            "required": ["folder_id", "destination_parent"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.folders.delete",
        "provider": "gcp",
        "description": "Delete an empty folder; it can be restored for 30 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from gcp.folders.list",
                    "x-enum-from": "gcp.folders.list",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.folders.undelete",
        "provider": "gcp",
        "description": "Restore a folder deleted in the last 30 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from gcp.folders.list",
                    "x-enum-from": "gcp.folders.list",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.list_keys",
        "provider": "gcp",
        "description": "List tag keys defined on an organization or project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "parent": {
                    "type": "string",
                    "description": "organizations/{id} or projects/{id}; the connected project when left out",
                },
                "page_size": _page_size(300),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.tags.get_key",
        "provider": "gcp",
        "description": "Show a tag key's short name, parent and description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_key": {
                    "type": "string",
                    "description": "Tag key name from gcp.tags.list_keys, e.g. tagKeys/123",
                    "x-enum-from": "gcp.tags.list_keys",
                },
            },
            "required": ["tag_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.tags.create_key",
        "provider": "gcp",
        "description": "Create a tag key on an organization or project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "parent": {
                    "type": "string",
                    "description": "organizations/{id} or projects/{id}; the connected project when left out",
                },
                "short_name": {
                    "type": "string",
                    "description": "Short key name, e.g. env",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["short_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.delete_key",
        "provider": "gcp",
        "description": "Delete a tag key that has no values",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_key": {
                    "type": "string",
                    "description": "Tag key name from gcp.tags.list_keys, e.g. tagKeys/123",
                    "x-enum-from": "gcp.tags.list_keys",
                },
            },
            "required": ["tag_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.list_values",
        "provider": "gcp",
        "description": "List the allowed values of a tag key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_key": {
                    "type": "string",
                    "description": "Tag key name from gcp.tags.list_keys, e.g. tagKeys/123",
                    "x-enum-from": "gcp.tags.list_keys",
                },
                "page_size": _page_size(300),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["tag_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.tags.create_value",
        "provider": "gcp",
        "description": "Add an allowed value to a tag key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_key": {
                    "type": "string",
                    "description": "Tag key name from gcp.tags.list_keys, e.g. tagKeys/123",
                    "x-enum-from": "gcp.tags.list_keys",
                },
                "short_name": {
                    "type": "string",
                    "description": "Short value name, e.g. prod",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["tag_key", "short_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.delete_value",
        "provider": "gcp",
        "description": "Delete a tag value that is not bound anywhere",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_value": {
                    "type": "string",
                    "description": "Tag value name from gcp.tags.list_values, e.g. tagValues/456",
                    "x-enum-from": "gcp.tags.list_values",
                },
            },
            "required": ["tag_value"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.list_bindings",
        "provider": "gcp",
        "description": "List tags bound to a resource",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //cloudresourcemanager.googleapis.com/projects/123",
                },
                "page_size": _page_size(300),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.tags.create_binding",
        "provider": "gcp",
        "description": "Attach a tag value to a resource",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //cloudresourcemanager.googleapis.com/projects/123",
                },
                "tag_value": {
                    "type": "string",
                    "description": "Tag value name from gcp.tags.list_values, e.g. tagValues/456",
                    "x-enum-from": "gcp.tags.list_values",
                },
            },
            "required": ["tag_value"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.delete_binding",
        "provider": "gcp",
        "description": "Detach a tag value from a resource",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "binding": {
                    "type": "string",
                    "description": "Binding name from gcp.tags.list_bindings",
                    "x-enum-from": "gcp.tags.list_bindings",
                },
            },
            "required": ["binding"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- BigQuery: updates, copy/load/export jobs, routines, models ---
    {
        "capability_id": "gcp.bigquery.update_dataset",
        "provider": "gcp",
        "description": "Change a dataset's description, labels or default table expiry",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "description": {"type": "string", "description": "New description"},
                "friendly_name": {"type": "string", "description": "New display name"},
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the current labels",
                },
                "default_table_expiration_ms": {
                    "type": "integer",
                    "description": "Default lifetime of new tables in milliseconds",
                    "minimum": 3600000,
                },
            },
            "required": ["dataset_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.update_table",
        "provider": "gcp",
        "description": "Change a table's description, labels, expiry or add columns",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "description": {"type": "string", "description": "New description"},
                "friendly_name": {"type": "string", "description": "New display name"},
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the current labels",
                },
                "expiration_ms": {
                    "type": "integer",
                    "description": "Table expiry as epoch milliseconds",
                    "minimum": 0,
                },
                "fields": {
                    **_BQ_FIELDS,
                    "description": "Full column list; new columns may only be added",
                },
            },
            "required": ["dataset_id", "table_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.copy_table",
        "provider": "gcp",
        "description": "Copy a table to another table with a copy job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "source_project_id": {
                    "type": "string",
                    "description": "Project of the source table; the connected project when left out",
                },
                "source_dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "source_table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "destination_project_id": {
                    "type": "string",
                    "description": "Project of the destination table; the connected project when left out",
                },
                "destination_dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "destination_table_id": {
                    "type": "string",
                    "description": "Destination table ID; created if missing",
                },
                "write_disposition": {
                    "type": "string",
                    "description": "What to do if the destination has data; WRITE_EMPTY by default",
                    "enum": ["WRITE_EMPTY", "WRITE_APPEND", "WRITE_TRUNCATE"],
                },
                "job_id": {
                    "type": "string",
                    "description": "Job ID to use; a retry with the same ID will not run twice. Generated when left out",
                },
                "location": {
                    "type": "string",
                    "description": "Location to run the job, e.g. US or EU; the dataset location when left out",
                },
            },
            "required": [
                "source_dataset_id",
                "source_table_id",
                "destination_dataset_id",
                "destination_table_id",
            ],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.export_table",
        "provider": "gcp",
        "description": "Export a table to Cloud Storage files with an extract job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "destination_uris": {
                    "type": "array",
                    "description": "gs:// URIs to write, e.g. gs://bucket/export-*.csv",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "format": {
                    "type": "string",
                    "description": "File format; CSV by default",
                    "enum": ["CSV", "NEWLINE_DELIMITED_JSON", "AVRO", "PARQUET"],
                },
                "compression": {
                    "type": "string",
                    "description": "Compression for the output files",
                    "enum": ["NONE", "GZIP", "SNAPPY", "DEFLATE", "ZSTD"],
                },
                "job_id": {
                    "type": "string",
                    "description": "Job ID to use; a retry with the same ID will not run twice. Generated when left out",
                },
                "location": {
                    "type": "string",
                    "description": "Location to run the job, e.g. US or EU; the dataset location when left out",
                },
            },
            "required": ["dataset_id", "table_id", "destination_uris"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.load_table",
        "provider": "gcp",
        "description": "Load Cloud Storage files into a table with a load job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table to load into from gcp.bigquery.list_tables; created if missing",
                },
                "source_uris": {
                    "type": "array",
                    "description": "gs:// URIs to read, e.g. gs://bucket/data/*.csv",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "format": {
                    "type": "string",
                    "description": "File format; CSV by default",
                    "enum": ["CSV", "NEWLINE_DELIMITED_JSON", "AVRO", "PARQUET"],
                },
                "fields": {
                    **_BQ_FIELDS,
                    "description": "Table columns; detected from the files when left out",
                },
                "skip_leading_rows": {
                    "type": "integer",
                    "description": "Header rows to skip in CSV files",
                    "minimum": 0,
                },
                "write_disposition": {
                    "type": "string",
                    "description": "What to do if the table has data; WRITE_APPEND by default",
                    "enum": ["WRITE_EMPTY", "WRITE_APPEND", "WRITE_TRUNCATE"],
                },
                "job_id": {
                    "type": "string",
                    "description": "Job ID to use; a retry with the same ID will not run twice. Generated when left out",
                },
                "location": {
                    "type": "string",
                    "description": "Location to run the job, e.g. US or EU; the dataset location when left out",
                },
            },
            "required": ["dataset_id", "table_id", "source_uris"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.delete_job",
        "provider": "gcp",
        "description": "Delete a finished job's metadata from history",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "job_id": {
                    "type": "string",
                    "description": "Job ID from gcp.bigquery.list_jobs",
                    "x-enum-from": "gcp.bigquery.list_jobs",
                },
                "location": {
                    "type": "string",
                    "description": "Job location, e.g. US or EU; needed for jobs outside US and EU",
                },
            },
            "required": ["job_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.list_routines",
        "provider": "gcp",
        "description": "List user-defined functions and procedures in a dataset",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "filter": _filter("routineType:SCALAR_FUNCTION"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["dataset_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.get_routine",
        "provider": "gcp",
        "description": "Get a routine's signature and body",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "routine_id": {
                    "type": "string",
                    "description": "Routine ID from gcp.bigquery.list_routines",
                    "x-enum-from": "gcp.bigquery.list_routines",
                },
            },
            "required": ["dataset_id", "routine_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.delete_routine",
        "provider": "gcp",
        "description": "Remove a stored procedure or user-defined function from a dataset",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "routine_id": {
                    "type": "string",
                    "description": "Routine ID from gcp.bigquery.list_routines",
                    "x-enum-from": "gcp.bigquery.list_routines",
                },
            },
            "required": ["dataset_id", "routine_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.list_models",
        "provider": "gcp",
        "description": "List BigQuery ML models in a dataset",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["dataset_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.get_model",
        "provider": "gcp",
        "description": "Show a trained model's type, features and training runs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "model_id": {
                    "type": "string",
                    "description": "Model ID from gcp.bigquery.list_models",
                    "x-enum-from": "gcp.bigquery.list_models",
                },
            },
            "required": ["dataset_id", "model_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.delete_model",
        "provider": "gcp",
        "description": "Permanently remove a trained model from a dataset",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "model_id": {
                    "type": "string",
                    "description": "Model ID from gcp.bigquery.list_models",
                    "x-enum-from": "gcp.bigquery.list_models",
                },
            },
            "required": ["dataset_id", "model_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Pub/Sub: updates, ack deadlines, seek, snapshots, schemas ---
    {
        "capability_id": "gcp.pubsub.update_topic",
        "provider": "gcp",
        "description": "Change a topic's labels or message retention",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "topic": {
                    "type": "string",
                    "description": "Topic ID or full name from gcp.pubsub.list_topics",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the current labels",
                },
                "message_retention_seconds": {
                    "type": "integer",
                    "description": "How long to keep messages, in seconds (600 to 2678400)",
                    "minimum": 600,
                    "maximum": 2678400,
                },
            },
            "required": ["topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.list_topic_subscriptions",
        "provider": "gcp",
        "description": "Show which subscriptions receive messages from a topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "topic": {
                    "type": "string",
                    "description": "Topic ID or full name from gcp.pubsub.list_topics",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.update_subscription",
        "provider": "gcp",
        "description": "Change a subscription's ack deadline, push endpoint, retention or dead letter",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
                "ack_deadline_seconds": {
                    "type": "integer",
                    "description": "Seconds a subscriber has to ack before redelivery",
                    "minimum": 10,
                    "maximum": 600,
                },
                "push_endpoint": {
                    "type": "string",
                    "description": "HTTPS push URL; an empty string switches to pull delivery",
                },
                "retain_acked_messages": {
                    "type": "boolean",
                    "description": "Keep acked messages so seek can replay them",
                },
                "message_retention_seconds": {
                    "type": "integer",
                    "description": "How long to keep messages, in seconds (600 to 2678400)",
                    "minimum": 600,
                    "maximum": 2678400,
                },
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the current labels",
                },
                "dead_letter_topic": {
                    "type": "string",
                    "description": "Topic from gcp.pubsub.list_topics for undeliverable messages",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "max_delivery_attempts": {
                    "type": "integer",
                    "description": "Attempts before a message goes to the dead letter topic; 5 by default",
                    "minimum": 5,
                    "maximum": 100,
                },
            },
            "required": ["subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.detach_subscription",
        "provider": "gcp",
        "description": "Detach a subscription from its topic so it stops getting messages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
            },
            "required": ["subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.modify_ack_deadline",
        "provider": "gcp",
        "description": "Extend or reset the ack deadline of pulled messages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
                "ack_ids": {
                    "type": "array",
                    "description": "ack_id values from gcp.pubsub.pull",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "ack_deadline_seconds": {
                    "type": "integer",
                    "description": "New deadline in seconds; 0 makes the messages redeliver now",
                    "minimum": 0,
                    "maximum": 600,
                },
            },
            "required": ["subscription", "ack_ids", "ack_deadline_seconds"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.seek",
        "provider": "gcp",
        "description": "Rewind or fast-forward a subscription to a time or snapshot",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
                "time": {
                    "type": "string",
                    "description": "RFC 3339 timestamp to seek to, e.g. 2026-01-01T00:00:00Z",
                },
                "snapshot": {
                    "type": "string",
                    "description": "Snapshot ID from gcp.pubsub.list_snapshots",
                    "x-enum-from": "gcp.pubsub.list_snapshots",
                },
            },
            "required": ["subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.list_snapshots",
        "provider": "gcp",
        "description": "Show saved subscription positions that can be replayed with seek",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.get_snapshot",
        "provider": "gcp",
        "description": "Show which topic a saved position belongs to and when it expires",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "snapshot": {
                    "type": "string",
                    "description": "Snapshot ID from gcp.pubsub.list_snapshots",
                    "x-enum-from": "gcp.pubsub.list_snapshots",
                },
            },
            "required": ["snapshot"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.create_snapshot",
        "provider": "gcp",
        "description": "Snapshot a subscription's unacked messages for later seek",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "snapshot": {
                    "type": "string",
                    "description": "ID for the new snapshot",
                },
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
                "labels": _LABELS,
            },
            "required": ["snapshot", "subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.delete_snapshot",
        "provider": "gcp",
        "description": "Remove a saved subscription position",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "snapshot": {
                    "type": "string",
                    "description": "Snapshot ID from gcp.pubsub.list_snapshots",
                    "x-enum-from": "gcp.pubsub.list_snapshots",
                },
            },
            "required": ["snapshot"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.list_schemas",
        "provider": "gcp",
        "description": "Show the message schemas in a project with their type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "include_definition": {
                    "type": "boolean",
                    "description": "Include each schema's full definition",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.get_schema",
        "provider": "gcp",
        "description": "Show a schema's type and its Avro or Protocol Buffer definition",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {
                    "type": "string",
                    "description": "Schema ID from gcp.pubsub.list_schemas",
                    "x-enum-from": "gcp.pubsub.list_schemas",
                },
            },
            "required": ["schema"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.create_schema",
        "provider": "gcp",
        "description": "Create an Avro or Protocol Buffer schema for topics",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {"type": "string", "description": "ID for the new schema"},
                "type": {
                    "type": "string",
                    "description": "Schema language; AVRO by default",
                    "enum": ["AVRO", "PROTOCOL_BUFFER"],
                },
                "definition": {
                    "type": "string",
                    "description": "Schema source text in the chosen language",
                },
            },
            "required": ["schema", "definition"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.delete_schema",
        "provider": "gcp",
        "description": "Remove a message schema from the project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {
                    "type": "string",
                    "description": "Schema ID from gcp.pubsub.list_schemas",
                    "x-enum-from": "gcp.pubsub.list_schemas",
                },
            },
            "required": ["schema"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.validate_message",
        "provider": "gcp",
        "description": "Check whether a message matches a schema",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {
                    "type": "string",
                    "description": "Schema ID from gcp.pubsub.list_schemas",
                    "x-enum-from": "gcp.pubsub.list_schemas",
                },
                "message": {
                    "type": "string",
                    "description": "Message body to check, as text",
                },
                "encoding": {
                    "type": "string",
                    "description": "Message encoding; JSON by default",
                    "enum": ["JSON", "BINARY"],
                },
            },
            "required": ["schema", "message"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- IAM: account updates, keys, policies, custom roles ---
    {
        "capability_id": "gcp.iam.update_service_account",
        "provider": "gcp",
        "description": "Change a service account's display name or description",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
                "display_name": {"type": "string", "description": "New display name"},
                "description": {"type": "string", "description": "New description"},
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.undelete_service_account",
        "provider": "gcp",
        "description": "Restore a service account deleted in the last 30 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "unique_id": {
                    "type": "string",
                    "description": "Numeric unique_id of the deleted account, from audit logs or an earlier list",
                },
            },
            "required": ["unique_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.get_service_account_iam_policy",
        "provider": "gcp",
        "description": "Get who may use or impersonate a service account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.set_service_account_iam_policy",
        "provider": "gcp",
        "description": "Replace who may use or impersonate a service account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.iam.get_service_account_iam_policy to avoid lost updates",
                },
            },
            "required": ["email", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.delete_service_account_key",
        "provider": "gcp",
        "description": "Delete a service account key so it stops working",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
                "key_id": {
                    "type": "string",
                    "description": "Key ID from gcp.iam.list_service_account_keys",
                    "x-enum-from": "gcp.iam.list_service_account_keys",
                },
            },
            "required": ["email", "key_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.disable_service_account_key",
        "provider": "gcp",
        "description": "Stop a key from authenticating without deleting it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
                "key_id": {
                    "type": "string",
                    "description": "Key ID from gcp.iam.list_service_account_keys",
                    "x-enum-from": "gcp.iam.list_service_account_keys",
                },
            },
            "required": ["email", "key_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.enable_service_account_key",
        "provider": "gcp",
        "description": "Re-enable a disabled service account key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "email": {
                    "type": "string",
                    "description": "Service account email from gcp.iam.list_service_accounts",
                    "x-enum-from": "gcp.iam.list_service_accounts",
                },
                "key_id": {
                    "type": "string",
                    "description": "Key ID from gcp.iam.list_service_account_keys",
                    "x-enum-from": "gcp.iam.list_service_account_keys",
                },
            },
            "required": ["email", "key_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.create_role",
        "provider": "gcp",
        "description": "Create a custom IAM role in a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "role_id": {
                    "type": "string",
                    "description": "ID for the new role: 3 to 64 letters, digits, _ or .",
                },
                "title": {
                    "type": "string",
                    "description": "Role title shown in the console",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "permissions": {
                    "type": "array",
                    "description": "Permissions in the role, e.g. storage.objects.get",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "stage": {
                    "type": "string",
                    "description": "Launch stage of the role; GA by default",
                    "enum": ["ALPHA", "BETA", "GA", "DEPRECATED", "DISABLED", "EAP"],
                },
            },
            "required": ["role_id", "permissions"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.update_role",
        "provider": "gcp",
        "description": "Change a custom role's title, description, stage or permissions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "role_id": {
                    "type": "string",
                    "description": "Custom role ID from gcp.iam.list_roles with custom set, e.g. deployer",
                },
                "title": {"type": "string", "description": "New title"},
                "description": {"type": "string", "description": "New description"},
                "stage": {
                    "type": "string",
                    "description": "Launch stage of the role; GA by default",
                    "enum": ["ALPHA", "BETA", "GA", "DEPRECATED", "DISABLED", "EAP"],
                },
                "permissions": {
                    "type": "array",
                    "description": "Full permission list; replaces the current list",
                    "items": {"type": "string"},
                },
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.iam.get_role to avoid lost updates",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.delete_role",
        "provider": "gcp",
        "description": "Delete a custom role; it can be restored for 7 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "role_id": {
                    "type": "string",
                    "description": "Custom role ID from gcp.iam.list_roles with custom set, e.g. deployer",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.undelete_role",
        "provider": "gcp",
        "description": "Restore a custom role deleted in the last 7 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "role_id": {
                    "type": "string",
                    "description": "Custom role ID from gcp.iam.list_roles with custom set, e.g. deployer",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.query_grantable_roles",
        "provider": "gcp",
        "description": "List roles that can be granted on a resource",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //storage.googleapis.com/projects/_/buckets/b; the project by default",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Monitoring: alert writes, channels, uptime checks, groups ---
    {
        "capability_id": "gcp.monitoring.get_alert_policy",
        "provider": "gcp",
        "description": "Get an alert policy with its full conditions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "policy": {
                    "type": "string",
                    "description": "Alert policy name from gcp.monitoring.list_alert_policies",
                    "x-enum-from": "gcp.monitoring.list_alert_policies",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_alert_policy",
        "provider": "gcp",
        "description": "Add a rule that opens an incident and notifies channels when a condition holds",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "display_name": {
                    "type": "string",
                    "description": "Name shown for the policy",
                },
                "conditions": {
                    "type": "array",
                    "description": "Alert conditions as Monitoring API Condition objects, e.g. conditionThreshold",
                    "items": {"type": "object"},
                    "minItems": 1,
                },
                "combiner": {
                    "type": "string",
                    "description": "How conditions combine; OR by default",
                    "enum": ["AND", "OR", "AND_WITH_MATCHING_RESOURCE"],
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Turn the policy on; true by default",
                },
                "notification_channels": {
                    "type": "array",
                    "description": "Channel names from gcp.monitoring.list_notification_channels to notify",
                    "items": {"type": "string"},
                },
                "documentation": {
                    "type": "string",
                    "description": "Markdown text sent with each notification",
                },
                "severity": {
                    "type": "string",
                    "description": "Severity shown on incidents",
                    "enum": ["CRITICAL", "ERROR", "WARNING"],
                },
                "user_labels": {
                    **_LABELS,
                    "description": "Labels to set on the policy",
                },
            },
            "required": ["display_name", "conditions"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.update_alert_policy",
        "provider": "gcp",
        "description": "Enable, disable or change an alert policy; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "policy": {
                    "type": "string",
                    "description": "Alert policy name from gcp.monitoring.list_alert_policies",
                    "x-enum-from": "gcp.monitoring.list_alert_policies",
                },
                "display_name": {"type": "string", "description": "New name"},
                "enabled": {
                    "type": "boolean",
                    "description": "Turn the policy on or off",
                },
                "combiner": {
                    "type": "string",
                    "description": "How conditions combine; OR by default",
                    "enum": ["AND", "OR", "AND_WITH_MATCHING_RESOURCE"],
                },
                "conditions": {
                    "type": "array",
                    "description": "Alert conditions as Monitoring API Condition objects, e.g. conditionThreshold",
                    "items": {"type": "object"},
                    "minItems": 1,
                },
                "notification_channels": {
                    "type": "array",
                    "description": "Channel names from gcp.monitoring.list_notification_channels to notify",
                    "items": {"type": "string"},
                },
                "documentation": {
                    "type": "string",
                    "description": "Markdown text sent with each notification",
                },
                "severity": {
                    "type": "string",
                    "description": "Severity shown on incidents",
                    "enum": ["CRITICAL", "ERROR", "WARNING"],
                },
                "user_labels": {
                    **_LABELS,
                    "description": "Labels to set on the policy",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.delete_alert_policy",
        "provider": "gcp",
        "description": "Remove an alerting rule so it stops opening incidents",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "policy": {
                    "type": "string",
                    "description": "Alert policy name from gcp.monitoring.list_alert_policies",
                    "x-enum-from": "gcp.monitoring.list_alert_policies",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_notification_channels",
        "provider": "gcp",
        "description": "List alert notification channels; secret labels are removed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter('type="email"'),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.get_notification_channel",
        "provider": "gcp",
        "description": "Get an alert notification channel; secret labels are removed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "channel": {
                    "type": "string",
                    "description": "Channel name from gcp.monitoring.list_notification_channels",
                    "x-enum-from": "gcp.monitoring.list_notification_channels",
                },
            },
            "required": ["channel"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_notification_channel",
        "provider": "gcp",
        "description": "Create an email, SMS, webhook or Pub/Sub alert channel",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "type": {
                    "type": "string",
                    "description": "Channel type",
                    "enum": ["email", "sms", "webhook_tokenauth", "pubsub"],
                },
                "labels": {
                    "type": "object",
                    "description": "Type settings, e.g. email_address, number, url or topic",
                    "additionalProperties": {"type": "string"},
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown for the channel",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["type", "labels"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.delete_notification_channel",
        "provider": "gcp",
        "description": "Remove a destination that alerts are sent to",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "channel": {
                    "type": "string",
                    "description": "Channel name from gcp.monitoring.list_notification_channels",
                    "x-enum-from": "gcp.monitoring.list_notification_channels",
                },
                "force": {
                    "type": "boolean",
                    "description": "Delete even if alert policies still use it",
                },
            },
            "required": ["channel"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_uptime_checks",
        "provider": "gcp",
        "description": "Show the URL and TCP probes run against your endpoints",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.get_uptime_check",
        "provider": "gcp",
        "description": "Show what an uptime probe checks, how often, and from which regions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "check": {
                    "type": "string",
                    "description": "Uptime check name from gcp.monitoring.list_uptime_checks",
                    "x-enum-from": "gcp.monitoring.list_uptime_checks",
                },
            },
            "required": ["check"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_uptime_check",
        "provider": "gcp",
        "description": "Create an HTTP(S) uptime check for a public host",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "display_name": {
                    "type": "string",
                    "description": "Name shown for the check",
                },
                "host": {
                    "type": "string",
                    "description": "Hostname to probe, e.g. www.example.com",
                },
                "path": {
                    "type": "string",
                    "description": "URL path to request; / by default",
                },
                "port": {
                    "type": "integer",
                    "description": "Port; 443 with SSL and 80 without by default",
                    "minimum": 1,
                    "maximum": 65535,
                },
                "use_ssl": {
                    "type": "boolean",
                    "description": "Use HTTPS; true by default",
                },
                "request_method": {
                    "type": "string",
                    "description": "HTTP method; GET by default",
                    "enum": ["GET", "POST"],
                },
                "content_match": {
                    "type": "string",
                    "description": "Text the response body must contain",
                },
                "period_seconds": {
                    "type": "integer",
                    "enum": [60, 300, 600, 900],
                    "description": "How often to probe, in seconds; 60 by default",
                },
                "timeout_seconds": {
                    "type": "integer",
                    "description": "Probe timeout in seconds; 10 by default",
                    "minimum": 1,
                    "maximum": 60,
                },
                "regions": {
                    "type": "array",
                    "description": "Probe regions, e.g. USA, EUROPE; all when left out",
                    "items": {"type": "string"},
                },
            },
            "required": ["display_name", "host"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.delete_uptime_check",
        "provider": "gcp",
        "description": "Stop probing an endpoint and remove the check",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "check": {
                    "type": "string",
                    "description": "Uptime check name from gcp.monitoring.list_uptime_checks",
                    "x-enum-from": "gcp.monitoring.list_uptime_checks",
                },
            },
            "required": ["check"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_groups",
        "provider": "gcp",
        "description": "Show the resource groups used to scope charts and alerts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.get_group",
        "provider": "gcp",
        "description": "Show a resource group's filter and parent group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "group": {
                    "type": "string",
                    "description": "Group name from gcp.monitoring.list_groups",
                    "x-enum-from": "gcp.monitoring.list_groups",
                },
            },
            "required": ["group"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- GKE: cluster and node pool lifecycle ---
    {
        "capability_id": "gcp.container.create_cluster",
        "provider": "gcp",
        "description": "Create a GKE cluster, Autopilot or Standard with one node pool",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "name": {"type": "string", "description": "Name for the new cluster"},
                "autopilot": {
                    "type": "boolean",
                    "description": "Create an Autopilot cluster where Google manages nodes",
                },
                "node_count": {
                    "type": "integer",
                    "description": "Nodes per zone in the default pool for Standard; 3 by default",
                    "minimum": 1,
                },
                "machine_type": {
                    "type": "string",
                    "description": "Node machine type from gcp.compute.list_machine_types, e.g. e2-standard-4",
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Boot disk size per node in GB",
                    "minimum": 10,
                },
                "spot": {
                    "type": "boolean",
                    "description": "Use Spot VMs that Google can reclaim",
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts for nodes",
                },
                "release_channel": {
                    "type": "string",
                    "description": "Release channel for automatic upgrades",
                    "enum": ["RAPID", "REGULAR", "STABLE", "EXTENDED"],
                },
                "network": {
                    "type": "string",
                    "description": "VPC network from gcp.compute.list_networks",
                    "x-enum-from": "gcp.compute.list_networks",
                },
                "subnetwork": {
                    "type": "string",
                    "description": "Subnetwork from gcp.compute.list_subnetworks",
                },
                "labels": _LABELS,
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.update_cluster",
        "provider": "gcp",
        "description": "Upgrade a cluster's control plane or change its release channel",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "master_version": {
                    "type": "string",
                    "description": "Version from gcp.container.get_server_config, or latest",
                },
                "release_channel": {
                    "type": "string",
                    "description": "Release channel for automatic upgrades",
                    "enum": ["RAPID", "REGULAR", "STABLE", "EXTENDED"],
                },
            },
            "required": ["location", "cluster"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.delete_cluster",
        "provider": "gcp",
        "description": "Delete a GKE cluster and its nodes",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
            },
            "required": ["location", "cluster"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.get_node_pool",
        "provider": "gcp",
        "description": "Show a node pool's machine type, size, autoscaling and version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "node_pool": {
                    "type": "string",
                    "description": "Node pool name from gcp.container.list_node_pools",
                    "x-enum-from": "gcp.container.list_node_pools",
                },
            },
            "required": ["location", "cluster", "node_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.create_node_pool",
        "provider": "gcp",
        "description": "Add a node pool to a Standard GKE cluster",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "node_pool": {
                    "type": "string",
                    "description": "Name for the new node pool",
                },
                "node_count": {
                    "type": "integer",
                    "description": "Initial nodes per zone; 1 by default",
                    "minimum": 0,
                },
                "machine_type": {
                    "type": "string",
                    "description": "Node machine type from gcp.compute.list_machine_types, e.g. e2-standard-4",
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Boot disk size per node in GB",
                    "minimum": 10,
                },
                "spot": {
                    "type": "boolean",
                    "description": "Use Spot VMs that Google can reclaim",
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts for nodes",
                },
                "min_nodes": {
                    "type": "integer",
                    "description": "Minimum nodes per zone when autoscaling",
                    "minimum": 0,
                },
                "max_nodes": {
                    "type": "integer",
                    "description": "Turn on autoscaling up to this many nodes per zone",
                    "minimum": 1,
                },
            },
            "required": ["location", "cluster", "node_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.delete_node_pool",
        "provider": "gcp",
        "description": "Remove a node pool; its nodes and their workloads are drained and deleted",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "node_pool": {
                    "type": "string",
                    "description": "Node pool name from gcp.container.list_node_pools",
                    "x-enum-from": "gcp.container.list_node_pools",
                },
            },
            "required": ["location", "cluster", "node_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.set_node_pool_size",
        "provider": "gcp",
        "description": "Resize a node pool to a fixed node count",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "node_pool": {
                    "type": "string",
                    "description": "Node pool name from gcp.container.list_node_pools",
                    "x-enum-from": "gcp.container.list_node_pools",
                },
                "node_count": {
                    "type": "integer",
                    "description": "Nodes per zone",
                    "minimum": 0,
                },
            },
            "required": ["location", "cluster", "node_pool", "node_count"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.set_node_pool_autoscaling",
        "provider": "gcp",
        "description": "Turn node pool autoscaling on or off and set its limits",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "node_pool": {
                    "type": "string",
                    "description": "Node pool name from gcp.container.list_node_pools",
                    "x-enum-from": "gcp.container.list_node_pools",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Turn autoscaling on; true by default",
                },
                "min_nodes": {
                    "type": "integer",
                    "description": "Minimum nodes per zone when autoscaling",
                    "minimum": 0,
                },
                "max_nodes": {
                    "type": "integer",
                    "description": "Maximum nodes per zone when autoscaling",
                    "minimum": 1,
                },
            },
            "required": ["location", "cluster", "node_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.list_operations",
        "provider": "gcp",
        "description": "List recent GKE operations such as upgrades and resizes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone; all locations when left out",
                },
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.get_operation",
        "provider": "gcp",
        "description": "Get the status of a GKE operation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "operation": {
                    "type": "string",
                    "description": "Operation name from gcp.container.list_operations",
                    "x-enum-from": "gcp.container.list_operations",
                },
            },
            "required": ["location", "operation"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.get_server_config",
        "provider": "gcp",
        "description": "Get the GKE versions and image types available in a location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud SQL: instance lifecycle, users, backups, import/export ---
    {
        "capability_id": "gcp.sql.create_instance",
        "provider": "gcp",
        "description": "Provision a new database server with the chosen engine, tier and region",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "name": {"type": "string", "description": "Name for the new instance"},
                "database_version": {
                    "type": "string",
                    "description": "Engine version, e.g. POSTGRES_16 or MYSQL_8_0",
                },
                "tier": {
                    "type": "string",
                    "description": "Machine tier from gcp.sql.list_tiers, e.g. db-custom-2-7680",
                },
                "region": {"type": "string", "description": "Region, e.g. us-central1"},
                "root_password": {
                    "type": "string",
                    "description": "Password for the default admin user; set later when left out",
                },
                "availability_type": {
                    "type": "string",
                    "description": "REGIONAL adds a standby in another zone",
                    "enum": ["ZONAL", "REGIONAL"],
                },
                "activation_policy": {
                    "type": "string",
                    "description": "ALWAYS keeps the instance running; NEVER stops it",
                    "enum": ["ALWAYS", "NEVER"],
                },
                "edition": {
                    "type": "string",
                    "description": "Cloud SQL edition",
                    "enum": ["ENTERPRISE", "ENTERPRISE_PLUS"],
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Data disk size in GB; it can only grow",
                    "minimum": 10,
                },
                "deletion_protection": {
                    "type": "boolean",
                    "description": "Block deletion of the instance",
                },
                "backups_enabled": {
                    "type": "boolean",
                    "description": "Turn automated daily backups on or off",
                },
                "labels": _LABELS,
            },
            "required": ["name", "database_version", "tier", "region"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.update_instance",
        "provider": "gcp",
        "description": "Change tier, disk, availability, backups or start/stop an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "tier": {
                    "type": "string",
                    "description": "Machine tier from gcp.sql.list_tiers, e.g. db-custom-2-7680",
                },
                "availability_type": {
                    "type": "string",
                    "description": "REGIONAL adds a standby in another zone",
                    "enum": ["ZONAL", "REGIONAL"],
                },
                "activation_policy": {
                    "type": "string",
                    "description": "ALWAYS keeps the instance running; NEVER stops it",
                    "enum": ["ALWAYS", "NEVER"],
                },
                "edition": {
                    "type": "string",
                    "description": "Cloud SQL edition",
                    "enum": ["ENTERPRISE", "ENTERPRISE_PLUS"],
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Data disk size in GB; it can only grow",
                    "minimum": 10,
                },
                "deletion_protection": {
                    "type": "boolean",
                    "description": "Block deletion of the instance",
                },
                "backups_enabled": {
                    "type": "boolean",
                    "description": "Turn automated daily backups on or off",
                },
                "labels": _LABELS,
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.delete_instance",
        "provider": "gcp",
        "description": "Permanently remove a database server and all of its data",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.create_database",
        "provider": "gcp",
        "description": "Add an empty database on an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "database": {
                    "type": "string",
                    "description": "Name for the new database",
                },
                "charset": {
                    "type": "string",
                    "description": "Character set, e.g. UTF8",
                },
                "collation": {
                    "type": "string",
                    "description": "Collation, e.g. en_US.UTF8",
                },
            },
            "required": ["instance", "database"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.delete_database",
        "provider": "gcp",
        "description": "Drop a database and its data from an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "database": {
                    "type": "string",
                    "description": "Database name from gcp.sql.list_databases",
                    "x-enum-from": "gcp.sql.list_databases",
                },
            },
            "required": ["instance", "database"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.list_users",
        "provider": "gcp",
        "description": "List database users on an instance (no passwords)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.create_user",
        "provider": "gcp",
        "description": "Add a login that can connect to an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "user": {
                    "type": "string",
                    "description": "User name, or the IAM email for IAM users",
                },
                "password": {
                    "type": "string",
                    "description": "Password for a BUILT_IN user",
                },
                "type": {
                    "type": "string",
                    "description": "User type; BUILT_IN by default",
                    "enum": ["BUILT_IN", "CLOUD_IAM_USER", "CLOUD_IAM_SERVICE_ACCOUNT"],
                },
                "host": {
                    "type": "string",
                    "description": "MySQL host the user may connect from, e.g. %",
                },
            },
            "required": ["instance", "user"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.delete_user",
        "provider": "gcp",
        "description": "Remove a user's login from an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "user": {
                    "type": "string",
                    "description": "User name from gcp.sql.list_users",
                    "x-enum-from": "gcp.sql.list_users",
                },
                "host": {
                    "type": "string",
                    "description": "MySQL host of the user from gcp.sql.list_users",
                },
            },
            "required": ["instance", "user"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.create_backup",
        "provider": "gcp",
        "description": "Start an on-demand backup of an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "description": {
                    "type": "string",
                    "description": "Note stored with the backup",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.delete_backup",
        "provider": "gcp",
        "description": "Permanently remove one backup of an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "backup_id": {
                    "type": "string",
                    "description": "Backup ID from gcp.sql.list_backup_runs",
                    "x-enum-from": "gcp.sql.list_backup_runs",
                },
            },
            "required": ["instance", "backup_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.export_instance",
        "provider": "gcp",
        "description": "Export databases to a SQL or CSV file in Cloud Storage",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "uri": {
                    "type": "string",
                    "description": "Destination file, e.g. gs://bucket/dump.sql.gz",
                },
                "file_type": {
                    "type": "string",
                    "description": "File format; SQL by default",
                    "enum": ["SQL", "CSV", "BAK"],
                },
                "databases": {
                    "type": "array",
                    "description": "Databases to include; all databases when left out",
                    "items": {"type": "string"},
                },
                "select_query": {
                    "type": "string",
                    "description": "Query whose rows to export when file_type is CSV",
                },
            },
            "required": ["instance", "uri"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.import_instance",
        "provider": "gcp",
        "description": "Import a SQL or CSV file from Cloud Storage into an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "uri": {
                    "type": "string",
                    "description": "Source file, e.g. gs://bucket/dump.sql.gz",
                },
                "file_type": {
                    "type": "string",
                    "description": "File format; SQL by default",
                    "enum": ["SQL", "CSV", "BAK"],
                },
                "database": {
                    "type": "string",
                    "description": "Target database; required for CSV and some engines",
                },
                "table": {
                    "type": "string",
                    "description": "Target table when file_type is CSV",
                },
            },
            "required": ["instance", "uri"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.list_operations",
        "provider": "gcp",
        "description": "List recent Cloud SQL operations in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Only operations for this instance from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.get_operation",
        "provider": "gcp",
        "description": "Check whether an admin action on an instance has finished or failed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "operation": {
                    "type": "string",
                    "description": "Operation name from gcp.sql.list_operations",
                    "x-enum-from": "gcp.sql.list_operations",
                },
            },
            "required": ["operation"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.list_tiers",
        "provider": "gcp",
        "description": "List the machine tiers available for Cloud SQL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Scheduler: create and update ---
    {
        "capability_id": "gcp.scheduler.create_job",
        "provider": "gcp",
        "description": "Create a Cloud Scheduler job that calls a URL or publishes to Pub/Sub",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "job": {"type": "string", "description": "Name for the new job"},
                "schedule": {
                    "type": "string",
                    "description": "Cron schedule, e.g. 0 3 * * * for 03:00 daily",
                },
                "time_zone": {
                    "type": "string",
                    "description": "IANA time zone for the schedule, e.g. Europe/Copenhagen; UTC by default",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "http_uri": {
                    "type": "string",
                    "description": "URL to call on each run; use this or pubsub_topic",
                },
                "http_method": {
                    "type": "string",
                    "description": "HTTP method; POST by default",
                    "enum": [
                        "POST",
                        "GET",
                        "PUT",
                        "PATCH",
                        "DELETE",
                        "HEAD",
                        "OPTIONS",
                    ],
                },
                "headers": {
                    "type": "object",
                    "description": "Extra HTTP headers to send",
                    "additionalProperties": {"type": "string"},
                },
                "oidc_service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to sign an OIDC token",
                },
                "pubsub_topic": {
                    "type": "string",
                    "description": "Topic from gcp.pubsub.list_topics to publish to; use this or http_uri",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "attributes": {
                    "type": "object",
                    "description": "Pub/Sub message attributes",
                    "additionalProperties": {"type": "string"},
                },
                "body": {
                    "type": "string",
                    "description": "Request body or Pub/Sub message text",
                },
                "attempt_deadline_seconds": {
                    "type": "integer",
                    "description": "How long to wait for the target to answer",
                    "minimum": 15,
                    "maximum": 1800,
                },
                "retry_count": {
                    "type": "integer",
                    "description": "Retries after a failed attempt",
                    "minimum": 0,
                    "maximum": 5,
                },
            },
            "required": ["location", "job", "schedule"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.scheduler.update_job",
        "provider": "gcp",
        "description": "Change a Cloud Scheduler job's schedule or target; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.scheduler.list_jobs",
                    "x-enum-from": "gcp.scheduler.list_jobs",
                },
                "schedule": {
                    "type": "string",
                    "description": "Cron schedule, e.g. 0 3 * * * for 03:00 daily",
                },
                "time_zone": {
                    "type": "string",
                    "description": "IANA time zone for the schedule, e.g. Europe/Copenhagen; UTC by default",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "http_uri": {
                    "type": "string",
                    "description": "URL to call on each run; use this or pubsub_topic",
                },
                "http_method": {
                    "type": "string",
                    "description": "HTTP method; POST by default",
                    "enum": [
                        "POST",
                        "GET",
                        "PUT",
                        "PATCH",
                        "DELETE",
                        "HEAD",
                        "OPTIONS",
                    ],
                },
                "headers": {
                    "type": "object",
                    "description": "Extra HTTP headers to send",
                    "additionalProperties": {"type": "string"},
                },
                "oidc_service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to sign an OIDC token",
                },
                "pubsub_topic": {
                    "type": "string",
                    "description": "Topic from gcp.pubsub.list_topics to publish to; use this or http_uri",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "attributes": {
                    "type": "object",
                    "description": "Pub/Sub message attributes",
                    "additionalProperties": {"type": "string"},
                },
                "body": {
                    "type": "string",
                    "description": "Request body or Pub/Sub message text",
                },
                "attempt_deadline_seconds": {
                    "type": "integer",
                    "description": "How long to wait for the target to answer",
                    "minimum": 15,
                    "maximum": 1800,
                },
                "retry_count": {
                    "type": "integer",
                    "description": "Retries after a failed attempt",
                    "minimum": 0,
                    "maximum": 5,
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Billing: project billing account ---
    {
        "capability_id": "gcp.billing.update_project_billing_info",
        "provider": "gcp",
        "description": "Attach a project to a billing account, or detach it to stop billing",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "billing_account": {
                    "type": "string",
                    "description": "Billing account from gcp.billing.list_accounts; an empty string detaches",
                    "x-enum-from": "gcp.billing.list_accounts",
                },
            },
            "required": ["billing_account"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Build: submit, retry, approve, trigger management ---
    {
        "capability_id": "gcp.cloudbuild.create_build",
        "provider": "gcp",
        "description": "Start a Cloud Build build from inline steps",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "steps": {
                    "type": "array",
                    "description": "Build steps, each with a builder image name and optional args, env, dir, entrypoint",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Builder image, e.g. gcr.io/cloud-builders/docker",
                            },
                            "args": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Arguments for the step",
                            },
                        },
                        "required": ["name"],
                    },
                    "minItems": 1,
                },
                "source_bucket": {
                    "type": "string",
                    "description": "Bucket holding a source archive, from gcp.storage.list_buckets",
                },
                "source_object": {
                    "type": "string",
                    "description": "Object name of the source .tar.gz or .zip",
                },
                "images": {
                    "type": "array",
                    "description": "Images to push when the build succeeds",
                    "items": {"type": "string"},
                },
                "timeout_seconds": {
                    "type": "integer",
                    "description": "Build timeout in seconds; 600 by default",
                    "minimum": 60,
                    "maximum": 86400,
                },
                "substitutions": {
                    "type": "object",
                    "description": "Values for $_VARIABLES used in the build config",
                    "additionalProperties": {"type": "string"},
                },
                "tags": {
                    "type": "array",
                    "description": "Tags to label the build with",
                    "items": {"type": "string"},
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run the build as",
                },
            },
            "required": ["steps"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.retry_build",
        "provider": "gcp",
        "description": "Re-run a finished build with the same source and config",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "build_id": {
                    "type": "string",
                    "description": "Build ID from gcp.cloudbuild.list_builds",
                    "x-enum-from": "gcp.cloudbuild.list_builds",
                },
            },
            "required": ["build_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.approve_build",
        "provider": "gcp",
        "description": "Approve or reject a build waiting for approval",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "build_id": {
                    "type": "string",
                    "description": "Build ID from gcp.cloudbuild.list_builds",
                    "x-enum-from": "gcp.cloudbuild.list_builds",
                },
                "decision": {
                    "type": "string",
                    "description": "Whether the build may run",
                    "enum": ["APPROVED", "REJECTED"],
                },
                "comment": {
                    "type": "string",
                    "description": "Reason shown with the decision",
                },
            },
            "required": ["build_id", "decision"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.get_trigger",
        "provider": "gcp",
        "description": "Show a trigger's source repo, branch filter and build config",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "trigger_id": {
                    "type": "string",
                    "description": "Trigger ID from gcp.cloudbuild.list_triggers",
                    "x-enum-from": "gcp.cloudbuild.list_triggers",
                },
            },
            "required": ["trigger_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.create_trigger",
        "provider": "gcp",
        "description": "Create a trigger that builds on GitHub pushes",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "name": {"type": "string", "description": "Name for the new trigger"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "github_owner": {
                    "type": "string",
                    "description": "GitHub user or organization that owns the repository",
                },
                "github_repo": {
                    "type": "string",
                    "description": "GitHub repository name",
                },
                "branch_pattern": {
                    "type": "string",
                    "description": "Regex of branches that start a build, e.g. ^main$",
                },
                "tag_pattern": {
                    "type": "string",
                    "description": "Regex of tags that start a build, e.g. ^v.*",
                },
                "filename": {
                    "type": "string",
                    "description": "Build config path in the repository; cloudbuild.yaml by default",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Stop the trigger from starting builds",
                },
                "substitutions": {
                    "type": "object",
                    "description": "Values for $_VARIABLES used in the build config",
                    "additionalProperties": {"type": "string"},
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run the build as",
                },
            },
            "required": ["name", "github_owner", "github_repo"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.update_trigger",
        "provider": "gcp",
        "description": "Change or disable a Cloud Build trigger; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "trigger_id": {
                    "type": "string",
                    "description": "Trigger ID from gcp.cloudbuild.list_triggers",
                    "x-enum-from": "gcp.cloudbuild.list_triggers",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "github_owner": {
                    "type": "string",
                    "description": "GitHub user or organization that owns the repository",
                },
                "github_repo": {
                    "type": "string",
                    "description": "GitHub repository name",
                },
                "branch_pattern": {
                    "type": "string",
                    "description": "Regex of branches that start a build, e.g. ^main$",
                },
                "tag_pattern": {
                    "type": "string",
                    "description": "Regex of tags that start a build, e.g. ^v.*",
                },
                "filename": {
                    "type": "string",
                    "description": "Build config path in the repository; cloudbuild.yaml by default",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Stop the trigger from starting builds",
                },
                "substitutions": {
                    "type": "object",
                    "description": "Values for $_VARIABLES used in the build config",
                    "additionalProperties": {"type": "string"},
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run the build as",
                },
            },
            "required": ["trigger_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.delete_trigger",
        "provider": "gcp",
        "description": "Remove a trigger so pushes no longer start builds",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region for regional builds, e.g. us-central1; omit for global",
                },
                "trigger_id": {
                    "type": "string",
                    "description": "Trigger ID from gcp.cloudbuild.list_triggers",
                    "x-enum-from": "gcp.cloudbuild.list_triggers",
                },
            },
            "required": ["trigger_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Artifact Registry: repository writes, versions, tags ---
    {
        "capability_id": "gcp.artifactregistry.get_repository",
        "provider": "gcp",
        "description": "Show a repository's format, mode, description and labels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
            },
            "required": ["location", "repository"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.create_repository",
        "provider": "gcp",
        "description": "Add a repository for Docker, npm, Maven, Python or other packages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "ID for the new repository",
                },
                "format": {
                    "type": "string",
                    "description": "Package format the repository stores",
                    "enum": [
                        "DOCKER",
                        "MAVEN",
                        "NPM",
                        "PYTHON",
                        "APT",
                        "YUM",
                        "GO",
                        "KFP",
                        "GENERIC",
                    ],
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "labels": _LABELS,
                "immutable_tags": {
                    "type": "boolean",
                    "description": "Stop Docker tags from being moved once set",
                },
            },
            "required": ["location", "repository", "format"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.artifactregistry.update_repository",
        "provider": "gcp",
        "description": "Change a repository's description or labels",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "description": {"type": "string", "description": "New description"},
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the current labels",
                },
            },
            "required": ["location", "repository"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.artifactregistry.delete_repository",
        "provider": "gcp",
        "description": "Delete a repository and every package in it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
            },
            "required": ["location", "repository"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.artifactregistry.delete_package",
        "provider": "gcp",
        "description": "Delete a package and all of its versions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
            },
            "required": ["location", "repository", "package"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.artifactregistry.list_versions",
        "provider": "gcp",
        "description": "Show the stored versions of a package with their tags",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "repository", "package"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.delete_version",
        "provider": "gcp",
        "description": "Remove one stored version of a package and its files",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
                "version": {
                    "type": "string",
                    "description": "Version name from gcp.artifactregistry.list_versions, e.g. sha256:...",
                    "x-enum-from": "gcp.artifactregistry.list_versions",
                },
                "force": {
                    "type": "boolean",
                    "description": "Delete even if tags still point at the version",
                },
            },
            "required": ["location", "repository", "package", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.artifactregistry.list_tags",
        "provider": "gcp",
        "description": "Show which tags point at which version of a package",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "repository", "package"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.delete_tag",
        "provider": "gcp",
        "description": "Remove a tag; the version it pointed to stays",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
                "tag": {
                    "type": "string",
                    "description": "Tag name from gcp.artifactregistry.list_tags",
                    "x-enum-from": "gcp.artifactregistry.list_tags",
                },
            },
            "required": ["location", "repository", "package", "tag"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud DNS: zone writes, record updates, change history ---
    {
        "capability_id": "gcp.dns.create_managed_zone",
        "provider": "gcp",
        "description": "Create a public or private Cloud DNS zone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Name for the new zone, e.g. example-com",
                },
                "dns_name": {
                    "type": "string",
                    "description": "Domain the zone serves, e.g. example.com.",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "visibility": {
                    "type": "string",
                    "description": "public by default; private zones answer only inside VPCs",
                    "enum": ["public", "private"],
                },
                "networks": {
                    "type": "array",
                    "description": "VPC networks from gcp.compute.list_networks that see a private zone",
                    "items": {"type": "string"},
                },
                "dnssec": {
                    "type": "boolean",
                    "description": "Turn on DNSSEC signing for a public zone",
                },
                "labels": _LABELS,
            },
            "required": ["zone", "dns_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.delete_managed_zone",
        "provider": "gcp",
        "description": "Remove a DNS zone; it must hold only its NS and SOA records",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.update_record_set",
        "provider": "gcp",
        "description": "Replace the values or TTL of an existing record set",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
                "name": {
                    "type": "string",
                    "description": "Full record name from gcp.dns.list_record_sets",
                },
                "type": {
                    "type": "string",
                    "description": "Record type of the set to change",
                    "enum": [
                        "A",
                        "AAAA",
                        "CAA",
                        "CNAME",
                        "DNSKEY",
                        "DS",
                        "HTTPS",
                        "MX",
                        "NAPTR",
                        "NS",
                        "PTR",
                        "SOA",
                        "SPF",
                        "SRV",
                        "SSHFP",
                        "SVCB",
                        "TLSA",
                        "TXT",
                    ],
                },
                "rrdatas": {
                    "type": "array",
                    "description": "New record values, e.g. 203.0.113.7",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "ttl": {
                    "type": "integer",
                    "description": "New TTL in seconds; unchanged when left out",
                    "minimum": 0,
                },
            },
            "required": ["zone", "name", "type", "rrdatas"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.list_changes",
        "provider": "gcp",
        "description": "List the change history of a Cloud DNS zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Secret Manager: metadata updates and access policy ---
    {
        "capability_id": "gcp.secrets.update",
        "provider": "gcp",
        "description": "Change a secret's labels, expiry or version aliases",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "labels": {
                    **_LABELS,
                    "description": "Labels to set; replaces the current labels",
                },
                "expire_time": {
                    "type": "string",
                    "description": "RFC 3339 time when the secret is deleted, e.g. 2027-01-01T00:00:00Z",
                },
                "version_aliases": {
                    "type": "object",
                    "description": "Alias to version number map, e.g. current mapped to 3",
                    "additionalProperties": {"type": "integer"},
                },
            },
            "required": ["secret"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.get_version",
        "provider": "gcp",
        "description": "Get one secret version's state (never the secret value)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.secrets.list_versions, or latest",
                    "x-enum-from": "gcp.secrets.list_versions",
                },
            },
            "required": ["secret", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.get_iam_policy",
        "provider": "gcp",
        "description": "Get who may read or manage a secret",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
            },
            "required": ["secret"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.secrets.set_iam_policy",
        "provider": "gcp",
        "description": "Replace who may read or manage a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "secret": {
                    "type": "string",
                    "description": "Secret ID from gcp.secrets.list",
                    "x-enum-from": "gcp.secrets.list",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.secrets.get_iam_policy to avoid lost updates",
                },
            },
            "required": ["secret", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Pub/Sub: access policies and schema revisions ---
    {
        "capability_id": "gcp.pubsub.get_topic_iam_policy",
        "provider": "gcp",
        "description": "Show who may publish to or manage a topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "topic": {
                    "type": "string",
                    "description": "Topic ID or full name from gcp.pubsub.list_topics",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
            },
            "required": ["topic"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.set_topic_iam_policy",
        "provider": "gcp",
        "description": "Replace who may publish to or manage a topic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "topic": {
                    "type": "string",
                    "description": "Topic ID or full name from gcp.pubsub.list_topics",
                    "x-enum-from": "gcp.pubsub.list_topics",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.pubsub.get_topic_iam_policy to avoid lost updates",
                },
            },
            "required": ["topic", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.get_subscription_iam_policy",
        "provider": "gcp",
        "description": "Show who may pull from or manage a subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
            },
            "required": ["subscription"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.set_subscription_iam_policy",
        "provider": "gcp",
        "description": "Replace who may pull from or manage a subscription",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "subscription": {
                    "type": "string",
                    "description": "Subscription ID or full name from gcp.pubsub.list_subscriptions",
                    "x-enum-from": "gcp.pubsub.list_subscriptions",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.pubsub.get_subscription_iam_policy to avoid lost updates",
                },
            },
            "required": ["subscription", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.list_schema_revisions",
        "provider": "gcp",
        "description": "List the revisions of a Pub/Sub schema, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {
                    "type": "string",
                    "description": "Schema ID from gcp.pubsub.list_schemas",
                    "x-enum-from": "gcp.pubsub.list_schemas",
                },
                "include_definition": {
                    "type": "boolean",
                    "description": "Include each revision's full definition",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["schema"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.commit_schema",
        "provider": "gcp",
        "description": "Add a new revision to a Pub/Sub schema",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {
                    "type": "string",
                    "description": "Schema ID from gcp.pubsub.list_schemas",
                    "x-enum-from": "gcp.pubsub.list_schemas",
                },
                "type": {
                    "type": "string",
                    "description": "Schema language of the definition",
                    "enum": ["AVRO", "PROTOCOL_BUFFER"],
                },
                "definition": {
                    "type": "string",
                    "description": "Full schema definition text for the new revision",
                },
            },
            "required": ["schema", "type", "definition"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.rollback_schema",
        "provider": "gcp",
        "description": "Make an older revision the newest revision of a schema",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {
                    "type": "string",
                    "description": "Schema ID from gcp.pubsub.list_schemas",
                    "x-enum-from": "gcp.pubsub.list_schemas",
                },
                "revision_id": {
                    "type": "string",
                    "description": "Revision ID from gcp.pubsub.list_schema_revisions",
                },
            },
            "required": ["schema", "revision_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.pubsub.delete_schema_revision",
        "provider": "gcp",
        "description": "Remove one past version of a schema's definition",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "schema": {
                    "type": "string",
                    "description": "Schema ID from gcp.pubsub.list_schemas",
                    "x-enum-from": "gcp.pubsub.list_schemas",
                },
                "revision_id": {
                    "type": "string",
                    "description": "Revision ID from gcp.pubsub.list_schema_revisions",
                },
            },
            "required": ["schema", "revision_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Run: job access policies and worker pools ---
    {
        "capability_id": "gcp.run.get_job_iam_policy",
        "provider": "gcp",
        "description": "Show who may run or manage a Cloud Run job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
            },
            "required": ["location", "job"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.set_job_iam_policy",
        "provider": "gcp",
        "description": "Replace who may run or manage a Cloud Run job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "job": {
                    "type": "string",
                    "description": "Job name from gcp.run.list_jobs",
                    "x-enum-from": "gcp.run.list_jobs",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.run.get_job_iam_policy to avoid lost updates",
                },
            },
            "required": ["location", "job", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.list_worker_pools",
        "provider": "gcp",
        "description": "Show worker pools in a region with their image and instance count",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "show_deleted": {
                    "type": "boolean",
                    "description": "Include worker pools that were recently deleted",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.get_worker_pool",
        "provider": "gcp",
        "description": "Get one Cloud Run worker pool with its scaling and revisions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "worker_pool": {
                    "type": "string",
                    "description": "Worker pool name from gcp.run.list_worker_pools",
                    "x-enum-from": "gcp.run.list_worker_pools",
                },
            },
            "required": ["location", "worker_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.delete_worker_pool",
        "provider": "gcp",
        "description": "Remove a worker pool and all of its deployed versions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "worker_pool": {
                    "type": "string",
                    "description": "Worker pool name from gcp.run.list_worker_pools",
                    "x-enum-from": "gcp.run.list_worker_pools",
                },
            },
            "required": ["location", "worker_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Resource Manager: folder and org policies, tag edits ---
    {
        "capability_id": "gcp.folders.get_iam_policy",
        "provider": "gcp",
        "description": "Show who holds which roles on a folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from gcp.folders.list, e.g. 123456789",
                    "x-enum-from": "gcp.folders.list",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.folders.set_iam_policy",
        "provider": "gcp",
        "description": "Replace the role bindings on a folder",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from gcp.folders.list, e.g. 123456789",
                    "x-enum-from": "gcp.folders.list",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.folders.get_iam_policy; required to avoid lost updates",
                },
            },
            "required": ["folder_id", "bindings", "etag"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.organizations.get_iam_policy",
        "provider": "gcp",
        "description": "Show who holds which roles on an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID from gcp.organizations.search",
                    "x-enum-from": "gcp.organizations.search",
                },
            },
            "required": ["organization_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.organizations.set_iam_policy",
        "provider": "gcp",
        "description": "Replace the role bindings on an organization",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID from gcp.organizations.search",
                    "x-enum-from": "gcp.organizations.search",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.organizations.get_iam_policy; required to avoid lost updates",
                },
            },
            "required": ["organization_id", "bindings", "etag"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.update_key",
        "provider": "gcp",
        "description": "Change a tag key's description",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_key": {
                    "type": "string",
                    "description": "Tag key name from gcp.tags.list_keys, e.g. tagKeys/123",
                    "x-enum-from": "gcp.tags.list_keys",
                },
                "description": {
                    "type": "string",
                    "description": "New description for the tag",
                },
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.tags.get_key to avoid lost updates",
                },
            },
            "required": ["tag_key", "description"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.update_value",
        "provider": "gcp",
        "description": "Change a tag value's description",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_value": {
                    "type": "string",
                    "description": "Tag value name from gcp.tags.list_values, e.g. tagValues/456",
                    "x-enum-from": "gcp.tags.list_values",
                },
                "description": {
                    "type": "string",
                    "description": "New description for the tag",
                },
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.tags.list_values to avoid lost updates",
                },
            },
            "required": ["tag_value", "description"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tags.list_effective",
        "provider": "gcp",
        "description": "List tags on a resource, including ones inherited from parents",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //cloudresourcemanager.googleapis.com/projects/123",
                },
                "page_size": _page_size(300),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Artifact Registry: files, tag writes, repository policy ---
    {
        "capability_id": "gcp.artifactregistry.list_files",
        "provider": "gcp",
        "description": "List files stored in an Artifact Registry repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "filter": _filter(
                    'owner="<version from gcp.artifactregistry.list_versions>"'
                ),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "repository"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.get_file",
        "provider": "gcp",
        "description": "Get one Artifact Registry file with its size and hashes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "file": {
                    "type": "string",
                    "description": "File name from gcp.artifactregistry.list_files",
                    "x-enum-from": "gcp.artifactregistry.list_files",
                },
            },
            "required": ["location", "repository", "file"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.create_tag",
        "provider": "gcp",
        "description": "Point a new tag at a package version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
                "tag": {
                    "type": "string",
                    "description": "Name for the new tag, e.g. latest",
                },
                "version": {
                    "type": "string",
                    "description": "Version name from gcp.artifactregistry.list_versions",
                    "x-enum-from": "gcp.artifactregistry.list_versions",
                },
            },
            "required": ["location", "repository", "package", "tag", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.artifactregistry.update_tag",
        "provider": "gcp",
        "description": "Move an existing tag to a different package version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
                "tag": {
                    "type": "string",
                    "description": "Tag name from gcp.artifactregistry.list_tags",
                    "x-enum-from": "gcp.artifactregistry.list_tags",
                },
                "version": {
                    "type": "string",
                    "description": "Version name from gcp.artifactregistry.list_versions",
                    "x-enum-from": "gcp.artifactregistry.list_versions",
                },
            },
            "required": ["location", "repository", "package", "tag", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.artifactregistry.get_repository_iam_policy",
        "provider": "gcp",
        "description": "Show who may read or push to a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
            },
            "required": ["location", "repository"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.set_repository_iam_policy",
        "provider": "gcp",
        "description": "Replace who may read or push to a repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.artifactregistry.get_repository_iam_policy to avoid lost updates",
                },
            },
            "required": ["location", "repository", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- BigQuery: routine and model writes, table access, row policies ---
    {
        "capability_id": "gcp.bigquery.create_routine",
        "provider": "gcp",
        "description": "Create a BigQuery user-defined function or stored procedure",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "routine_id": {
                    "type": "string",
                    "description": "Name for the new routine",
                },
                "routine_type": {
                    "type": "string",
                    "description": "Kind of routine; SCALAR_FUNCTION by default",
                    "enum": ["SCALAR_FUNCTION", "PROCEDURE", "TABLE_VALUED_FUNCTION"],
                },
                "language": {
                    "type": "string",
                    "description": "Language of the body; SQL by default",
                    "enum": ["SQL", "JAVASCRIPT", "PYTHON", "JAVA", "SCALA"],
                },
                "definition_body": {
                    "type": "string",
                    "description": "Body of the function or procedure, without the CREATE header",
                },
                "arguments": {
                    "type": "array",
                    "description": "Arguments in order, each with name and a type such as INT64 or STRING",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Argument name"},
                            "type": {
                                "type": "string",
                                "description": "Type kind, e.g. INT64",
                            },
                        },
                        "required": ["name", "type"],
                    },
                },
                "return_type": {
                    "type": "string",
                    "description": "Return type kind for a scalar function, e.g. FLOAT64",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["dataset_id", "routine_id", "definition_body"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.update_routine",
        "provider": "gcp",
        "description": "Change a BigQuery routine's body, arguments or description",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "routine_id": {
                    "type": "string",
                    "description": "Routine ID from gcp.bigquery.list_routines",
                    "x-enum-from": "gcp.bigquery.list_routines",
                },
                "routine_type": {
                    "type": "string",
                    "description": "Kind of routine; SCALAR_FUNCTION by default",
                    "enum": ["SCALAR_FUNCTION", "PROCEDURE", "TABLE_VALUED_FUNCTION"],
                },
                "language": {
                    "type": "string",
                    "description": "Language of the body; SQL by default",
                    "enum": ["SQL", "JAVASCRIPT", "PYTHON", "JAVA", "SCALA"],
                },
                "definition_body": {
                    "type": "string",
                    "description": "Body of the function or procedure, without the CREATE header",
                },
                "arguments": {
                    "type": "array",
                    "description": "Arguments in order, each with name and a type such as INT64 or STRING",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Argument name"},
                            "type": {
                                "type": "string",
                                "description": "Type kind, e.g. INT64",
                            },
                        },
                        "required": ["name", "type"],
                    },
                },
                "return_type": {
                    "type": "string",
                    "description": "Return type kind for a scalar function, e.g. FLOAT64",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["dataset_id", "routine_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.update_model",
        "provider": "gcp",
        "description": "Change a BigQuery ML model's description, labels or expiry",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "model_id": {
                    "type": "string",
                    "description": "Model ID from gcp.bigquery.list_models",
                    "x-enum-from": "gcp.bigquery.list_models",
                },
                "description": {"type": "string", "description": "New description"},
                "friendly_name": {"type": "string", "description": "New display name"},
                "labels": {
                    "type": "object",
                    "description": "Labels to set; replaces the current labels",
                    "additionalProperties": {"type": "string"},
                },
                "expiration_ms": {
                    "type": "integer",
                    "description": "Model expiry as epoch milliseconds",
                    "minimum": 0,
                },
            },
            "required": ["dataset_id", "model_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.get_table_iam_policy",
        "provider": "gcp",
        "description": "Show who may read or edit one BigQuery table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
            },
            "required": ["dataset_id", "table_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.set_table_iam_policy",
        "provider": "gcp",
        "description": "Replace who may read or edit one BigQuery table",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.bigquery.get_table_iam_policy to avoid lost updates",
                },
            },
            "required": ["dataset_id", "table_id", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.list_row_access_policies",
        "provider": "gcp",
        "description": "List row-level security policies on a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["dataset_id", "table_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.get_row_access_policy",
        "provider": "gcp",
        "description": "Get one row-level security policy with its filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "policy_id": {
                    "type": "string",
                    "description": "Row access policy ID from gcp.bigquery.list_row_access_policies",
                    "x-enum-from": "gcp.bigquery.list_row_access_policies",
                },
            },
            "required": ["dataset_id", "table_id", "policy_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.create_row_access_policy",
        "provider": "gcp",
        "description": "Limit which table rows a set of principals can see",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "policy_id": {
                    "type": "string",
                    "description": "Name for the new policy",
                },
                "filter_predicate": {
                    "type": "string",
                    "description": 'SQL condition rows must match, e.g. region = "EU"',
                },
                "grantees": {
                    "type": "array",
                    "description": "Principals who see the filtered rows, e.g. user:ana@example.com",
                    "items": {"type": "string"},
                },
            },
            "required": [
                "dataset_id",
                "table_id",
                "policy_id",
                "filter_predicate",
                "grantees",
            ],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.update_row_access_policy",
        "provider": "gcp",
        "description": "Replace a row policy's filter and grantees",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "policy_id": {
                    "type": "string",
                    "description": "Row access policy ID from gcp.bigquery.list_row_access_policies",
                    "x-enum-from": "gcp.bigquery.list_row_access_policies",
                },
                "filter_predicate": {
                    "type": "string",
                    "description": 'SQL condition rows must match, e.g. region = "EU"',
                },
                "grantees": {
                    "type": "array",
                    "description": "Principals who see the filtered rows, e.g. user:ana@example.com",
                    "items": {"type": "string"},
                },
            },
            "required": [
                "dataset_id",
                "table_id",
                "policy_id",
                "filter_predicate",
                "grantees",
            ],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.delete_row_access_policy",
        "provider": "gcp",
        "description": "Remove a row-level security policy from a table",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "table_id": {
                    "type": "string",
                    "description": "Table ID from gcp.bigquery.list_tables",
                    "x-enum-from": "gcp.bigquery.list_tables",
                },
                "policy_id": {
                    "type": "string",
                    "description": "Row access policy ID from gcp.bigquery.list_row_access_policies",
                    "x-enum-from": "gcp.bigquery.list_row_access_policies",
                },
            },
            "required": ["dataset_id", "table_id", "policy_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- BigQuery Data Transfer: scheduled queries and transfers ---
    {
        "capability_id": "gcp.bigquery.list_transfer_data_sources",
        "provider": "gcp",
        "description": "List the data sources BigQuery can import from",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.list_transfer_configs",
        "provider": "gcp",
        "description": "List scheduled queries and data transfers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "data_source_ids": {
                    "type": "array",
                    "description": "Only these sources, e.g. scheduled_query or google_cloud_storage",
                    "items": {"type": "string"},
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.get_transfer_config",
        "provider": "gcp",
        "description": "Get one scheduled query or transfer with its settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "transfer_config": {
                    "type": "string",
                    "description": "Transfer config ID from gcp.bigquery.list_transfer_configs",
                    "x-enum-from": "gcp.bigquery.list_transfer_configs",
                },
            },
            "required": ["location", "transfer_config"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.bigquery.create_transfer_config",
        "provider": "gcp",
        "description": "Create a scheduled query or data transfer into a dataset",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "data_source_id": {
                    "type": "string",
                    "description": "Source ID from gcp.bigquery.list_transfer_data_sources, e.g. scheduled_query",
                    "x-enum-from": "gcp.bigquery.list_transfer_data_sources",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the BigQuery console",
                },
                "destination_dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets to write into",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "params": {
                    "type": "object",
                    "description": "Source settings, e.g. query and destination_table_name_template",
                },
                "schedule": {
                    "type": "string",
                    "description": "Run schedule, e.g. every 24 hours or every mon 09:00",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Pause the transfer so it does not run on schedule",
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run as",
                },
            },
            "required": ["location", "data_source_id", "display_name", "params"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.update_transfer_config",
        "provider": "gcp",
        "description": "Change a transfer's schedule, settings or paused state",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "transfer_config": {
                    "type": "string",
                    "description": "Transfer config ID from gcp.bigquery.list_transfer_configs",
                    "x-enum-from": "gcp.bigquery.list_transfer_configs",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the BigQuery console",
                },
                "destination_dataset_id": {
                    "type": "string",
                    "description": "Dataset ID from gcp.bigquery.list_datasets to write into",
                    "x-enum-from": "gcp.bigquery.list_datasets",
                },
                "params": {
                    "type": "object",
                    "description": "Source settings, e.g. query and destination_table_name_template",
                },
                "schedule": {
                    "type": "string",
                    "description": "Run schedule, e.g. every 24 hours or every mon 09:00",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Pause the transfer so it does not run on schedule",
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run as",
                },
            },
            "required": ["location", "transfer_config"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.delete_transfer_config",
        "provider": "gcp",
        "description": "Delete a scheduled query or transfer and its run history",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "transfer_config": {
                    "type": "string",
                    "description": "Transfer config ID from gcp.bigquery.list_transfer_configs",
                    "x-enum-from": "gcp.bigquery.list_transfer_configs",
                },
            },
            "required": ["location", "transfer_config"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.start_transfer_runs",
        "provider": "gcp",
        "description": "Run a transfer now, or backfill it over a time range",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "transfer_config": {
                    "type": "string",
                    "description": "Transfer config ID from gcp.bigquery.list_transfer_configs",
                    "x-enum-from": "gcp.bigquery.list_transfer_configs",
                },
                "run_time": {
                    "type": "string",
                    "description": "Single run time, RFC 3339; now when no range is given",
                },
                "start_time": {
                    "type": "string",
                    "description": "Backfill range start, RFC 3339",
                },
                "end_time": {
                    "type": "string",
                    "description": "Backfill range end, RFC 3339",
                },
            },
            "required": ["location", "transfer_config"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.bigquery.list_transfer_runs",
        "provider": "gcp",
        "description": "List past and scheduled runs of a transfer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Transfer location, matching the dataset location, e.g. us or europe-west1",
                },
                "transfer_config": {
                    "type": "string",
                    "description": "Transfer config ID from gcp.bigquery.list_transfer_configs",
                    "x-enum-from": "gcp.bigquery.list_transfer_configs",
                },
                "states": {
                    "type": "array",
                    "description": "Only runs in these states, e.g. FAILED or SUCCEEDED",
                    "items": {
                        "type": "string",
                        "enum": [
                            "PENDING",
                            "RUNNING",
                            "SUCCEEDED",
                            "FAILED",
                            "CANCELLED",
                        ],
                    },
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "transfer_config"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Compute Engine: images, subnets, templates, load balancing ---
    {
        "capability_id": "gcp.compute.get_image",
        "provider": "gcp",
        "description": "Get one disk image with its size, family and deprecation state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "image_project": {
                    "type": "string",
                    "description": "Image project, e.g. debian-cloud; defaults to project_id",
                },
                "image": {
                    "type": "string",
                    "description": "Image name from gcp.compute.list_images",
                    "x-enum-from": "gcp.compute.list_images",
                },
            },
            "required": ["image"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.create_image",
        "provider": "gcp",
        "description": "Create a custom image from a disk, snapshot or another image",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "name": {"type": "string", "description": "Name for the new image"},
                "zone": _ZONE,
                "source_disk": {
                    "type": "string",
                    "description": "Disk name from gcp.compute.list_disks; needs zone",
                    "x-enum-from": "gcp.compute.list_disks",
                },
                "source_snapshot": {
                    "type": "string",
                    "description": "Snapshot from gcp.compute.list_snapshots",
                    "x-enum-from": "gcp.compute.list_snapshots",
                },
                "source_image": {
                    "type": "string",
                    "description": "Image path to copy, e.g. projects/debian-cloud/global/images/family/debian-12",
                },
                "family": {
                    "type": "string",
                    "description": "Image family to add the image to, e.g. web-base",
                },
                "labels": _LABELS,
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "force": {
                    "type": "boolean",
                    "description": "Create from a disk even while it is attached to a running VM",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_image",
        "provider": "gcp",
        "description": "Delete a custom disk image",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "image": {
                    "type": "string",
                    "description": "Image name from gcp.compute.list_images",
                    "x-enum-from": "gcp.compute.list_images",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["image"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.deprecate_image",
        "provider": "gcp",
        "description": "Mark a custom image deprecated, obsolete or active again",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "image": {
                    "type": "string",
                    "description": "Image name from gcp.compute.list_images",
                    "x-enum-from": "gcp.compute.list_images",
                },
                "state": {
                    "type": "string",
                    "description": "New lifecycle state of the image",
                    "enum": ["ACTIVE", "DEPRECATED", "OBSOLETE", "DELETED"],
                },
                "replacement": {
                    "type": "string",
                    "description": "Image path users should move to, e.g. projects/p/global/images/web-v2",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["image", "state"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.create_subnetwork",
        "provider": "gcp",
        "description": "Create a subnetwork with an IP range in a VPC network",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "name": {
                    "type": "string",
                    "description": "Name for the new subnetwork",
                },
                "network": _NETWORK,
                "ip_cidr_range": {
                    "type": "string",
                    "description": "Primary IPv4 range, e.g. 10.10.0.0/24",
                },
                "private_ip_google_access": {
                    "type": "boolean",
                    "description": "Let VMs without public IPs reach Google APIs",
                },
                "flow_logs": {
                    "type": "boolean",
                    "description": "Turn on VPC flow logs for the subnetwork",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["region", "name", "ip_cidr_range"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.update_subnetwork",
        "provider": "gcp",
        "description": "Change a subnetwork's Google API access or flow logs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "subnetwork": {
                    "type": "string",
                    "description": "Subnetwork name from gcp.compute.list_subnetworks",
                    "x-enum-from": "gcp.compute.list_subnetworks",
                },
                "private_ip_google_access": {
                    "type": "boolean",
                    "description": "Let VMs without public IPs reach Google APIs",
                },
                "flow_logs": {
                    "type": "boolean",
                    "description": "Turn VPC flow logs on or off",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["region", "subnetwork"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.expand_subnetwork",
        "provider": "gcp",
        "description": "Widen a subnetwork's primary IP range; it cannot shrink later",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "subnetwork": {
                    "type": "string",
                    "description": "Subnetwork name from gcp.compute.list_subnetworks",
                    "x-enum-from": "gcp.compute.list_subnetworks",
                },
                "ip_cidr_range": {
                    "type": "string",
                    "description": "Larger range containing the current one, e.g. 10.10.0.0/20",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["region", "subnetwork", "ip_cidr_range"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.delete_subnetwork",
        "provider": "gcp",
        "description": "Delete a subnetwork that no VM uses",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "subnetwork": {
                    "type": "string",
                    "description": "Subnetwork name from gcp.compute.list_subnetworks",
                    "x-enum-from": "gcp.compute.list_subnetworks",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["region", "subnetwork"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.update_firewall",
        "provider": "gcp",
        "description": "Change a firewall rule's ports, ranges, targets or priority",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "firewall": {
                    "type": "string",
                    "description": "Firewall rule name from gcp.compute.list_firewalls",
                    "x-enum-from": "gcp.compute.list_firewalls",
                },
                "allowed": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "protocol": {
                                "type": "string",
                                "description": "Protocol, e.g. tcp, udp, icmp or all",
                            },
                            "ports": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Ports or ranges, e.g. 22 or 8000-8100",
                            },
                        },
                        "required": ["protocol"],
                    },
                    "description": "Traffic to allow; replaces the current list",
                },
                "denied": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "protocol": {
                                "type": "string",
                                "description": "Protocol, e.g. tcp, udp, icmp or all",
                            },
                            "ports": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Ports or ranges, e.g. 22 or 8000-8100",
                            },
                        },
                        "required": ["protocol"],
                    },
                    "description": "Traffic to deny; replaces the current list",
                },
                "source_ranges": {
                    "type": "array",
                    "description": "Source CIDR ranges for ingress; replaces the current list",
                    "items": {"type": "string"},
                },
                "destination_ranges": {
                    "type": "array",
                    "description": "Destination CIDR ranges for egress; replaces the current list",
                    "items": {"type": "string"},
                },
                "target_tags": {
                    "type": "array",
                    "description": "Network tags of instances the rule applies to",
                    "items": {"type": "string"},
                },
                "priority": {
                    "type": "integer",
                    "description": "Rule priority from 0 to 65535; lower wins",
                    "minimum": 0,
                    "maximum": 65535,
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Turn the rule off without deleting it",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["firewall"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.create_instance_template",
        "provider": "gcp",
        "description": "Create an instance template for managed instance groups",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "name": {"type": "string", "description": "Name for the new template"},
                "machine_type": {
                    "type": "string",
                    "description": "Machine type from gcp.compute.list_machine_types, e.g. e2-small",
                },
                "source_image": {
                    "type": "string",
                    "description": "Boot image path, e.g. projects/debian-cloud/global/images/family/debian-12",
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Boot disk size in GB; defaults to the image size",
                    "minimum": 10,
                },
                "network": _SHARED_NETWORK,
                "external_ip": {
                    "type": "boolean",
                    "description": "Give each VM an ephemeral public IP; true when left out",
                },
                "labels": _LABELS,
                "tags": {
                    "type": "array",
                    "description": "Network tags used by firewall rules",
                    "items": {"type": "string"},
                },
                "metadata": _METADATA,
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run as",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "request_id": _REQUEST_ID,
            },
            "required": ["name", "machine_type", "source_image"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.set_instance_group_template",
        "provider": "gcp",
        "description": "Switch a managed instance group to another template",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "group": _MIG,
                "template": _TEMPLATE,
                "request_id": _REQUEST_ID,
            },
            "required": ["zone", "group", "template"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_instance_groups",
        "provider": "gcp",
        "description": "List unmanaged and managed instance groups in a zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_instance_group_instances",
        "provider": "gcp",
        "description": "List the VMs in an instance group and their state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "group": {
                    "type": "string",
                    "description": "Group name from gcp.compute.list_instance_groups",
                    "x-enum-from": "gcp.compute.list_instance_groups",
                },
                "running_only": {
                    "type": "boolean",
                    "description": "Only list VMs that are running",
                },
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone", "group"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_disk_types",
        "provider": "gcp",
        "description": "List disk types offered in a zone, e.g. pd-ssd",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": _ZONE,
                "filter": _filter("name = pd-ssd"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_target_http_proxies",
        "provider": "gcp",
        "description": "List target HTTP proxies used by external HTTP load balancers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_target_https_proxies",
        "provider": "gcp",
        "description": "List target HTTPS proxies with their certificates and URL maps",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_url_maps",
        "provider": "gcp",
        "description": "List URL maps that route load balancer traffic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_security_policies",
        "provider": "gcp",
        "description": "Show Cloud Armor policies with their rule counts and type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_interconnects",
        "provider": "gcp",
        "description": "List Dedicated and Partner Interconnect connections",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_target_pools",
        "provider": "gcp",
        "description": "List target pools used by network load balancers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["region"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_vpn_gateways",
        "provider": "gcp",
        "description": "List HA VPN gateways in a region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["region"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_vpn_tunnels",
        "provider": "gcp",
        "description": "List VPN tunnels in a region with their status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["region"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.list_resource_policies",
        "provider": "gcp",
        "description": "List snapshot schedules and other resource policies in a region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "filter": _filter("name = web-*"),
                "page_size": _page_size(500),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["region"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_url_map",
        "provider": "gcp",
        "description": "Get one URL map with its host and path rules",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "url_map": {
                    "type": "string",
                    "description": "URL map name from gcp.compute.list_url_maps",
                    "x-enum-from": "gcp.compute.list_url_maps",
                },
            },
            "required": ["url_map"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_security_policy",
        "provider": "gcp",
        "description": "Get one Cloud Armor policy with its rules",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "security_policy": {
                    "type": "string",
                    "description": "Policy name from gcp.compute.list_security_policies",
                    "x-enum-from": "gcp.compute.list_security_policies",
                },
            },
            "required": ["security_policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- GKE: labels, maintenance, node pool upgrades, cancel ---
    {
        "capability_id": "gcp.container.set_resource_labels",
        "provider": "gcp",
        "description": "Replace the labels on a GKE cluster and its resources",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "labels": {
                    "type": "object",
                    "description": "Labels to set; replaces the current labels",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["location", "cluster", "labels"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.set_maintenance_policy",
        "provider": "gcp",
        "description": "Set when GKE may run automatic upgrades on a cluster",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "daily_start_time": {
                    "type": "string",
                    "description": "Daily 4-hour window start in UTC, e.g. 03:00; or use start_time",
                },
                "start_time": {
                    "type": "string",
                    "description": "Recurring window start, RFC 3339, e.g. 2026-01-03T01:00:00Z",
                },
                "end_time": {
                    "type": "string",
                    "description": "Recurring window end, RFC 3339; sets the window length",
                },
                "recurrence": {
                    "type": "string",
                    "description": "RFC 5545 rule for the recurring window, e.g. FREQ=WEEKLY;BYDAY=SA,SU",
                },
            },
            "required": ["location", "cluster"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.update_node_pool",
        "provider": "gcp",
        "description": "Upgrade a node pool or change its machine type, image or labels",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "cluster": {
                    "type": "string",
                    "description": "Cluster name from gcp.container.list_clusters",
                    "x-enum-from": "gcp.container.list_clusters",
                },
                "node_pool": {
                    "type": "string",
                    "description": "Node pool name from gcp.container.list_node_pools",
                    "x-enum-from": "gcp.container.list_node_pools",
                },
                "node_version": {
                    "type": "string",
                    "description": "Version from gcp.container.get_server_config, or latest; keeps current if left out",
                },
                "image_type": {
                    "type": "string",
                    "description": "Node image, e.g. COS_CONTAINERD or UBUNTU_CONTAINERD",
                },
                "machine_type": {
                    "type": "string",
                    "description": "Machine type from gcp.compute.list_machine_types, e.g. e2-standard-4",
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Boot disk size per node in GB",
                    "minimum": 10,
                },
                "labels": {
                    "type": "object",
                    "description": "Kubernetes node labels; replaces the current labels",
                    "additionalProperties": {"type": "string"},
                },
                "tags": {
                    "type": "array",
                    "description": "Network tags for the node VMs; replaces the current tags",
                    "items": {"type": "string"},
                },
            },
            "required": ["location", "cluster", "node_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.container.cancel_operation",
        "provider": "gcp",
        "description": "Cancel a running GKE operation such as an upgrade",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region or zone of the cluster, e.g. us-central1",
                },
                "operation": {
                    "type": "string",
                    "description": "Operation name from gcp.container.list_operations",
                    "x-enum-from": "gcp.container.list_operations",
                },
            },
            "required": ["location", "operation"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud SQL: clone, failover, replicas, restore, users, certs ---
    {
        "capability_id": "gcp.sql.clone_instance",
        "provider": "gcp",
        "description": "Clone a Cloud SQL instance, optionally to a point in time",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "destination_instance": {
                    "type": "string",
                    "description": "Name for the new cloned instance",
                },
                "point_in_time": {
                    "type": "string",
                    "description": "Clone state as of this RFC 3339 time; latest when left out",
                },
            },
            "required": ["instance", "destination_instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.failover_instance",
        "provider": "gcp",
        "description": "Fail a high-availability instance over to its standby zone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.promote_replica",
        "provider": "gcp",
        "description": "Promote a read replica to a standalone primary instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Replica instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.restore_backup",
        "provider": "gcp",
        "description": "Overwrite an instance's data with a backup; current data is lost",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances to restore into",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "backup_id": {
                    "type": "string",
                    "description": "Backup ID from gcp.sql.list_backup_runs",
                    "x-enum-from": "gcp.sql.list_backup_runs",
                },
                "source_instance": {
                    "type": "string",
                    "description": "Instance the backup was taken from; the target instance by default",
                },
            },
            "required": ["instance", "backup_id"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.update_user",
        "provider": "gcp",
        "description": "Change a Cloud SQL user's password",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "user": {
                    "type": "string",
                    "description": "User name from gcp.sql.list_users",
                    "x-enum-from": "gcp.sql.list_users",
                },
                "host": {
                    "type": "string",
                    "description": "MySQL host of the user, e.g. %; omit for PostgreSQL",
                },
                "password": {
                    "type": "string",
                    "description": "New password for the user",
                },
            },
            "required": ["instance", "user", "password"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.list_ssl_certs",
        "provider": "gcp",
        "description": "List client certificates issued for a Cloud SQL instance",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
            },
            "required": ["instance"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.sql.delete_ssl_cert",
        "provider": "gcp",
        "description": "Revoke a client certificate so it can no longer connect",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "instance": {
                    "type": "string",
                    "description": "Instance name from gcp.sql.list_instances",
                    "x-enum-from": "gcp.sql.list_instances",
                },
                "sha1_fingerprint": {
                    "type": "string",
                    "description": "Certificate fingerprint from gcp.sql.list_ssl_certs",
                    "x-enum-from": "gcp.sql.list_ssl_certs",
                },
            },
            "required": ["instance", "sha1_fingerprint"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Logging: log views, linked datasets, settings ---
    {
        "capability_id": "gcp.logging.create_log_view",
        "provider": "gcp",
        "description": "Create a log view that exposes a filtered slice of a log bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "view": {
                    "type": "string",
                    "description": "ID for the new view, e.g. web-only",
                },
                "filter": {
                    "type": "string",
                    "description": 'Which logs the view shows, e.g. LOG_ID("stdout")',
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["log_bucket", "view"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.update_log_view",
        "provider": "gcp",
        "description": "Change a log view's filter or description",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "view": {
                    "type": "string",
                    "description": "View ID from gcp.logging.list_log_views",
                    "x-enum-from": "gcp.logging.list_log_views",
                },
                "filter": {
                    "type": "string",
                    "description": 'Which logs the view shows, e.g. LOG_ID("stdout")',
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["log_bucket", "view"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.delete_log_view",
        "provider": "gcp",
        "description": "Remove a view so the users it scoped lose that access",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "view": {
                    "type": "string",
                    "description": "View ID from gcp.logging.list_log_views",
                    "x-enum-from": "gcp.logging.list_log_views",
                },
            },
            "required": ["log_bucket", "view"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.list_links",
        "provider": "gcp",
        "description": "List BigQuery datasets linked to a log bucket for Log Analytics",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["log_bucket"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.create_link",
        "provider": "gcp",
        "description": "Link a log bucket to a BigQuery dataset for SQL queries",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "link": {
                    "type": "string",
                    "description": "ID for the link; also the BigQuery dataset ID, e.g. app_logs",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["log_bucket", "link"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.delete_link",
        "provider": "gcp",
        "description": "Remove the BigQuery dataset link from a log bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "link": {
                    "type": "string",
                    "description": "Link ID from gcp.logging.list_links",
                    "x-enum-from": "gcp.logging.list_links",
                },
            },
            "required": ["log_bucket", "link"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.get_settings",
        "provider": "gcp",
        "description": "Show the project's default log storage location and sink settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.update_settings",
        "provider": "gcp",
        "description": "Change the default location or sink used for new log buckets",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "storage_location": {
                    "type": "string",
                    "description": "Default region for new _Default and _Required buckets, e.g. europe-west1",
                },
                "disable_default_sink": {
                    "type": "boolean",
                    "description": "Stop the _Default sink from routing logs in new projects",
                },
                "kms_key_name": {
                    "type": "string",
                    "description": "Cloud KMS key for new log buckets, e.g. projects/p/locations/l/keyRings/r/cryptoKeys/k",
                },
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.logging.get_cmek_settings",
        "provider": "gcp",
        "description": "Show the customer-managed encryption key used for log routing",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Service Usage batches; Cloud Billing accounts and catalog ---
    {
        "capability_id": "gcp.serviceusage.batch_enable_services",
        "provider": "gcp",
        "description": "Turn on up to 20 Google Cloud APIs in one request",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "services": {
                    "type": "array",
                    "description": "API service names, e.g. run.googleapis.com and pubsub.googleapis.com",
                    "items": {"type": "string"},
                },
            },
            "required": ["services"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.serviceusage.batch_get_services",
        "provider": "gcp",
        "description": "Check whether up to 30 APIs are turned on",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "services": {
                    "type": "array",
                    "description": "API service names, e.g. run.googleapis.com and pubsub.googleapis.com",
                    "items": {"type": "string"},
                },
            },
            "required": ["services"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.serviceusage.get_operation",
        "provider": "gcp",
        "description": "Check progress of an API enable or disable request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "description": "Operation name returned by an enable or disable capability",
                },
            },
            "required": ["operation"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.billing.get_account",
        "provider": "gcp",
        "description": "Get one Cloud Billing account with its currency and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "billing_account": {
                    "type": "string",
                    "description": "Billing account from gcp.billing.list_accounts, e.g. 012345-6789AB-CDEF01",
                    "x-enum-from": "gcp.billing.list_accounts",
                },
            },
            "required": ["billing_account"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.billing.list_services",
        "provider": "gcp",
        "description": "List Google Cloud services in the public pricing catalog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": _page_size(5000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.billing.list_skus",
        "provider": "gcp",
        "description": "List priced SKUs for a service in the public pricing catalog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "service": {
                    "type": "string",
                    "description": "Service ID from gcp.billing.list_services, e.g. 6F81-5844-456A",
                    "x-enum-from": "gcp.billing.list_services",
                },
                "currency_code": {
                    "type": "string",
                    "description": "ISO 4217 currency for prices, e.g. EUR; USD by default",
                },
                "page_size": _page_size(5000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- IAM: workload identity federation and deny policies ---
    {
        "capability_id": "gcp.iam.list_workload_identity_pools",
        "provider": "gcp",
        "description": "List workload identity pools for keyless access from outside GCP",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "show_deleted": {
                    "type": "boolean",
                    "description": "Include pools deleted in the last 30 days",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.get_workload_identity_pool",
        "provider": "gcp",
        "description": "Show a pool's display name, state and whether it is disabled",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
            },
            "required": ["pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.create_workload_identity_pool",
        "provider": "gcp",
        "description": "Create a pool that outside identities can federate into",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "ID for the new pool, 4-32 lowercase letters, digits or dashes",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console, up to 32 characters",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Stop the pool from exchanging any tokens",
                },
            },
            "required": ["pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.update_workload_identity_pool",
        "provider": "gcp",
        "description": "Rename, describe, enable or disable a workload identity pool",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console, up to 32 characters",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Stop the pool from exchanging any tokens",
                },
            },
            "required": ["pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.delete_workload_identity_pool",
        "provider": "gcp",
        "description": "Delete a workload identity pool; it can be restored for 30 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
            },
            "required": ["pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.undelete_workload_identity_pool",
        "provider": "gcp",
        "description": "Restore a workload identity pool deleted in the last 30 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
            },
            "required": ["pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.list_workload_identity_providers",
        "provider": "gcp",
        "description": "List identity providers configured in a pool",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
                "show_deleted": {
                    "type": "boolean",
                    "description": "Include providers deleted in the last 30 days",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.get_workload_identity_provider",
        "provider": "gcp",
        "description": "Get one workload identity provider with its attribute mapping",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
                "provider": {
                    "type": "string",
                    "description": "Provider ID from gcp.iam.list_workload_identity_providers",
                    "x-enum-from": "gcp.iam.list_workload_identity_providers",
                },
            },
            "required": ["pool", "provider"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.create_workload_identity_provider",
        "provider": "gcp",
        "description": "Trust an OIDC issuer or AWS account inside a pool",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
                "provider": {
                    "type": "string",
                    "description": "ID for the new provider, 4-32 lowercase letters, digits or dashes",
                },
                "issuer_uri": {
                    "type": "string",
                    "description": "OIDC issuer URL, e.g. https://token.actions.githubusercontent.com",
                },
                "allowed_audiences": {
                    "type": "array",
                    "description": "Accepted OIDC audiences; the provider's full name by default",
                    "items": {"type": "string"},
                },
                "aws_account_id": {
                    "type": "string",
                    "description": "AWS account ID to trust instead of an OIDC issuer",
                },
                "attribute_mapping": {
                    "type": "object",
                    "description": "Maps Google attributes to token claims, e.g. google.subject",
                    "additionalProperties": {"type": "string"},
                },
                "attribute_condition": {
                    "type": "string",
                    "description": 'CEL condition tokens must meet, e.g. assertion.repository_owner == "acme"',
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console, up to 32 characters",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Stop the pool from exchanging any tokens",
                },
            },
            "required": ["pool", "provider", "attribute_mapping"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.delete_workload_identity_provider",
        "provider": "gcp",
        "description": "Stop trusting an external identity provider and remove it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "pool": {
                    "type": "string",
                    "description": "Pool ID from gcp.iam.list_workload_identity_pools",
                    "x-enum-from": "gcp.iam.list_workload_identity_pools",
                },
                "provider": {
                    "type": "string",
                    "description": "Provider ID from gcp.iam.list_workload_identity_providers",
                    "x-enum-from": "gcp.iam.list_workload_identity_providers",
                },
            },
            "required": ["pool", "provider"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.list_deny_policies",
        "provider": "gcp",
        "description": "List IAM deny policies attached to a project, folder or organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //cloudresourcemanager.googleapis.com/folders/123",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.get_deny_policy",
        "provider": "gcp",
        "description": "Show which principals a deny policy blocks from which permissions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //cloudresourcemanager.googleapis.com/folders/123",
                },
                "policy": {
                    "type": "string",
                    "description": "Deny policy ID from gcp.iam.list_deny_policies",
                    "x-enum-from": "gcp.iam.list_deny_policies",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.create_deny_policy",
        "provider": "gcp",
        "description": "Block principals from using permissions, whatever roles they hold",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //cloudresourcemanager.googleapis.com/folders/123",
                },
                "policy": {
                    "type": "string",
                    "description": "ID for the new policy, lowercase letters, digits and dashes",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console",
                },
                "rules": {
                    "type": "array",
                    "description": "Deny rules with the principals and permissions to block",
                    "items": {
                        "type": "object",
                        "properties": {
                            "denied_principals": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Who is denied, e.g. principalSet://goog/public:all",
                            },
                            "denied_permissions": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Permissions to deny, e.g. cloudresourcemanager.googleapis.com/projects.delete",
                            },
                            "exception_principals": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Principals exempt from the rule",
                            },
                        },
                        "required": ["denied_principals", "denied_permissions"],
                    },
                },
            },
            "required": ["policy", "rules"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.iam.delete_deny_policy",
        "provider": "gcp",
        "description": "Delete an IAM deny policy so its rules stop applying",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "resource": {
                    "type": "string",
                    "description": "Full resource name, e.g. //cloudresourcemanager.googleapis.com/folders/123",
                },
                "policy": {
                    "type": "string",
                    "description": "Deny policy ID from gcp.iam.list_deny_policies",
                    "x-enum-from": "gcp.iam.list_deny_policies",
                },
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.iam.get_deny_policy to avoid deleting a newer version",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Monitoring: services, SLOs, snoozes, dashboards, metrics ---
    {
        "capability_id": "gcp.monitoring.list_services",
        "provider": "gcp",
        "description": "List services that SLOs are defined against",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter("cloud_run:*"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.get_service",
        "provider": "gcp",
        "description": "Show a monitored service's type, labels and how it is identified",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "Service ID from gcp.monitoring.list_services",
                    "x-enum-from": "gcp.monitoring.list_services",
                },
            },
            "required": ["service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_service",
        "provider": "gcp",
        "description": "Create a custom service to attach SLOs to",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "ID for the new service, e.g. checkout-api",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console",
                },
            },
            "required": ["service", "display_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.delete_service",
        "provider": "gcp",
        "description": "Delete a monitored service and its SLOs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "Service ID from gcp.monitoring.list_services",
                    "x-enum-from": "gcp.monitoring.list_services",
                },
            },
            "required": ["service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_slos",
        "provider": "gcp",
        "description": "List service level objectives defined on a service",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "Service ID from gcp.monitoring.list_services",
                    "x-enum-from": "gcp.monitoring.list_services",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["service"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.get_slo",
        "provider": "gcp",
        "description": "Get one service level objective with its goal and indicator",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "Service ID from gcp.monitoring.list_services",
                    "x-enum-from": "gcp.monitoring.list_services",
                },
                "slo": {
                    "type": "string",
                    "description": "SLO ID from gcp.monitoring.list_slos",
                    "x-enum-from": "gcp.monitoring.list_slos",
                },
            },
            "required": ["service", "slo"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_slo",
        "provider": "gcp",
        "description": "Create a request-based SLO from good and total metric filters",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "Service ID from gcp.monitoring.list_services",
                    "x-enum-from": "gcp.monitoring.list_services",
                },
                "slo": {
                    "type": "string",
                    "description": "ID for the new SLO, e.g. availability-99",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console",
                },
                "goal": {
                    "type": "number",
                    "description": "Target fraction of good requests, e.g. 0.995",
                    "exclusiveMinimum": 0,
                    "exclusiveMaximum": 1,
                },
                "rolling_period_days": {
                    "type": "integer",
                    "description": "Length of the rolling window in days; use this or calendar_period",
                    "minimum": 1,
                    "maximum": 30,
                },
                "calendar_period": {
                    "type": "string",
                    "description": "Calendar window; use this or rolling_period_days",
                    "enum": ["DAY", "WEEK", "FORTNIGHT", "MONTH"],
                },
                "good_filter": {
                    "type": "string",
                    "description": "Monitoring filter selecting good requests",
                },
                "total_filter": {
                    "type": "string",
                    "description": "Monitoring filter selecting all requests",
                },
            },
            "required": ["service", "goal", "good_filter", "total_filter"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.delete_slo",
        "provider": "gcp",
        "description": "Delete a service level objective",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "service": {
                    "type": "string",
                    "description": "Service ID from gcp.monitoring.list_services",
                    "x-enum-from": "gcp.monitoring.list_services",
                },
                "slo": {
                    "type": "string",
                    "description": "SLO ID from gcp.monitoring.list_slos",
                    "x-enum-from": "gcp.monitoring.list_slos",
                },
            },
            "required": ["service", "slo"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_snoozes",
        "provider": "gcp",
        "description": "List snoozes that mute alert policies for a time window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "filter": _filter('interval.end_time > "2026-01-01T00:00:00Z"'),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_snooze",
        "provider": "gcp",
        "description": "Mute alert policies between two times, e.g. during maintenance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console, e.g. DB upgrade",
                },
                "alert_policies": {
                    "type": "array",
                    "description": "Alert policy names from gcp.monitoring.list_alert_policies",
                    "items": {"type": "string"},
                },
                "start_time": {
                    "type": "string",
                    "description": "When muting starts, RFC 3339; now by default",
                },
                "end_time": {
                    "type": "string",
                    "description": "When muting ends, RFC 3339",
                },
            },
            "required": ["display_name", "alert_policies", "end_time"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.update_snooze",
        "provider": "gcp",
        "description": "Rename a snooze or move its end time, e.g. to end it early",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "snooze": {
                    "type": "string",
                    "description": "Snooze ID from gcp.monitoring.list_snoozes",
                    "x-enum-from": "gcp.monitoring.list_snoozes",
                },
                "display_name": {
                    "type": "string",
                    "description": "New name shown in the console",
                },
                "end_time": {
                    "type": "string",
                    "description": "New end time, RFC 3339; a past time ends the snooze now",
                },
            },
            "required": ["snooze"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.list_dashboards",
        "provider": "gcp",
        "description": "Show custom dashboards with their display name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.get_dashboard",
        "provider": "gcp",
        "description": "Get one dashboard with its full layout and charts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dashboard": {
                    "type": "string",
                    "description": "Dashboard ID from gcp.monitoring.list_dashboards",
                    "x-enum-from": "gcp.monitoring.list_dashboards",
                },
            },
            "required": ["dashboard"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_dashboard",
        "provider": "gcp",
        "description": "Create a dashboard from a layout of charts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console",
                },
                "layout_type": {
                    "type": "string",
                    "description": "Layout style of the dashboard",
                    "enum": ["mosaicLayout", "gridLayout", "rowLayout", "columnLayout"],
                },
                "layout": {
                    "type": "object",
                    "description": 'Layout body for layout_type, e.g. {"columns": 2, "widgets": [...]}',
                },
                "labels": _LABELS,
            },
            "required": ["display_name", "layout_type", "layout"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.delete_dashboard",
        "provider": "gcp",
        "description": "Remove a custom dashboard and its charts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dashboard": {
                    "type": "string",
                    "description": "Dashboard ID from gcp.monitoring.list_dashboards",
                    "x-enum-from": "gcp.monitoring.list_dashboards",
                },
            },
            "required": ["dashboard"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.create_metric_descriptor",
        "provider": "gcp",
        "description": "Define a custom metric type to write time series to",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "type": {
                    "type": "string",
                    "description": "Metric type, e.g. custom.googleapis.com/checkout/latency",
                },
                "metric_kind": {
                    "type": "string",
                    "description": "How values relate over time",
                    "enum": ["GAUGE", "DELTA", "CUMULATIVE"],
                },
                "value_type": {
                    "type": "string",
                    "description": "Type of each data point",
                    "enum": ["BOOL", "INT64", "DOUBLE", "STRING", "DISTRIBUTION"],
                },
                "unit": {"type": "string", "description": "UCUM unit, e.g. ms or 1"},
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "labels": {
                    "type": "array",
                    "description": "Label keys each time series can carry, e.g. region",
                    "items": {"type": "string"},
                },
            },
            "required": ["type", "metric_kind", "value_type"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.delete_metric_descriptor",
        "provider": "gcp",
        "description": "Delete a custom metric type and all its data",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "type": {
                    "type": "string",
                    "description": "Custom metric type from gcp.monitoring.list_metric_descriptors",
                },
            },
            "required": ["type"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Build: private worker pools and repository connections ---
    {
        "capability_id": "gcp.cloudbuild.list_worker_pools",
        "provider": "gcp",
        "description": "List private Cloud Build worker pools in a region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.get_worker_pool",
        "provider": "gcp",
        "description": "Get one private worker pool with its machine and network",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "worker_pool": {
                    "type": "string",
                    "description": "Worker pool ID from gcp.cloudbuild.list_worker_pools",
                    "x-enum-from": "gcp.cloudbuild.list_worker_pools",
                },
            },
            "required": ["location", "worker_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.create_worker_pool",
        "provider": "gcp",
        "description": "Add a private pool of build machines with a chosen machine type and network",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "worker_pool": {
                    "type": "string",
                    "description": "ID for the new pool, e.g. private-builds",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console",
                },
                "machine_type": {
                    "type": "string",
                    "description": "Machine type, e.g. e2-standard-4",
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Disk size per worker in GB",
                    "minimum": 100,
                    "maximum": 4000,
                },
                "no_external_ip": {
                    "type": "boolean",
                    "description": "Give workers no public IP addresses",
                },
                "peered_network": {
                    "type": "string",
                    "description": "VPC to peer with, e.g. projects/p/global/networks/default",
                },
            },
            "required": ["location", "worker_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.delete_worker_pool",
        "provider": "gcp",
        "description": "Remove a private build pool; builds can no longer target it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "worker_pool": {
                    "type": "string",
                    "description": "Worker pool ID from gcp.cloudbuild.list_worker_pools",
                    "x-enum-from": "gcp.cloudbuild.list_worker_pools",
                },
            },
            "required": ["location", "worker_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.list_connections",
        "provider": "gcp",
        "description": "List GitHub, GitLab and Bitbucket host connections",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.get_connection",
        "provider": "gcp",
        "description": "Get one host connection and its installation state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "connection": {
                    "type": "string",
                    "description": "Connection ID from gcp.cloudbuild.list_connections",
                    "x-enum-from": "gcp.cloudbuild.list_connections",
                },
            },
            "required": ["location", "connection"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.delete_connection",
        "provider": "gcp",
        "description": "Delete a host connection and its linked repositories",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "connection": {
                    "type": "string",
                    "description": "Connection ID from gcp.cloudbuild.list_connections",
                    "x-enum-from": "gcp.cloudbuild.list_connections",
                },
            },
            "required": ["location", "connection"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.cloudbuild.list_repositories",
        "provider": "gcp",
        "description": "List repositories linked through a host connection",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "connection": {
                    "type": "string",
                    "description": "Connection ID from gcp.cloudbuild.list_connections",
                    "x-enum-from": "gcp.cloudbuild.list_connections",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "connection"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud DNS: zone edits, server policies, response policies ---
    {
        "capability_id": "gcp.dns.update_managed_zone",
        "provider": "gcp",
        "description": "Change a managed zone's description or labels",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "zone": {
                    "type": "string",
                    "description": "Managed zone name from gcp.dns.list_managed_zones",
                    "x-enum-from": "gcp.dns.list_managed_zones",
                },
                "description": {"type": "string", "description": "New description"},
                "labels": {
                    "type": "object",
                    "description": "Labels to set; replaces the current labels",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["zone"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.list_policies",
        "provider": "gcp",
        "description": "List DNS server policies for inbound forwarding and logging",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.dns.get_policy",
        "provider": "gcp",
        "description": "Show a DNS server policy's networks, logging and alternative name servers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "policy": {
                    "type": "string",
                    "description": "Policy name from gcp.dns.list_policies",
                    "x-enum-from": "gcp.dns.list_policies",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.dns.create_policy",
        "provider": "gcp",
        "description": "Create a DNS server policy for VPC networks",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "policy": {"type": "string", "description": "Name for the new policy"},
                "networks": {
                    "type": "array",
                    "description": "VPC networks from gcp.compute.list_networks the policy applies to",
                    "items": {"type": "string"},
                },
                "enable_inbound_forwarding": {
                    "type": "boolean",
                    "description": "Let on-premises resolvers query this VPC's private zones",
                },
                "enable_logging": {
                    "type": "boolean",
                    "description": "Log DNS queries from the networks",
                },
                "alternative_name_servers": {
                    "type": "array",
                    "description": "Name server IPs to use instead of Cloud DNS, e.g. 10.0.0.53",
                    "items": {"type": "string"},
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["policy", "networks"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.delete_policy",
        "provider": "gcp",
        "description": "Delete a DNS server policy that no network uses",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "policy": {
                    "type": "string",
                    "description": "Policy name from gcp.dns.list_policies",
                    "x-enum-from": "gcp.dns.list_policies",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.list_response_policies",
        "provider": "gcp",
        "description": "List DNS response policies that override answers in VPCs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.dns.create_response_policy",
        "provider": "gcp",
        "description": "Create a response policy to override DNS answers in VPCs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "response_policy": {
                    "type": "string",
                    "description": "Name for the new response policy",
                },
                "networks": {
                    "type": "array",
                    "description": "VPC networks from gcp.compute.list_networks the policy applies to",
                    "items": {"type": "string"},
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["response_policy", "networks"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.delete_response_policy",
        "provider": "gcp",
        "description": "Delete a response policy that has no rules left",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "response_policy": {
                    "type": "string",
                    "description": "Response policy name from gcp.dns.list_response_policies",
                    "x-enum-from": "gcp.dns.list_response_policies",
                },
            },
            "required": ["response_policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.list_response_policy_rules",
        "provider": "gcp",
        "description": "Show the DNS names a response policy overrides and what they resolve to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "response_policy": {
                    "type": "string",
                    "description": "Response policy name from gcp.dns.list_response_policies",
                    "x-enum-from": "gcp.dns.list_response_policies",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["response_policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.dns.create_response_policy_rule",
        "provider": "gcp",
        "description": "Answer a DNS name with fixed records, or bypass the policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "response_policy": {
                    "type": "string",
                    "description": "Response policy name from gcp.dns.list_response_policies",
                    "x-enum-from": "gcp.dns.list_response_policies",
                },
                "rule": {"type": "string", "description": "Name for the new rule"},
                "dns_name": {
                    "type": "string",
                    "description": "Name to match, e.g. api.example.com. or *.example.com.",
                },
                "type": {
                    "type": "string",
                    "description": "Record type to answer with, e.g. A or CNAME; omit with bypass",
                },
                "rrdatas": {
                    "type": "array",
                    "description": "Record values to answer with, e.g. 10.0.0.5",
                    "items": {"type": "string"},
                },
                "ttl": {
                    "type": "integer",
                    "description": "Record TTL in seconds; 300 by default",
                    "minimum": 0,
                },
                "bypass": {
                    "type": "boolean",
                    "description": "Skip the policy for this name instead of answering",
                },
            },
            "required": ["response_policy", "rule", "dns_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.dns.delete_response_policy_rule",
        "provider": "gcp",
        "description": "Remove an override rule from a response policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "response_policy": {
                    "type": "string",
                    "description": "Response policy name from gcp.dns.list_response_policies",
                    "x-enum-from": "gcp.dns.list_response_policies",
                },
                "rule": {
                    "type": "string",
                    "description": "Rule name from gcp.dns.list_response_policy_rules",
                    "x-enum-from": "gcp.dns.list_response_policy_rules",
                },
            },
            "required": ["response_policy", "rule"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud KMS: key rings, keys, versions, encrypt, access ---
    {
        "capability_id": "gcp.kms.list_key_rings",
        "provider": "gcp",
        "description": "Show the key rings that group keys in a location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "filter": _filter("name:prod"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.get_key_ring",
        "provider": "gcp",
        "description": "Show a key ring's location and creation time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
            },
            "required": ["location", "key_ring"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.create_key_ring",
        "provider": "gcp",
        "description": "Create a key ring; key rings cannot be deleted",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "ID for the new key ring, e.g. prod",
                },
            },
            "required": ["location", "key_ring"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.list_crypto_keys",
        "provider": "gcp",
        "description": "List the keys in a key ring with their primary versions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "filter": _filter("purpose=ENCRYPT_DECRYPT"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "key_ring"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.get_crypto_key",
        "provider": "gcp",
        "description": "Get one key with its purpose, rotation and primary version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
            },
            "required": ["location", "key_ring", "crypto_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.create_crypto_key",
        "provider": "gcp",
        "description": "Create a key for encryption, signing or MAC in a key ring",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "ID for the new key, e.g. db-backups",
                },
                "purpose": {
                    "type": "string",
                    "description": "What the key is for; ENCRYPT_DECRYPT by default",
                    "enum": [
                        "ENCRYPT_DECRYPT",
                        "ASYMMETRIC_SIGN",
                        "ASYMMETRIC_DECRYPT",
                        "MAC",
                        "RAW_ENCRYPT_DECRYPT",
                    ],
                },
                "algorithm": {
                    "type": "string",
                    "description": "Version algorithm, e.g. GOOGLE_SYMMETRIC_ENCRYPTION or EC_SIGN_P256_SHA256",
                },
                "protection_level": {
                    "type": "string",
                    "description": "Where key material lives; SOFTWARE by default",
                    "enum": ["SOFTWARE", "HSM"],
                },
                "rotation_period_days": {
                    "type": "integer",
                    "description": "Create a new primary version this often, in days",
                    "minimum": 1,
                    "maximum": 36500,
                },
                "labels": _LABELS,
            },
            "required": ["location", "key_ring", "crypto_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.update_crypto_key",
        "provider": "gcp",
        "description": "Change a key's labels or automatic rotation period",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "rotation_period_days": {
                    "type": "integer",
                    "description": "Create a new primary version this often, in days",
                    "minimum": 1,
                    "maximum": 36500,
                },
                "labels": {
                    "type": "object",
                    "description": "Labels to set; replaces the current labels",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["location", "key_ring", "crypto_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.list_crypto_key_versions",
        "provider": "gcp",
        "description": "List the versions of a key and their states",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "filter": _filter("state=ENABLED"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "key_ring", "crypto_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.create_crypto_key_version",
        "provider": "gcp",
        "description": "Add a new version to a key; symmetric keys do not switch primary",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
            },
            "required": ["location", "key_ring", "crypto_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.set_primary_version",
        "provider": "gcp",
        "description": "Make a version the one used for new encryptions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.kms.list_crypto_key_versions, e.g. 3",
                    "x-enum-from": "gcp.kms.list_crypto_key_versions",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.enable_crypto_key_version",
        "provider": "gcp",
        "description": "Turn a disabled key version back on",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.kms.list_crypto_key_versions, e.g. 3",
                    "x-enum-from": "gcp.kms.list_crypto_key_versions",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.disable_crypto_key_version",
        "provider": "gcp",
        "description": "Stop a key version from being used until it is enabled",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.kms.list_crypto_key_versions, e.g. 3",
                    "x-enum-from": "gcp.kms.list_crypto_key_versions",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.destroy_crypto_key_version",
        "provider": "gcp",
        "description": "Schedule a key version's material for destruction",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.kms.list_crypto_key_versions, e.g. 3",
                    "x-enum-from": "gcp.kms.list_crypto_key_versions",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.restore_crypto_key_version",
        "provider": "gcp",
        "description": "Cancel a scheduled destruction of a key version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.kms.list_crypto_key_versions, e.g. 3",
                    "x-enum-from": "gcp.kms.list_crypto_key_versions",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.get_public_key",
        "provider": "gcp",
        "description": "Get the PEM public key of an asymmetric key version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "version": {
                    "type": "string",
                    "description": "Version number from gcp.kms.list_crypto_key_versions, e.g. 3",
                    "x-enum-from": "gcp.kms.list_crypto_key_versions",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.encrypt",
        "provider": "gcp",
        "description": "Encrypt text with a symmetric key and return base64 ciphertext",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "plaintext": {
                    "type": "string",
                    "description": "Text to encrypt, up to 64 KiB; sent as UTF-8",
                },
                "additional_authenticated_data": {
                    "type": "string",
                    "description": "Optional context that must be given again to decrypt",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "plaintext"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.get_crypto_key_iam_policy",
        "provider": "gcp",
        "description": "Show who may use or manage a Cloud KMS key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
            },
            "required": ["location", "key_ring", "crypto_key"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.kms.set_crypto_key_iam_policy",
        "provider": "gcp",
        "description": "Replace who may use or manage a Cloud KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "KMS location, e.g. global, europe or us-central1",
                },
                "key_ring": {
                    "type": "string",
                    "description": "Key ring ID from gcp.kms.list_key_rings",
                    "x-enum-from": "gcp.kms.list_key_rings",
                },
                "crypto_key": {
                    "type": "string",
                    "description": "Key ID from gcp.kms.list_crypto_keys",
                    "x-enum-from": "gcp.kms.list_crypto_keys",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.kms.get_crypto_key_iam_policy to avoid lost updates",
                },
            },
            "required": ["location", "key_ring", "crypto_key", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Tasks: queues and HTTP tasks ---
    {
        "capability_id": "gcp.tasks.list_queues",
        "provider": "gcp",
        "description": "Show task queues in a region with their rate limits and state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "filter": _filter("state: PAUSED"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.get_queue",
        "provider": "gcp",
        "description": "Get one queue with its rate limits and retry settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.create_queue",
        "provider": "gcp",
        "description": "Add a queue with rate and retry limits for dispatching tasks",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "ID for the new queue, e.g. emails",
                },
                "max_dispatches_per_second": {
                    "type": "number",
                    "description": "Most tasks started per second",
                    "exclusiveMinimum": 0,
                },
                "max_concurrent_dispatches": {
                    "type": "integer",
                    "description": "Most tasks running at once",
                    "minimum": 1,
                    "maximum": 5000,
                },
                "max_attempts": {
                    "type": "integer",
                    "description": "Attempts per task before giving up; -1 retries forever",
                    "minimum": -1,
                },
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.update_queue",
        "provider": "gcp",
        "description": "Change a queue's rate limits or retry settings",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
                "max_dispatches_per_second": {
                    "type": "number",
                    "description": "Most tasks started per second",
                    "exclusiveMinimum": 0,
                },
                "max_concurrent_dispatches": {
                    "type": "integer",
                    "description": "Most tasks running at once",
                    "minimum": 1,
                    "maximum": 5000,
                },
                "max_attempts": {
                    "type": "integer",
                    "description": "Attempts per task before giving up; -1 retries forever",
                    "minimum": -1,
                },
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.delete_queue",
        "provider": "gcp",
        "description": "Delete a queue and its tasks; the name is blocked for 3 days",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.pause_queue",
        "provider": "gcp",
        "description": "Stop a queue from dispatching tasks",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.resume_queue",
        "provider": "gcp",
        "description": "Resume dispatching from a paused or disabled queue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.purge_queue",
        "provider": "gcp",
        "description": "Delete every task in a queue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.list_tasks",
        "provider": "gcp",
        "description": "List tasks waiting or retrying in a queue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "queue"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.get_task",
        "provider": "gcp",
        "description": "Get one task with its target and attempt history",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
                "task": {
                    "type": "string",
                    "description": "Task ID from gcp.tasks.list_tasks",
                    "x-enum-from": "gcp.tasks.list_tasks",
                },
            },
            "required": ["location", "queue", "task"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.create_task",
        "provider": "gcp",
        "description": "Queue an HTTP request to run now or at a set time",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
                "url": {
                    "type": "string",
                    "description": "URL the task calls, e.g. https://api.example.com/jobs",
                },
                "http_method": {
                    "type": "string",
                    "description": "HTTP method; POST by default",
                    "enum": [
                        "POST",
                        "GET",
                        "HEAD",
                        "PUT",
                        "DELETE",
                        "PATCH",
                        "OPTIONS",
                    ],
                },
                "body": {"type": "string", "description": "Request body text"},
                "headers": {
                    "type": "object",
                    "description": "Extra HTTP headers to send",
                    "additionalProperties": {"type": "string"},
                },
                "oidc_service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to sign an OIDC token",
                },
                "schedule_time": {
                    "type": "string",
                    "description": "When to run, RFC 3339; now by default",
                },
                "task": {
                    "type": "string",
                    "description": "Task ID; a repeated ID is rejected, which makes retries safe",
                },
            },
            "required": ["location", "queue", "url"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.delete_task",
        "provider": "gcp",
        "description": "Delete a task before it runs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
                "task": {
                    "type": "string",
                    "description": "Task ID from gcp.tasks.list_tasks",
                    "x-enum-from": "gcp.tasks.list_tasks",
                },
            },
            "required": ["location", "queue", "task"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.tasks.run_task",
        "provider": "gcp",
        "description": "Dispatch a task immediately, ignoring its schedule and rate limits",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "queue": {
                    "type": "string",
                    "description": "Queue ID from gcp.tasks.list_queues",
                    "x-enum-from": "gcp.tasks.list_queues",
                },
                "task": {
                    "type": "string",
                    "description": "Task ID from gcp.tasks.list_tasks",
                    "x-enum-from": "gcp.tasks.list_tasks",
                },
            },
            "required": ["location", "queue", "task"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Workflows: definitions and executions ---
    {
        "capability_id": "gcp.workflows.list",
        "provider": "gcp",
        "description": "List Workflows definitions in a region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "filter": _filter("state=ACTIVE"),
                "page_size": _page_size(1000),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.get",
        "provider": "gcp",
        "description": "Get one workflow with its source definition",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "Workflow ID from gcp.workflows.list",
                    "x-enum-from": "gcp.workflows.list",
                },
            },
            "required": ["location", "workflow"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.create",
        "provider": "gcp",
        "description": "Deploy a new workflow from a YAML or JSON definition",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "ID for the new workflow, e.g. nightly-export",
                },
                "source_contents": {
                    "type": "string",
                    "description": "Workflow definition in YAML or JSON",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run as",
                },
                "labels": {
                    "type": "object",
                    "description": "Labels to set; replaces the current labels",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["location", "workflow", "source_contents"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.update",
        "provider": "gcp",
        "description": "Deploy a new revision of a workflow; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "Workflow ID from gcp.workflows.list",
                    "x-enum-from": "gcp.workflows.list",
                },
                "source_contents": {
                    "type": "string",
                    "description": "Workflow definition in YAML or JSON",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "service_account_email": {
                    "type": "string",
                    "description": "Service account from gcp.iam.list_service_accounts to run as",
                },
                "labels": {
                    "type": "object",
                    "description": "Labels to set; replaces the current labels",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["location", "workflow"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.delete",
        "provider": "gcp",
        "description": "Delete a workflow and cancel its running executions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "Workflow ID from gcp.workflows.list",
                    "x-enum-from": "gcp.workflows.list",
                },
            },
            "required": ["location", "workflow"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.list_executions",
        "provider": "gcp",
        "description": "List runs of a workflow, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "Workflow ID from gcp.workflows.list",
                    "x-enum-from": "gcp.workflows.list",
                },
                "filter": _filter('state="FAILED"'),
                "page_size": _page_size(100),
                "page_token": _PAGE_TOKEN,
            },
            "required": ["location", "workflow"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.get_execution",
        "provider": "gcp",
        "description": "Get one workflow run with its argument, result or error",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "Workflow ID from gcp.workflows.list",
                    "x-enum-from": "gcp.workflows.list",
                },
                "execution": {
                    "type": "string",
                    "description": "Execution ID from gcp.workflows.list_executions",
                    "x-enum-from": "gcp.workflows.list_executions",
                },
            },
            "required": ["location", "workflow", "execution"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.run",
        "provider": "gcp",
        "description": "Start a workflow run with an optional JSON argument",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "Workflow ID from gcp.workflows.list",
                    "x-enum-from": "gcp.workflows.list",
                },
                "argument": {
                    "type": "string",
                    "description": 'JSON text passed to the workflow, e.g. {"date": "2026-10-01"}',
                },
            },
            "required": ["location", "workflow"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.workflows.cancel_execution",
        "provider": "gcp",
        "description": "Stop a running workflow execution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "workflow": {
                    "type": "string",
                    "description": "Workflow ID from gcp.workflows.list",
                    "x-enum-from": "gcp.workflows.list",
                },
                "execution": {
                    "type": "string",
                    "description": "Execution ID from gcp.workflows.list_executions",
                    "x-enum-from": "gcp.workflows.list_executions",
                },
            },
            "required": ["location", "workflow", "execution"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Functions: access policies ---
    {
        "capability_id": "gcp.functions.get_iam_policy",
        "provider": "gcp",
        "description": "Show who may invoke or manage a Cloud Function",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": {
                    "type": "string",
                    "description": "Function name from gcp.functions.list",
                    "x-enum-from": "gcp.functions.list",
                },
            },
            "required": ["location", "name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.functions.set_iam_policy",
        "provider": "gcp",
        "description": "Replace who may invoke or manage a Cloud Function",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "name": {
                    "type": "string",
                    "description": "Function name from gcp.functions.list",
                    "x-enum-from": "gcp.functions.list",
                },
                "bindings": _IAM_BINDINGS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.functions.get_iam_policy to avoid lost updates",
                },
            },
            "required": ["location", "name", "bindings"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Artifact Registry: package and version lookups ---
    {
        "capability_id": "gcp.artifactregistry.get_package",
        "provider": "gcp",
        "description": "Show when a package was created and last updated",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
            },
            "required": ["location", "repository", "package"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.artifactregistry.get_version",
        "provider": "gcp",
        "description": "Show which tags point at a package version and when it was pushed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository ID from gcp.artifactregistry.list_repositories",
                    "x-enum-from": "gcp.artifactregistry.list_repositories",
                },
                "package": {
                    "type": "string",
                    "description": "Package name from gcp.artifactregistry.list_packages",
                    "x-enum-from": "gcp.artifactregistry.list_packages",
                },
                "version": {
                    "type": "string",
                    "description": "Version name from gcp.artifactregistry.list_versions, e.g. sha256:...",
                    "x-enum-from": "gcp.artifactregistry.list_versions",
                },
            },
            "required": ["location", "repository", "package", "version"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Compute Engine: network resource lookups ---
    {
        "capability_id": "gcp.compute.get_firewall",
        "provider": "gcp",
        "description": "Show a firewall rule's direction, priority, ports, ranges and target tags",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "firewall": {
                    "type": "string",
                    "description": "Firewall rule name from gcp.compute.list_firewalls",
                    "x-enum-from": "gcp.compute.list_firewalls",
                },
            },
            "required": ["firewall"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_network",
        "provider": "gcp",
        "description": "Show a VPC's subnet mode, routing mode, MTU and subnetworks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "network": {
                    **_NETWORK,
                    "description": "Network name from gcp.compute.list_networks",
                },
            },
            "required": ["network"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_subnetwork",
        "provider": "gcp",
        "description": "Show a subnet's IP range, gateway, network and private Google access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": _REGION,
                "subnetwork": {
                    "type": "string",
                    "description": "Subnetwork name from gcp.compute.list_subnetworks",
                    "x-enum-from": "gcp.compute.list_subnetworks",
                },
            },
            "required": ["region", "subnetwork"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.compute.get_address",
        "provider": "gcp",
        "description": "Show a reserved IP's address, type, status and what uses it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "region": {
                    **_REGION,
                    "description": "Region of the address; omit for a global address",
                },
                "address_name": {
                    "type": "string",
                    "description": "Address name from gcp.compute.list_addresses",
                    "x-enum-from": "gcp.compute.list_addresses",
                },
            },
            "required": ["address_name"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Logging: view and link lookup ---
    {
        "capability_id": "gcp.logging.get_log_view",
        "provider": "gcp",
        "description": "Show the filter that decides which logs in a bucket a view exposes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "view": {
                    "type": "string",
                    "description": "View ID from gcp.logging.list_log_views",
                    "x-enum-from": "gcp.logging.list_log_views",
                },
            },
            "required": ["log_bucket", "view"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    {
        "capability_id": "gcp.logging.get_link",
        "provider": "gcp",
        "description": "Show which BigQuery dataset a log bucket is linked to and its state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Location of the log bucket, e.g. global or us-central1; global by default",
                },
                "log_bucket": {
                    "type": "string",
                    "description": "Log bucket ID from gcp.logging.list_log_buckets, e.g. _Default",
                    "x-enum-from": "gcp.logging.list_log_buckets",
                },
                "link": {
                    "type": "string",
                    "description": "Link ID from gcp.logging.list_links",
                    "x-enum-from": "gcp.logging.list_links",
                },
            },
            "required": ["log_bucket", "link"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Cloud DNS: response policy lookup ---
    {
        "capability_id": "gcp.dns.get_response_policy",
        "provider": "gcp",
        "description": "Show which VPC networks a response policy applies to, with its labels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "response_policy": {
                    "type": "string",
                    "description": "Response policy name from gcp.dns.list_response_policies",
                    "x-enum-from": "gcp.dns.list_response_policies",
                },
            },
            "required": ["response_policy"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM_READONLY],
    },
    # --- Cloud Build: worker pool updates ---
    {
        "capability_id": "gcp.cloudbuild.update_worker_pool",
        "provider": "gcp",
        "description": "Change a private build pool's machine type, disk size or public egress",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": {
                    "type": "string",
                    "description": "Region of the resource, e.g. us-central1",
                },
                "worker_pool": {
                    "type": "string",
                    "description": "Worker pool ID from gcp.cloudbuild.list_worker_pools",
                    "x-enum-from": "gcp.cloudbuild.list_worker_pools",
                },
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the console",
                },
                "machine_type": {
                    "type": "string",
                    "description": "Machine type, e.g. e2-standard-4",
                },
                "disk_size_gb": {
                    "type": "integer",
                    "description": "Disk size per worker in GB",
                    "minimum": 100,
                    "maximum": 4000,
                },
                "no_external_ip": {
                    "type": "boolean",
                    "description": "True removes public IPs from workers; false gives them back",
                },
            },
            "required": ["location", "worker_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Run: worker pool writes ---
    {
        "capability_id": "gcp.run.create_worker_pool",
        "provider": "gcp",
        "description": "Run a container image as always-on background workers with no URL",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "worker_pool": {
                    "type": "string",
                    "description": "Name for the new worker pool",
                },
                **_RUN_WORKER_POOL_FIELDS,
            },
            "required": ["location", "worker_pool", "image"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.run.update_worker_pool",
        "provider": "gcp",
        "description": "Change a worker pool's image, settings or instance count; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "location": _LOCATION,
                "worker_pool": {
                    "type": "string",
                    "description": "Worker pool name from gcp.run.list_worker_pools",
                    "x-enum-from": "gcp.run.list_worker_pools",
                },
                **_RUN_WORKER_POOL_FIELDS,
            },
            "required": ["location", "worker_pool"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Cloud Monitoring: updates and metric type lookup ---
    {
        "capability_id": "gcp.monitoring.update_notification_channel",
        "provider": "gcp",
        "description": "Rename, pause or retarget an alert channel; only given fields change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "channel": {
                    "type": "string",
                    "description": "Channel name from gcp.monitoring.list_notification_channels",
                    "x-enum-from": "gcp.monitoring.list_notification_channels",
                },
                "display_name": {"type": "string", "description": "New name"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Send alerts to this channel; false pauses it",
                },
                "labels": {
                    "type": "object",
                    "description": "Type settings that replace the current ones, e.g. email_address",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["channel"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.update_uptime_check",
        "provider": "gcp",
        "description": "Rename an uptime probe or change its timeout, body match or regions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "check": {
                    "type": "string",
                    "description": "Uptime check name from gcp.monitoring.list_uptime_checks",
                    "x-enum-from": "gcp.monitoring.list_uptime_checks",
                },
                "display_name": {"type": "string", "description": "New name"},
                "timeout_seconds": {
                    "type": "integer",
                    "description": "Probe timeout in seconds",
                    "minimum": 1,
                    "maximum": 60,
                },
                "content_match": {
                    "type": "string",
                    "description": "Text the response body must contain; empty removes the match",
                },
                "regions": {
                    "type": "array",
                    "description": "Probe regions, e.g. USA, EUROPE; empty means all regions",
                    "items": {"type": "string"},
                },
            },
            "required": ["check"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.update_dashboard",
        "provider": "gcp",
        "description": "Rename a dashboard or replace its layout of charts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "dashboard": {
                    "type": "string",
                    "description": "Dashboard name from gcp.monitoring.list_dashboards",
                    "x-enum-from": "gcp.monitoring.list_dashboards",
                },
                "display_name": {"type": "string", "description": "New name"},
                "layout_type": {
                    "type": "string",
                    "description": "Layout style; give it together with layout",
                    "enum": ["mosaicLayout", "gridLayout", "rowLayout", "columnLayout"],
                },
                "layout": {
                    "type": "object",
                    "description": "New layout body for layout_type; replaces every chart",
                },
                "labels": _LABELS,
                "etag": {
                    "type": "string",
                    "description": "etag from gcp.monitoring.get_dashboard to avoid lost updates",
                },
            },
            "required": ["dashboard"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    {
        "capability_id": "gcp.monitoring.get_metric_descriptor",
        "provider": "gcp",
        "description": "Show a metric type's kind, value type, unit and label keys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _PROJECT,
                "type": {
                    "type": "string",
                    "description": "Metric type from gcp.monitoring.list_metric_descriptors",
                },
            },
            "required": ["type"],
        },
        "required_scopes": [SCOPE_CLOUD_PLATFORM],
    },
    # --- Tokeninfo (verify probe, exposed as a capability) ---
    {
        "capability_id": "gcp.tokeninfo",
        "provider": "gcp",
        "description": "Return scopes + expiry for the access token (verify probe)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
]

_SCOPE_OPTIONS = CAPABILITIES[0]["scope_options"]
for _cap in CAPABILITIES:
    for _option in _SCOPE_OPTIONS:
        if (
            _option["scope"] in _cap["required_scopes"]
            and _cap["capability_id"] not in _option["capabilities"]
        ):
            _option["capabilities"].append(_cap["capability_id"])
