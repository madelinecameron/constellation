"""Pinecone capability declarations.

Pinecone uses a project-scoped API key. Keys carry a role rather than OAuth
scopes: ProjectEditor/ProjectViewer cover the whole project,
ControlPlaneEditor/ControlPlaneViewer cover indexes, collections, backups,
assistants and workspaces, and DataPlaneEditor/DataPlaneViewer cover
vectors, records, documents, namespaces, imports, assistant files and chat,
and Nexus data. Viewer roles only allow the read capabilities; destructive
ones need an Editor role. The key's role cannot be read through the API, so
``required_scopes`` stays empty and a key missing the role fails at call time
with INVALID_TOKEN. Capability-level deny is the permissioning lever here.
Destructive capabilities (create/delete/upsert/update) are flagged with
``destructive: True`` so the operator UI can surface them.
"""

_INDEX_NAME = {
    "type": "string",
    "description": "Target index. Must already exist in the project.",
    "x-enum-from": "pinecone.list_indexes",
    "x-enum-value-path": "$.indexes[*].name",
    "x-enum-label-path": "$.indexes[*].name",
}

_NAMESPACE_VECTORS = {
    "type": "string",
    "default": "",
    "description": "Vector-API namespace. Defaults to '' (the unnamed namespace).",
}

_NAMESPACE_RECORDS = {
    "type": "string",
    "default": "__default__",
    "description": "Records-API namespace. Defaults to __default__.",
}


_METRIC = {
    "type": "string",
    "enum": ["cosine", "euclidean", "dotproduct"],
    "default": "cosine",
    "description": "Distance metric for similarity scoring.",
}

_CLOUD = {
    "type": "string",
    "enum": ["aws", "gcp", "azure"],
    "description": "Cloud provider for the serverless deployment.",
}

_DELETION_PROTECTION = {
    "type": "string",
    "enum": ["enabled", "disabled"],
    "default": "disabled",
    "description": "When enabled, delete_index returns 412 until disabled.",
}

_TAGS = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Free-form string tags attached to the resource.",
}

_SPARSE_VALUES = {
    "type": "object",
    "description": "Sparse vector with parallel indices and values arrays.",
    "properties": {
        "indices": {"type": "array", "items": {"type": "integer"}},
        "values": {"type": "array", "items": {"type": "number"}},
    },
}

_EMBED_MODEL = {
    "type": "string",
    "enum": [
        "multilingual-e5-large",
        "llama-text-embed-v2",
        "pinecone-sparse-english-v0",
    ],
    "description": "Pinecone Inference embedding model id.",
}

_RERANK_MODEL = {
    "type": "string",
    "enum": [
        "bge-reranker-v2-m3",
        "pinecone-rerank-v0",
        "cohere-rerank-3.5",
    ],
    "description": "Pinecone Inference reranking model id.",
}

_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Max results per page.",
}

_PAGINATION_TOKEN = {
    "type": "string",
    "description": "Continuation token from the pagination field of a prior call.",
}

_BACKUP_ID = {
    "type": "string",
    "description": "Backup id from list_backups or list_index_backups.",
    "x-enum-from": "pinecone.list_backups",
    "x-enum-value-path": "$.data[*].backup_id",
    "x-enum-label-path": "$.data[*].backup_id",
}

_SCHEDULE_ID = {
    "type": "string",
    "description": "Backup schedule id from list_backup_schedules.",
}

_EXPIRE_AFTER_DAYS = {
    "type": "integer",
    "minimum": 1,
    "description": "Days to keep each backup the schedule creates.",
}

_SCHEDULE_FREQUENCY = {
    "type": "string",
    "enum": ["daily", "weekly", "monthly"],
    "description": "How often the scheduled backup runs.",
}

_DOCS_NAMESPACE = {
    "type": "string",
    "default": "__default__",
    "description": "Namespace holding the documents. Defaults to __default__.",
}

_METADATA_FILTER = {
    "type": "object",
    "description": 'Metadata filter, e.g. {"genre":{"$eq":"drama"}}.',
}

_ALIAS_NAME = {
    "type": "string",
    "description": "Alias name from list_namespace_aliases.",
    "x-enum-from": "pinecone.list_namespace_aliases",
    "x-enum-from-args": {"index_name": "$param:index_name"},
    "x-enum-depends-on": ["index_name"],
    "x-enum-value-path": "$.namespace_aliases[*].name",
    "x-enum-label-path": "$.namespace_aliases[*].name",
}

_ASSISTANT_NAME = {
    "type": "string",
    "description": "Assistant name from list_assistants.",
    "x-enum-from": "pinecone.list_assistants",
    "x-enum-value-path": "$.assistants[*].name",
    "x-enum-label-path": "$.assistants[*].name",
}

_ASSISTANT_FILE_ID = {
    "type": "string",
    "description": "File id from list_assistant_files.",
    "x-enum-from": "pinecone.list_assistant_files",
    "x-enum-from-args": {"assistant_name": "$param:assistant_name"},
    "x-enum-depends-on": ["assistant_name"],
    "x-enum-value-path": "$.files[*].id",
    "x-enum-label-path": "$.files[*].name",
}

_UPLOAD_FILE_NAME = {
    "type": "string",
    "description": "File name with extension, e.g. report.pdf. Sets the file type.",
}

_UPLOAD_CONTENT = {
    "type": "string",
    "description": "File content. UTF-8 text unless content_encoding is base64.",
}

_UPLOAD_ENCODING = {
    "type": "string",
    "enum": ["utf8", "base64"],
    "default": "utf8",
    "description": "How content is encoded. Use base64 for binary files.",
}

_ASSISTANT_UPLOAD = {
    "file_name": _UPLOAD_FILE_NAME,
    "content": _UPLOAD_CONTENT,
    "content_encoding": _UPLOAD_ENCODING,
    "metadata": {
        "type": "object",
        "description": "File metadata for filtering lists and chat. Max 16 KB.",
    },
    "multimodal": {
        "type": "boolean",
        "description": "Process images and charts in a PDF. PDFs only.",
    },
}

_ASSISTANT_METADATA = {
    "type": "object",
    "description": "Free-form JSON metadata stored on the assistant.",
}

_ASSISTANT_INSTRUCTIONS = {
    "type": "string",
    "maxLength": 16384,
    "description": "Guidance applied to every response the assistant generates.",
}

_MESSAGES = {
    "type": "array",
    "minItems": 1,
    "description": "Conversation so far, oldest first.",
    "items": {
        "type": "object",
        "required": ["role", "content"],
        "properties": {
            "role": {
                "type": "string",
                "enum": ["user", "assistant", "system"],
                "description": "Author of the message.",
            },
            "content": {"type": "string", "description": "Message text."},
        },
    },
}

_TEMPERATURE = {
    "type": "number",
    "minimum": 0,
    "maximum": 2,
    "description": "Sampling temperature. Lower values are more deterministic.",
}

_ASSISTANT_FILTER = {
    "type": "object",
    "description": "Metadata filter limiting which files the assistant retrieves from.",
}


CAPABILITIES = [
    # ---- indexes (control plane) ------------------------------------------
    {
        "capability_id": "pinecone.list_indexes",
        "provider": "pinecone",
        "description": "List indexes in the project.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_index",
        "provider": "pinecone",
        "description": "Get one index including its data-plane host.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {"index_name": _INDEX_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_index",
        "provider": "pinecone",
        "description": "Create a serverless or pod-based index.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "spec"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Lowercase letters, digits, and hyphens.",
                },
                "dimension": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20000,
                    "description": "Vector dimension. Required unless using integrated embedding.",
                },
                "metric": _METRIC,
                "vector_type": {
                    "type": "string",
                    "enum": ["dense", "sparse"],
                    "default": "dense",
                    "description": "Dense or sparse vector storage.",
                },
                "deletion_protection": _DELETION_PROTECTION,
                "tags": _TAGS,
                "spec": {
                    "type": "object",
                    "description": "One of serverless or pod deployment spec.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_index_for_model",
        "provider": "pinecone",
        "description": "Create a serverless index with built-in embeddings (no manual dimension).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "cloud", "region", "embed"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Lowercase letters, digits, and hyphens.",
                },
                "cloud": _CLOUD,
                "region": {
                    "type": "string",
                    "description": "Region within the chosen cloud (e.g. us-east-1).",
                },
                "deletion_protection": _DELETION_PROTECTION,
                "tags": _TAGS,
                "embed": {
                    "type": "object",
                    "required": ["model", "field_map"],
                    "description": "Embedding model plus field mapping.",
                    "properties": {
                        "model": _EMBED_MODEL,
                        "field_map": {
                            "type": "object",
                            "additionalProperties": {"type": "string"},
                            "description": 'Maps model inputs to record fields (e.g. {"text":"chunk_text"}).',
                        },
                        "metric": {
                            "type": "string",
                            "enum": ["cosine", "euclidean", "dotproduct"],
                            "description": "Optional override of the default metric.",
                        },
                        "read_parameters": {"type": "object"},
                        "write_parameters": {"type": "object"},
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.configure_index",
        "provider": "pinecone",
        "description": "Patch an index (resize pods, toggle deletion protection, edit tags).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "deletion_protection": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Toggle deletion protection on the index.",
                },
                "tags": _TAGS,
                "spec": {
                    "type": "object",
                    "description": "Pod-only spec update (e.g. {pod: {pod_type, replicas}}).",
                },
                "embed": {
                    "type": "object",
                    "description": "Integrated embedding config to add: model, field_map, parameters.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_index",
        "provider": "pinecone",
        "description": "Delete an index. Refused when deletion_protection is enabled.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
            },
        },
        "required_scopes": [],
    },
    # ---- collections (control plane) --------------------------------------
    {
        "capability_id": "pinecone.list_collections",
        "provider": "pinecone",
        "description": "List collections (pod-index snapshots).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_collection",
        "provider": "pinecone",
        "description": "Snapshot a pod-based index into a collection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "source"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name for the new collection.",
                },
                "source": {
                    "type": "string",
                    "description": "Source index to snapshot.",
                    "x-enum-from": "pinecone.list_indexes",
                    "x-enum-value-path": "$.indexes[*].name",
                    "x-enum-label-path": "$.indexes[*].name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_collection",
        "provider": "pinecone",
        "description": "Delete a collection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["collection_name"],
            "properties": {
                "collection_name": {
                    "type": "string",
                    "description": "Collection to delete.",
                    "x-enum-from": "pinecone.list_collections",
                    "x-enum-value-path": "$.collections[*].name",
                    "x-enum-label-path": "$.collections[*].name",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- data plane -------------------------------------------------------
    {
        "capability_id": "pinecone.describe_index_stats",
        "provider": "pinecone",
        "description": "Stats for an index: vector count, fullness, per-namespace counts.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "filter": {
                    "type": "object",
                    "description": "Metadata filter to narrow namespace stats.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.upsert_vectors",
        "provider": "pinecone",
        "description": "Insert or update vectors in a namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "vectors"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_VECTORS,
                "vectors": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "description": "Vectors to upsert (each must have an id).",
                    "items": {
                        "type": "object",
                        "required": ["id"],
                        "properties": {
                            "id": {"type": "string"},
                            "values": {
                                "type": "array",
                                "items": {"type": "number"},
                                "description": "Dense vector values.",
                            },
                            "sparse_values": _SPARSE_VALUES,
                            "metadata": {"type": "object"},
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.upsert_records",
        "provider": "pinecone",
        "description": "Upsert records to an integrated-embedding index (server-side embed).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "records"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_RECORDS,
                "records": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Each record needs _id plus the field named in the index field_map.",
                    "items": {
                        "type": "object",
                        "required": ["_id"],
                        "properties": {"_id": {"type": "string"}},
                        "additionalProperties": True,
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.query_vectors",
        "provider": "pinecone",
        "description": "Approximate nearest-neighbor query by vector or by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "top_k"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_VECTORS,
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 10,
                    "description": "Number of matches to return.",
                },
                "vector": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "Dense query vector.",
                },
                "sparse_vector": _SPARSE_VALUES,
                "id": {
                    "type": "string",
                    "description": "Alternative: query by an existing vector id.",
                },
                "filter": {
                    "type": "object",
                    "description": 'Metadata filter, e.g. {"genre":{"$in":["action"]}}.',
                },
                "include_metadata": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include metadata on each match.",
                },
                "include_values": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include raw vector values on each match.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.search_records",
        "provider": "pinecone",
        "description": "Semantic search against an integrated-embedding index.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "query"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_RECORDS,
                "query": {
                    "type": "object",
                    "description": "Query payload: inputs, id, vector, filter, top_k.",
                    "properties": {
                        "top_k": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 100,
                            "default": 10,
                        },
                        "inputs": {
                            "type": "object",
                            "description": 'Field-to-value, e.g. {"text":"hello"}.',
                        },
                        "id": {"type": "string"},
                        "filter": {"type": "object"},
                        "vector": {"type": "object"},
                    },
                },
                "rerank": {
                    "type": "object",
                    "description": "Optional reranker config applied to hits.",
                    "properties": {
                        "model": _RERANK_MODEL,
                        "top_n": {"type": "integer"},
                        "rank_fields": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Record fields to return on each hit.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.fetch_vectors",
        "provider": "pinecone",
        "description": "Fetch vectors by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "ids"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_VECTORS,
                "ids": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "items": {"type": "string"},
                    "description": "Vector ids to fetch.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.update_vector",
        "provider": "pinecone",
        "description": (
            "Update one vector's values or metadata, or set metadata on every "
            "vector matching a filter."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_VECTORS,
                "id": {
                    "type": "string",
                    "description": "Id of the vector to update. Give this or filter, not both.",
                },
                "filter": {
                    "type": "object",
                    "description": "Metadata filter selecting vectors whose metadata to set.",
                },
                "dry_run": {
                    "type": "boolean",
                    "default": False,
                    "description": "Only count the vectors the filter matches. Needs filter.",
                },
                "values": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "Replacement dense vector values.",
                },
                "sparse_values": _SPARSE_VALUES,
                "set_metadata": {
                    "type": "object",
                    "description": "Metadata fields to set or replace.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_vectors",
        "provider": "pinecone",
        "description": "Delete vectors by id list, metadata filter, or all in a namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_VECTORS,
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Specific vector ids to delete.",
                },
                "filter": {
                    "type": "object",
                    "description": "Metadata predicate (pod indexes only).",
                },
                "delete_all": {
                    "type": "boolean",
                    "default": False,
                    "description": "Delete every vector in the namespace.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_vector_ids",
        "provider": "pinecone",
        "description": "Page through vector ids by prefix (serverless only).",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_VECTORS,
                "prefix": {
                    "type": "string",
                    "description": "Only return ids starting with this prefix.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                    "description": "Max ids per page.",
                },
                "pagination_token": {
                    "type": "string",
                    "description": "Continuation token from a prior call.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_namespaces",
        "provider": "pinecone",
        "description": "List namespaces inside an index.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                    "description": "Max namespaces per page.",
                },
                "pagination_token": {
                    "type": "string",
                    "description": "Continuation token from a prior call.",
                },
                "prefix": {
                    "type": "string",
                    "description": "Only return namespaces whose name starts with this prefix.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_namespace",
        "provider": "pinecone",
        "description": "Delete a namespace and every vector inside it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "namespace"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": {
                    "type": "string",
                    "description": "Namespace to delete.",
                    "x-enum-from": "pinecone.list_namespaces",
                    "x-enum-from-args": {"index_name": "$param:index_name"},
                    "x-enum-depends-on": ["index_name"],
                    "x-enum-value-path": "$.namespaces[*].name",
                    "x-enum-label-path": "$.namespaces[*].name",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- inference (control plane) ---------------------------------------
    {
        "capability_id": "pinecone.embed",
        "provider": "pinecone",
        "description": "Generate embeddings via Pinecone Inference (no index required).",
        "parameter_schema": {
            "type": "object",
            "required": ["model", "inputs"],
            "properties": {
                "model": _EMBED_MODEL,
                "inputs": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 96,
                    "items": {
                        "type": "object",
                        "properties": {"text": {"type": "string"}},
                    },
                    "description": 'Items to embed, e.g. [{"text":"hello"}].',
                },
                "parameters": {
                    "type": "object",
                    "description": "Optional model parameters (input_type, truncate, dimension).",
                    "properties": {
                        "input_type": {
                            "type": "string",
                            "enum": ["query", "passage"],
                        },
                        "truncate": {
                            "type": "string",
                            "enum": ["NONE", "END", "START"],
                        },
                        "dimension": {"type": "integer"},
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.rerank",
        "provider": "pinecone",
        "description": "Rerank documents against a query via Pinecone Inference.",
        "parameter_schema": {
            "type": "object",
            "required": ["model", "query", "documents"],
            "properties": {
                "model": _RERANK_MODEL,
                "query": {
                    "type": "string",
                    "description": "Query text to rank documents against.",
                },
                "documents": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {"type": "object"},
                    "description": "Documents to rerank.",
                },
                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Return only the top N results.",
                },
                "return_documents": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include the document object in each result.",
                },
                "rank_fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Document fields to use when scoring.",
                },
                "parameters": {
                    "type": "object",
                    "description": "Provider-specific rerank parameters.",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- collections (describe) -------------------------------------------
    {
        "capability_id": "pinecone.describe_collection",
        "provider": "pinecone",
        "description": "Get one collection with its size, status, and vector count.",
        "parameter_schema": {
            "type": "object",
            "required": ["collection_name"],
            "properties": {
                "collection_name": {
                    "type": "string",
                    "description": "Collection name from list_collections.",
                    "x-enum-from": "pinecone.list_collections",
                    "x-enum-value-path": "$.collections[*].name",
                    "x-enum-label-path": "$.collections[*].name",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- backups and restore ----------------------------------------------
    {
        "capability_id": "pinecone.list_backups",
        "provider": "pinecone",
        "description": "List every backup in the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT, "pagination_token": _PAGINATION_TOKEN},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_index_backups",
        "provider": "pinecone",
        "description": "List backups taken from one index.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "include_deleted": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also include backups of deleted indexes with this name.",
                },
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_backup",
        "provider": "pinecone",
        "description": "Back up a serverless index.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "name": {
                    "type": "string",
                    "maxLength": 45,
                    "description": "Optional name for the backup.",
                },
                "description": {
                    "type": "string",
                    "description": "Optional note describing the backup.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_backup",
        "provider": "pinecone",
        "description": "Get one backup including status, record count, and size.",
        "parameter_schema": {
            "type": "object",
            "required": ["backup_id"],
            "properties": {"backup_id": _BACKUP_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_backup",
        "provider": "pinecone",
        "description": "Delete a backup permanently.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["backup_id"],
            "properties": {"backup_id": _BACKUP_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_index_from_backup",
        "provider": "pinecone",
        "description": "Restore a backup into a new serverless index.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["backup_id", "name"],
            "properties": {
                "backup_id": _BACKUP_ID,
                "name": {
                    "type": "string",
                    "maxLength": 45,
                    "description": "Name for the new index. Lowercase letters, digits, hyphens.",
                },
                "tags": _TAGS,
                "deletion_protection": _DELETION_PROTECTION,
                "read_capacity": {
                    "type": "object",
                    "description": 'Read capacity, e.g. {"mode":"OnDemand"} or a Dedicated config.',
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_restore_jobs",
        "provider": "pinecone",
        "description": "List restore jobs in the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT, "pagination_token": _PAGINATION_TOKEN},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_restore_job",
        "provider": "pinecone",
        "description": "Get one restore job including progress and target index.",
        "parameter_schema": {
            "type": "object",
            "required": ["job_id"],
            "properties": {
                "job_id": {
                    "type": "string",
                    "description": "Restore job id from list_restore_jobs.",
                    "x-enum-from": "pinecone.list_restore_jobs",
                    "x-enum-value-path": "$.data[*].restore_job_id",
                    "x-enum-label-path": "$.data[*].target_index_name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_backup_schedules",
        "provider": "pinecone",
        "description": "List automatic backup schedules on an index.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_backup_schedule",
        "provider": "pinecone",
        "description": "Create a time-based automatic backup schedule on an index.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "name", "frequency", "expire_after_days"],
            "properties": {
                "index_name": _INDEX_NAME,
                "name": {
                    "type": "string",
                    "description": "Name for the schedule.",
                },
                "frequency": _SCHEDULE_FREQUENCY,
                "expire_after_days": _EXPIRE_AFTER_DAYS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_backup_schedule",
        "provider": "pinecone",
        "description": "Get one backup schedule including its next run time.",
        "parameter_schema": {
            "type": "object",
            "required": ["schedule_id"],
            "properties": {"schedule_id": _SCHEDULE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.update_backup_schedule",
        "provider": "pinecone",
        "description": "Change a backup schedule's frequency, retention, or enabled state.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["schedule_id"],
            "properties": {
                "schedule_id": _SCHEDULE_ID,
                "frequency": _SCHEDULE_FREQUENCY,
                "expire_after_days": _EXPIRE_AFTER_DAYS,
                "enabled": {
                    "type": "boolean",
                    "description": "Pause (false) or resume (true) the schedule.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_backup_schedule",
        "provider": "pinecone",
        "description": "Delete a backup schedule. Existing backups are kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["schedule_id"],
            "properties": {"schedule_id": _SCHEDULE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_backup_schedule_history",
        "provider": "pinecone",
        "description": "List past runs of a backup schedule.",
        "parameter_schema": {
            "type": "object",
            "required": ["schedule_id"],
            "properties": {
                "schedule_id": _SCHEDULE_ID,
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    # ---- data plane: metadata fetch and namespaces -------------------------
    {
        "capability_id": "pinecone.fetch_vectors_by_metadata",
        "provider": "pinecone",
        "description": "Fetch vectors whose metadata matches a filter (serverless only).",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "filter"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _NAMESPACE_VECTORS,
                "filter": _METADATA_FILTER,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 100,
                    "description": "Max vectors per page.",
                },
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_namespace",
        "provider": "pinecone",
        "description": "Create an empty namespace, optionally with a metadata index schema.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "name": {
                    "type": "string",
                    "maxLength": 512,
                    "description": "Name for the new namespace.",
                },
                "schema": {
                    "type": "object",
                    "description": 'Metadata fields to index, e.g. {"fields":{"genre":{"filterable":true}}}.',
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_namespace",
        "provider": "pinecone",
        "description": "Get one namespace with its record count and indexed fields.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "namespace"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": {
                    "type": "string",
                    "description": "Namespace name from list_namespaces.",
                    "x-enum-from": "pinecone.list_namespaces",
                    "x-enum-from-args": {"index_name": "$param:index_name"},
                    "x-enum-depends-on": ["index_name"],
                    "x-enum-value-path": "$.namespaces[*].name",
                    "x-enum-label-path": "$.namespaces[*].name",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- data plane: namespace aliases ------------------------------------
    {
        "capability_id": "pinecone.list_namespace_aliases",
        "provider": "pinecone",
        "description": "List namespace aliases in an index.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "prefix": {
                    "type": "string",
                    "description": "Only return aliases whose name starts with this prefix.",
                },
                "target_namespace": {
                    "type": "string",
                    "description": "Only return aliases pointing at this namespace.",
                },
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_namespace_alias",
        "provider": "pinecone",
        "description": "Create an alias that resolves to an existing namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "name", "target_namespace"],
            "properties": {
                "index_name": _INDEX_NAME,
                "name": {
                    "type": "string",
                    "maxLength": 512,
                    "description": "Alias name. Printable ASCII without spaces or slashes.",
                },
                "target_namespace": {
                    "type": "string",
                    "description": "Existing namespace from list_namespaces the alias points at.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_namespace_alias",
        "provider": "pinecone",
        "description": "Get one namespace alias and the namespace it points at.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "alias_name"],
            "properties": {"index_name": _INDEX_NAME, "alias_name": _ALIAS_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.repoint_namespace_alias",
        "provider": "pinecone",
        "description": "Point an existing alias at a different namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "alias_name", "target_namespace"],
            "properties": {
                "index_name": _INDEX_NAME,
                "alias_name": _ALIAS_NAME,
                "target_namespace": {
                    "type": "string",
                    "description": "Existing namespace from list_namespaces to point at.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_namespace_alias",
        "provider": "pinecone",
        "description": "Delete a namespace alias. The target namespace is kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "alias_name"],
            "properties": {"index_name": _INDEX_NAME, "alias_name": _ALIAS_NAME},
        },
        "required_scopes": [],
    },
    # ---- data plane: documents --------------------------------------------
    {
        "capability_id": "pinecone.upsert_documents",
        "provider": "pinecone",
        "description": "Insert or replace documents in a schema-based index.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "documents"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _DOCS_NAMESPACE,
                "documents": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "description": "Documents with an _id plus fields from the index schema.",
                    "items": {
                        "type": "object",
                        "required": ["_id"],
                        "properties": {"_id": {"type": "string"}},
                        "additionalProperties": True,
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.search_documents",
        "provider": "pinecone",
        "description": "Rank documents by text, dense, or sparse scoring clauses.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "score_by", "top_k"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _DOCS_NAMESPACE,
                "score_by": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "object"},
                    "description": 'Scoring clauses, e.g. [{"type":"text","field":"body","query":"hi"}].',
                },
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Number of documents to return.",
                },
                "include_fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": 'Fields to return on each match. Use ["*"] for all.',
                },
                "filter": _METADATA_FILTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.fetch_documents",
        "provider": "pinecone",
        "description": "Fetch documents by id or by metadata filter.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _DOCS_NAMESPACE,
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Document ids to fetch. Use instead of filter.",
                },
                "filter": _METADATA_FILTER,
                "include_fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Fields to return. Omit for all fields.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Max documents per page when fetching by filter.",
                },
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.update_documents",
        "provider": "pinecone",
        "description": "Patch documents by id, or set and remove fields on filter matches.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _DOCS_NAMESPACE,
                "documents": {
                    "type": "array",
                    "maxItems": 1000,
                    "description": "Partial documents with _id and fields to change. Not with filter.",
                    "items": {
                        "type": "object",
                        "required": ["_id"],
                        "properties": {"_id": {"type": "string"}},
                        "additionalProperties": True,
                    },
                },
                "filter": {
                    **_METADATA_FILTER,
                    "description": "Metadata filter. Not with documents; needs set_fields or remove_fields.",
                },
                "set_fields": {
                    "type": "object",
                    "description": "Metadata fields to set on every filter match.",
                },
                "remove_fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Metadata field names to remove from every filter match.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_documents",
        "provider": "pinecone",
        "description": "Delete documents by id, metadata filter, or all in a namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _DOCS_NAMESPACE,
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Document ids to delete.",
                },
                "filter": _METADATA_FILTER,
                "delete_all": {
                    "type": "boolean",
                    "default": False,
                    "description": "Delete every document in the namespace.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_documents",
        "provider": "pinecone",
        "description": "Page through document ids in a namespace by prefix.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "namespace": _DOCS_NAMESPACE,
                "prefix": {
                    "type": "string",
                    "description": "Only return ids starting with this prefix.",
                },
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    # ---- data plane: bulk imports -----------------------------------------
    {
        "capability_id": "pinecone.start_import",
        "provider": "pinecone",
        "description": "Start a bulk import of Parquet files from object storage.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "uri"],
            "properties": {
                "index_name": _INDEX_NAME,
                "uri": {
                    "type": "string",
                    "description": "Bucket and directory URI, e.g. s3://bucket/path/.",
                },
                "integration_id": {
                    "type": "string",
                    "description": "Storage integration id from the Pinecone console, if private.",
                },
                "error_mode": {
                    "type": "string",
                    "enum": ["abort", "continue"],
                    "default": "continue",
                    "description": "Whether to stop or skip records when errors occur.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_imports",
        "provider": "pinecone",
        "description": "List recent bulk imports into an index.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name"],
            "properties": {
                "index_name": _INDEX_NAME,
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_import",
        "provider": "pinecone",
        "description": "Get one bulk import including status and records imported.",
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "import_id"],
            "properties": {
                "index_name": _INDEX_NAME,
                "import_id": {
                    "type": "string",
                    "description": "Import id from list_imports.",
                    "x-enum-from": "pinecone.list_imports",
                    "x-enum-from-args": {"index_name": "$param:index_name"},
                    "x-enum-depends-on": ["index_name"],
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].uri",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.cancel_import",
        "provider": "pinecone",
        "description": "Cancel a bulk import that has not finished.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_name", "import_id"],
            "properties": {
                "index_name": _INDEX_NAME,
                "import_id": {
                    "type": "string",
                    "description": "Import id from list_imports.",
                    "x-enum-from": "pinecone.list_imports",
                    "x-enum-from-args": {"index_name": "$param:index_name"},
                    "x-enum-depends-on": ["index_name"],
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].uri",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- inference: models ------------------------------------------------
    {
        "capability_id": "pinecone.list_models",
        "provider": "pinecone",
        "description": "List embedding and reranking models hosted by Pinecone Inference.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["embed", "rerank"],
                    "description": "Only return models of this type.",
                },
                "vector_type": {
                    "type": "string",
                    "enum": ["dense", "sparse"],
                    "description": "Only return embedding models of this vector type.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_model",
        "provider": "pinecone",
        "description": "Get one hosted model with its dimensions, limits, and parameters.",
        "parameter_schema": {
            "type": "object",
            "required": ["model_name"],
            "properties": {
                "model_name": {
                    "type": "string",
                    "description": "Model id from list_models.",
                    "x-enum-from": "pinecone.list_models",
                    "x-enum-value-path": "$.models[*].model",
                    "x-enum-label-path": "$.models[*].model",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- assistants --------------------------------------------------------
    {
        "capability_id": "pinecone.list_assistants",
        "provider": "pinecone",
        "description": "List Pinecone Assistants in the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT, "pagination_token": _PAGINATION_TOKEN},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_assistant",
        "provider": "pinecone",
        "description": "Create a Pinecone Assistant.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {
                    "type": "string",
                    "maxLength": 63,
                    "description": "Lowercase letters, digits, and hyphens.",
                },
                "instructions": _ASSISTANT_INSTRUCTIONS,
                "metadata": _ASSISTANT_METADATA,
                "region": {
                    "type": "string",
                    "enum": ["us", "eu"],
                    "default": "us",
                    "description": "Region to deploy the assistant in.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_assistant",
        "provider": "pinecone",
        "description": "Get one assistant including status and data-plane host.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name"],
            "properties": {"assistant_name": _ASSISTANT_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.update_assistant",
        "provider": "pinecone",
        "description": "Change an assistant's instructions or metadata.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "instructions": _ASSISTANT_INSTRUCTIONS,
                "metadata": _ASSISTANT_METADATA,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_assistant",
        "provider": "pinecone",
        "description": "Delete an assistant and all of its files.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name"],
            "properties": {"assistant_name": _ASSISTANT_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_assistant_files",
        "provider": "pinecone",
        "description": "List files uploaded to an assistant.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "filter": {
                    "type": "object",
                    "description": 'File metadata filter, e.g. {"genre":{"$eq":"report"}}.',
                },
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_assistant_file",
        "provider": "pinecone",
        "description": "Get one assistant file including processing status.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name", "file_id"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "file_id": _ASSISTANT_FILE_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_assistant_file",
        "provider": "pinecone",
        "description": "Delete a file from an assistant. Returns the async operation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name", "file_id"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "file_id": _ASSISTANT_FILE_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.upload_assistant_file",
        "provider": "pinecone",
        "description": "Upload a file to an assistant. Returns the async operation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name", "file_name", "content"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                **_ASSISTANT_UPLOAD,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.upsert_assistant_file",
        "provider": "pinecone",
        "description": "Create or replace an assistant file under a chosen id.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name", "file_id", "file_name", "content"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "file_id": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "pattern": "^[A-Za-z0-9_-]+$",
                    "description": "File id to create or replace. Letters, digits, - and _.",
                },
                **_ASSISTANT_UPLOAD,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.list_assistant_operations",
        "provider": "pinecone",
        "description": "List file operations (uploads, deletes) on an assistant.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "operation_type": {
                    "type": "string",
                    "enum": [
                        "upload_file",
                        "upsert_file",
                        "update_file_metadata",
                        "delete_file",
                    ],
                    "description": "Only return operations of this type.",
                },
                "status": {
                    "type": "string",
                    "enum": ["Processing", "Completed", "Failed"],
                    "description": "Only return operations in this state.",
                },
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_assistant_operation",
        "provider": "pinecone",
        "description": "Get one assistant file operation including progress and errors.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name", "operation_id"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "operation_id": {
                    "type": "string",
                    "description": "Operation id from list_assistant_operations.",
                    "x-enum-from": "pinecone.list_assistant_operations",
                    "x-enum-from-args": {"assistant_name": "$param:assistant_name"},
                    "x-enum-depends-on": ["assistant_name"],
                    "x-enum-value-path": "$.operations[*].id",
                    "x-enum-label-path": "$.operations[*].operation_type",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.chat_assistant",
        "provider": "pinecone",
        "description": "Ask an assistant a question and get a cited answer.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name", "messages"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "messages": _MESSAGES,
                "model": {
                    "type": "string",
                    "enum": [
                        "gpt-4o",
                        "gpt-4.1",
                        "gpt-5",
                        "claude-sonnet-4-5",
                        "gemini-3.5-flash",
                    ],
                    "default": "gpt-4o",
                    "description": "Language model that writes the answer.",
                },
                "temperature": _TEMPERATURE,
                "filter": _ASSISTANT_FILTER,
                "json_response": {
                    "type": "boolean",
                    "default": False,
                    "description": "Ask the assistant to answer as JSON.",
                },
                "include_highlights": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include supporting highlights from cited documents.",
                },
                "context_options": {
                    "type": "object",
                    "description": "Retrieval tuning: top_k, snippet_size, multimodal.",
                    "properties": {
                        "top_k": {"type": "integer", "minimum": 1, "maximum": 64},
                        "snippet_size": {
                            "type": "integer",
                            "minimum": 512,
                            "maximum": 8192,
                        },
                        "multimodal": {"type": "boolean"},
                        "include_binary_content": {"type": "boolean"},
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.chat_completion_assistant",
        "provider": "pinecone",
        "description": "Chat with an assistant using the OpenAI chat completions format.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name", "messages"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "messages": _MESSAGES,
                "model": {
                    "type": "string",
                    "enum": [
                        "gpt-4o",
                        "gpt-4.1",
                        "claude-sonnet-4-5",
                        "gemini-3.5-flash",
                    ],
                    "default": "gpt-4o",
                    "description": "Language model that writes the answer.",
                },
                "temperature": _TEMPERATURE,
                "filter": _ASSISTANT_FILTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.retrieve_assistant_context",
        "provider": "pinecone",
        "description": "Retrieve the context snippets an assistant would use for a query.",
        "parameter_schema": {
            "type": "object",
            "required": ["assistant_name"],
            "properties": {
                "assistant_name": _ASSISTANT_NAME,
                "query": {
                    "type": "string",
                    "description": "Query text. Give this or messages, not both.",
                },
                "messages": _MESSAGES,
                "filter": _ASSISTANT_FILTER,
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 64,
                    "default": 16,
                    "description": "Max snippets to return.",
                },
                "snippet_size": {
                    "type": "integer",
                    "minimum": 512,
                    "maximum": 8192,
                    "default": 2048,
                    "description": "Max tokens per snippet.",
                },
                "multimodal": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include image snippets as well as text.",
                },
                "include_binary_content": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include base64 image data in image snippets.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.evaluate_alignment",
        "provider": "pinecone",
        "description": "Score an answer's correctness and completeness against a ground truth.",
        "parameter_schema": {
            "type": "object",
            "required": ["question", "answer", "ground_truth_answer"],
            "properties": {
                "question": {
                    "type": "string",
                    "description": "Question the answer responds to.",
                },
                "answer": {
                    "type": "string",
                    "description": "Generated answer to evaluate.",
                },
                "ground_truth_answer": {
                    "type": "string",
                    "description": "Known correct answer to compare against.",
                },
                "region": {
                    "type": "string",
                    "enum": ["us", "eu"],
                    "default": "us",
                    "description": "Evaluation service region.",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- metrics -----------------------------------------------------------
    {
        "capability_id": "pinecone.discover_metrics_targets",
        "provider": "pinecone",
        "description": "List Prometheus scrape targets for a project's serverless indexes.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project id shown in the Pinecone console project settings.",
                },
            },
        },
        "required_scopes": [],
    },
]


_WORKSPACE_NAME = {
    "type": "string",
    "description": "Nexus workspace name from list_workspaces.",
    "x-enum-from": "pinecone.list_workspaces",
    "x-enum-value-path": "$.workspaces[*].name",
    "x-enum-label-path": "$.workspaces[*].name",
}

_CONTEXT = {
    "type": "string",
    "description": "Context slug or id from list_contexts.",
    "x-enum-from": "pinecone.list_contexts",
    "x-enum-from-args": {"workspace_name": "$param:workspace_name"},
    "x-enum-depends-on": ["workspace_name"],
    "x-enum-value-path": "$.contexts[*].slug",
    "x-enum-label-path": "$.contexts[*].name",
}

_NEXUS_CONNECTOR_ID = {
    "type": "string",
    "description": "Linked connector id from list_nexus_connectors.",
    "x-enum-from": "pinecone.list_nexus_connectors",
    "x-enum-from-args": {"workspace_name": "$param:workspace_name"},
    "x-enum-depends-on": ["workspace_name"],
    "x-enum-value-path": "$.connectors[*].id",
    "x-enum-label-path": "$.connectors[*].provider",
}

_NEXUS_SESSION_ID = {
    "type": "string",
    "description": "Session id from list_nexus_sessions.",
    "x-enum-from": "pinecone.list_nexus_sessions",
    "x-enum-from-args": {"workspace_name": "$param:workspace_name"},
    "x-enum-depends-on": ["workspace_name"],
    "x-enum-value-path": "$.sessions[*].id",
    "x-enum-label-path": "$.sessions[*].id",
}

_NEXUS_TASK_ID = {
    "type": "string",
    "description": "Task id from list_nexus_tasks or a workflow call's task_id.",
    "x-enum-from": "pinecone.list_nexus_tasks",
    "x-enum-from-args": {"workspace_name": "$param:workspace_name"},
    "x-enum-depends-on": ["workspace_name"],
    "x-enum-value-path": "$.items[*].id",
    "x-enum-label-path": "$.items[*].id",
}

_NEXUS_QUERY_ID = {
    "type": "string",
    "description": "Query id returned by query_nexus or listed in describe_nexus_session.",
}

_TREE_PATH = {
    "type": "string",
    "description": "Path relative to the tree root, as shown by the matching list call.",
}

_TREE_DIR = {
    "type": "string",
    "description": "Directory to list, relative to the root. Omit to list the root.",
}

_NEXUS_MANIFEST = {
    "type": "object",
    "description": "Context manifest JSON. Start from list_manifest_templates.",
}

_TASK_WORKFLOW = {
    "type": "string",
    "enum": [
        "optimize",
        "curate",
        "search",
        "search_cc",
        "search_rag",
        "work",
        "explore",
        "profile",
        "import",
        "pack",
        "restore",
        "groom",
    ],
    "description": "Workflow name to filter by.",
}


def _nexus_cap(
    name: str,
    description: str,
    properties: dict | None = None,
    required: tuple[str, ...] = (),
    destructive: bool = False,
) -> dict:
    cap = {
        "capability_id": f"pinecone.{name}",
        "provider": "pinecone",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "required": ["workspace_name", *required],
            "properties": {"workspace_name": _WORKSPACE_NAME, **(properties or {})},
        },
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


CAPABILITIES += [
    # ---- nexus workspaces (control plane) ---------------------------------
    {
        "capability_id": "pinecone.list_workspaces",
        "provider": "pinecone",
        "description": "List Nexus workspaces in the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "pagination_token": _PAGINATION_TOKEN,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.create_workspace",
        "provider": "pinecone",
        "description": "Create a Nexus workspace in a BYOC environment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "byoc_environment"],
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 45,
                    "description": "Workspace name: lowercase letters, digits, and hyphens.",
                },
                "byoc_environment": {
                    "type": "string",
                    "description": "BYOC environment id from the Pinecone console, e.g. aws-us-east-1-b921.byoc.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.describe_workspace",
        "provider": "pinecone",
        "description": "Get one Nexus workspace including its host and status.",
        "parameter_schema": {
            "type": "object",
            "required": ["workspace_name"],
            "properties": {"workspace_name": _WORKSPACE_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "pinecone.delete_workspace",
        "provider": "pinecone",
        "description": "Delete a Nexus workspace and all its contexts.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["workspace_name"],
            "properties": {"workspace_name": _WORKSPACE_NAME},
        },
        "required_scopes": [],
    },
    # ---- nexus: identity and project --------------------------------------
    _nexus_cap(
        "get_nexus_identity",
        "Show who the API key authenticates as in a Nexus workspace.",
    ),
    _nexus_cap(
        "get_nexus_project",
        "Get the Nexus project and whether it requires a workspace host.",
    ),
    # ---- nexus: connectors ------------------------------------------------
    _nexus_cap(
        "list_nexus_connectors",
        "List third-party source connectors linked to the Nexus project.",
        {
            "kind": {
                "type": "string",
                "enum": ["search", "work"],
                "description": "Only list providers valid for this context kind.",
            },
        },
    ),
    _nexus_cap(
        "describe_nexus_connector",
        "Get one linked Nexus connector.",
        {"connector_id": _NEXUS_CONNECTOR_ID},
        ("connector_id",),
    ),
    _nexus_cap(
        "delete_nexus_connector",
        "Unlink a Nexus connector from the project.",
        {"connector_id": _NEXUS_CONNECTOR_ID},
        ("connector_id",),
        destructive=True,
    ),
    _nexus_cap(
        "start_nexus_connector_oauth",
        "Start linking a provider by OAuth and return the authorize URL to open.",
        {
            "provider": {
                "type": "string",
                "description": "Provider id to link, e.g. box.",
            },
            "return_to": {
                "type": "string",
                "description": "Console path to return to after the provider callback.",
            },
        },
        ("provider",),
        destructive=True,
    ),
    _nexus_cap(
        "create_nexus_connector",
        "Link a provider to the Nexus project with the provider's API key.",
        {
            "provider": {
                "type": "string",
                "description": "Provider id to link, e.g. box.",
            },
            "provider_api_key": {
                "type": "string",
                "description": "The provider's own API key. Nexus stores it encrypted.",
            },
            "account_label": {
                "type": "string",
                "description": "Optional display label for the linked account.",
            },
        },
        ("provider", "provider_api_key"),
        destructive=True,
    ),
    _nexus_cap(
        "list_nexus_connector_items",
        "Browse the folders and files a linked connector can import.",
        {
            "connector_id": _NEXUS_CONNECTOR_ID,
            "folder": {
                "type": "string",
                "description": "Folder id from a prior listing. Omit to browse the root.",
            },
        },
        ("connector_id",),
    ),
    _nexus_cap(
        "list_context_connectors",
        "List connectors with whether each is enabled for a context.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "update_context_connector",
        "Enable or disable a linked connector for one context.",
        {
            "context": _CONTEXT,
            "connector_id": _NEXUS_CONNECTOR_ID,
            "enabled": {
                "type": "boolean",
                "description": "Whether the context may import from the connector.",
            },
        },
        ("context", "connector_id", "enabled"),
        destructive=True,
    ),
    # ---- nexus: contexts --------------------------------------------------
    _nexus_cap("list_contexts", "List Nexus contexts, newest first, with stats."),
    _nexus_cap(
        "create_context",
        "Create a Nexus context to hold sources and a manifest.",
        {
            "slug": {
                "type": "string",
                "description": "3 to 64 lowercase letters, digits, or hyphens, starting with a letter.",
            },
            "name": {
                "type": "string",
                "maxLength": 128,
                "description": "Display name for the context.",
            },
            "description": {
                "type": "string",
                "description": "Summary of what the context will hold.",
            },
            "guide": {
                "type": "string",
                "description": "Standing instructions for the query runtime.",
            },
            "manifest": _NEXUS_MANIFEST,
            "kind": {
                "type": "string",
                "enum": ["search", "work"],
                "default": "search",
                "description": "search is built from sources; work is built from traces of work.",
            },
            "provision_with_api_key": {
                "type": "boolean",
                "default": False,
                "description": "Send this connection's API key to provision the index. Leave off on BYOC.",
            },
        },
        ("slug", "name"),
        destructive=True,
    ),
    _nexus_cap(
        "describe_context",
        "Get one Nexus context with its manifest and status flags.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "update_context",
        "Rename a context or change its description, guide, or manifest.",
        {
            "context": _CONTEXT,
            "new_slug": {
                "type": "string",
                "description": "New slug. Must stay unique within the project.",
            },
            "name": {"type": "string", "description": "New display name."},
            "description": {
                "type": "string",
                "description": "New summary. An empty string clears it.",
            },
            "guide": {
                "type": "string",
                "description": "New standing instructions. An empty string clears them.",
            },
            "manifest": _NEXUS_MANIFEST,
        },
        ("context",),
        destructive=True,
    ),
    _nexus_cap(
        "delete_context",
        "Delete a Nexus context and its Pinecone indexes.",
        {"context": _CONTEXT},
        ("context",),
        destructive=True,
    ),
    _nexus_cap(
        "get_context_manifest",
        "Get a context's manifest.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "get_context_task_stats",
        "Get task counts, tokens, and runtime for one context.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "list_manifest_templates",
        "List the built-in Nexus manifest templates.",
    ),
    # ---- nexus: curation workflows ----------------------------------------
    _nexus_cap(
        "get_curation_ledger",
        "Get a context's curation ledger of indexed sources and versions.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "curate_context",
        "Build or rebuild a context's index from its sources.",
        {
            "context": _CONTEXT,
            "force": {
                "type": "boolean",
                "default": False,
                "description": "Rebuild everything instead of only changed sources.",
            },
            "batch_size": {
                "type": "integer",
                "minimum": 1,
                "description": "How many sources curate reads per pass.",
            },
            "scope": {
                "type": "string",
                "description": "Curate scope label recorded on the task.",
            },
            "trigger": {
                "type": "string",
                "description": "Provenance label recorded on the task.",
            },
            "model": {
                "type": "string",
                "description": "Model id from list_nexus_models to curate with.",
            },
        },
        ("context",),
        destructive=True,
    ),
    _nexus_cap(
        "delete_curated_sources",
        "Remove named sources from a context's index and ledger.",
        {
            "context": _CONTEXT,
            "sources": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "string"},
                "description": "Source paths from get_curation_ledger to remove.",
            },
        },
        ("context", "sources"),
        destructive=True,
    ),
    _nexus_cap(
        "optimize_context",
        "Start a self-tuning run that searches for a better manifest.",
        {
            "context": _CONTEXT,
            "eval_pass_rate_threshold": {
                "type": "number",
                "minimum": 0,
                "maximum": 1,
                "description": "Pass rate a candidate manifest must reach to count as ready.",
            },
            "retrieval_p90_latency_ms": {
                "type": "integer",
                "minimum": 1,
                "description": "p90 retrieval latency a candidate must stay under, in ms.",
            },
            "optimize_timeout_seconds": {
                "type": "integer",
                "minimum": 1,
                "default": 7200,
                "description": "Time limit for the run, in seconds.",
            },
            "max_iterations": {
                "type": "integer",
                "minimum": 1,
                "default": 20,
                "description": "Max candidate manifests to try.",
            },
            "max_tool_turns": {
                "type": "integer",
                "minimum": 1,
                "default": 200,
                "description": "Max agent tool turns across the run.",
            },
            "models": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Model ids from list_nexus_models to use for the run.",
            },
            "candidate_queries": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Recent query records to tune toward.",
            },
        },
        ("context",),
        destructive=True,
    ),
    _nexus_cap(
        "explore_context",
        "Run the explore agent to propose a manifest for a context.",
        {
            "context": _CONTEXT,
            "guide": {
                "type": "string",
                "description": "Guidance that steers the proposed manifest.",
            },
        },
        ("context",),
    ),
    _nexus_cap(
        "profile_context",
        "Estimate the token and time cost of curating with a manifest.",
        {"context": _CONTEXT, "manifest": _NEXUS_MANIFEST},
        ("context",),
    ),
    _nexus_cap(
        "import_context_sources",
        "Import source documents into a context from a linked connector.",
        {
            "context": _CONTEXT,
            "connector_id": _NEXUS_CONNECTOR_ID,
            "item_type": {
                "type": "string",
                "enum": ["folder", "file"],
                "default": "folder",
                "description": "Whether folder or files selects the sources.",
            },
            "folder": {
                "type": "string",
                "description": "Folder id from list_nexus_connector_items.",
            },
            "files": {
                "type": "array",
                "items": {"type": "string"},
                "description": "File ids from list_nexus_connector_items.",
            },
            "path": {
                "type": "string",
                "description": "Subdirectory in the source tree to import into. Defaults to uploads.",
            },
        },
        ("context", "connector_id"),
        destructive=True,
    ),
    _nexus_cap(
        "upload_context_source",
        "Stage one file or archive as a context source. Curate it before querying.",
        {
            "context": _CONTEXT,
            "file_name": {
                "type": "string",
                "description": "File name with extension. .zip, .tar and .tgz archives are unpacked.",
            },
            "content": _UPLOAD_CONTENT,
            "content_encoding": _UPLOAD_ENCODING,
            "path": {
                "type": "string",
                "description": "Subdirectory in the source tree to stage into. Defaults to uploads.",
            },
        },
        ("context", "file_name", "content"),
        destructive=True,
    ),
    # ---- nexus: source and knowledge files --------------------------------
    _nexus_cap(
        "list_source_files",
        "List one directory of a context's source file tree.",
        {"context": _CONTEXT, "path": _TREE_DIR},
        ("context",),
    ),
    _nexus_cap(
        "get_source_stats",
        "Count a context's source files, directories, and bytes.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "get_source_manifest",
        "List every source file in a context with size and modified time.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "read_source_file",
        "Read one source file. Text comes back as UTF-8, other files as base64.",
        {"context": _CONTEXT, "path": _TREE_PATH},
        ("context", "path"),
    ),
    _nexus_cap(
        "delete_source_file",
        "Delete one staged source file from a context.",
        {"context": _CONTEXT, "path": _TREE_PATH},
        ("context", "path"),
        destructive=True,
    ),
    _nexus_cap(
        "list_knowledge_files",
        "List one directory of a context's curated knowledge tree.",
        {"context": _CONTEXT, "path": _TREE_DIR},
        ("context",),
    ),
    _nexus_cap(
        "get_knowledge_stats",
        "Count a context's curated knowledge files, directories, and bytes.",
        {"context": _CONTEXT},
        ("context",),
    ),
    _nexus_cap(
        "read_knowledge_file",
        "Read one curated knowledge file. Text comes back as UTF-8, other files as base64.",
        {"context": _CONTEXT, "path": _TREE_PATH},
        ("context", "path"),
    ),
    # ---- nexus: queries and sessions --------------------------------------
    _nexus_cap(
        "query_nexus",
        "Ask a question over one or more contexts and get the answer with citations.",
        {
            "ask": {"type": "string", "description": "The question to answer."},
            "scope": {
                "type": "array",
                "minItems": 1,
                "maxItems": 10,
                "items": {"type": "string"},
                "description": "Context slugs or ids from list_contexts. New sessions only.",
            },
            "session_id": {
                "type": "string",
                "description": "Session id from list_nexus_sessions to continue.",
            },
            "previous_query_id": {
                "type": "string",
                "description": "Query id to continue the session of.",
            },
            "workflow": {
                "type": "string",
                "enum": ["search", "search_cc", "search_rag"],
                "description": "Search workflow for this turn.",
            },
            "system_prompt": {
                "type": "string",
                "description": "Instructions pinned to a new session.",
            },
            "guardrails": {
                "type": "string",
                "description": "Guardrails pinned to a new session.",
            },
            "shape": {
                "type": "object",
                "description": "JSON Schema for structured output, returned in output_json.",
            },
            "model": {
                "type": "string",
                "description": "Model id from list_nexus_models, or lite, standard, or pro.",
            },
            "models": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Ordered fallback model ids. Overrides model.",
            },
            "tools": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Tool names the session may call. New sessions only.",
            },
            "background": {
                "type": "boolean",
                "default": False,
                "description": "Return at once and poll describe_nexus_query for the answer.",
            },
            "timeout_seconds": {
                "type": "integer",
                "minimum": 1,
                "maximum": 900,
                "description": "Time limit for the turn, in seconds.",
            },
            "max_steps": {
                "type": "integer",
                "minimum": 1,
                "description": "Max agent tool-loop steps for this turn.",
            },
            "thinking_level": {
                "type": "string",
                "enum": ["minimal", "low", "medium", "high"],
                "default": "low",
                "description": "Reasoning depth for Gemini-backed workflows.",
            },
            "compose": {
                "type": "boolean",
                "description": "Set false to skip the written answer, same as retrieval_only.",
            },
            "retrieval_only": {
                "type": "boolean",
                "description": "Skip the written answer and return retrieved hits.",
            },
            "pointers_only": {
                "type": "boolean",
                "description": "Skip the written answer and return only pointers.",
            },
            "chunks_only": {
                "type": "boolean",
                "description": "Retrieval only, limited to chunks.",
            },
            "artifacts_only": {
                "type": "boolean",
                "description": "Retrieval only, limited to artifacts.",
            },
            "max_retrieved": {
                "type": "integer",
                "minimum": 1,
                "description": "Max items to return on retrieval-only turns.",
            },
            "max_retrieved_chars": {
                "type": "integer",
                "minimum": 1,
                "description": "Max text length per item on retrieval-only turns.",
            },
            "comparison_group": {
                "type": "string",
                "description": "Your own id shared by the turns of one compare run.",
            },
        },
        ("ask",),
    ),
    _nexus_cap(
        "describe_nexus_query",
        "Get one query turn with its answer and status.",
        {"query_id": _NEXUS_QUERY_ID},
        ("query_id",),
    ),
    _nexus_cap(
        "cancel_nexus_query",
        "Cancel a query turn that is still running.",
        {"query_id": _NEXUS_QUERY_ID},
        ("query_id",),
        destructive=True,
    ),
    _nexus_cap(
        "get_nexus_query_trace",
        "Get the recorded step trace for a query turn.",
        {"query_id": _NEXUS_QUERY_ID},
        ("query_id",),
    ),
    _nexus_cap(
        "create_nexus_query_feedback",
        "Record thumbs up or down feedback on a query turn.",
        {
            "query_id": _NEXUS_QUERY_ID,
            "rating": {
                "type": "string",
                "enum": ["up", "down"],
                "description": "Thumbs up or down.",
            },
            "comment": {
                "type": "string",
                "description": "Optional comment explaining the rating.",
            },
        },
        ("query_id", "rating"),
        destructive=True,
    ),
    _nexus_cap("list_nexus_models", "List the models Nexus queries can use."),
    _nexus_cap(
        "list_nexus_sessions",
        "List query sessions in the project, newest first.",
        {
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 200,
                "default": 50,
                "description": "Max sessions to return.",
            },
            "queries_active": {
                "type": "boolean",
                "default": False,
                "description": "Also count query turns still in progress.",
            },
        },
    ),
    _nexus_cap(
        "describe_nexus_session",
        "Get one query session with its turns in order.",
        {"session_id": _NEXUS_SESSION_ID},
        ("session_id",),
    ),
    _nexus_cap(
        "delete_nexus_session",
        "Delete a query session and its turns.",
        {"session_id": _NEXUS_SESSION_ID},
        ("session_id",),
        destructive=True,
    ),
    # ---- nexus: tasks -----------------------------------------------------
    _nexus_cap(
        "get_nexus_task_stats",
        "Get project-wide Nexus task counts by state and workflow.",
    ),
    _nexus_cap(
        "list_nexus_tasks",
        "List Nexus tasks such as curate, import, and optimize runs.",
        {
            "workflow": _TASK_WORKFLOW,
            "state": {
                "type": "string",
                "enum": [
                    "scheduled",
                    "starting",
                    "provisioning",
                    "running",
                    "stopping",
                    "completed",
                    "cancelled",
                    "failed",
                ],
                "description": "Task state to filter by.",
            },
            "context": _CONTEXT,
            "q": {
                "type": "string",
                "description": "Free-text search over task id, creator, and input.",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 1000,
                "default": 30,
                "description": "Max tasks per page.",
            },
            "page": {
                "type": "integer",
                "minimum": 1,
                "default": 1,
                "description": "1-based page number. Ignored when offset is set.",
            },
            "offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Index of the first task to return. Overrides page.",
            },
        },
    ),
    _nexus_cap(
        "describe_nexus_task",
        "Get one Nexus task with its steps and progress.",
        {
            "task_id": _NEXUS_TASK_ID,
            "steps_limit": {
                "type": "integer",
                "minimum": 0,
                "description": "Return only this many of the latest steps. Omit for all.",
            },
        },
        ("task_id",),
    ),
    _nexus_cap(
        "cancel_nexus_task",
        "Cancel or terminate a running Nexus task.",
        {
            "task_id": _NEXUS_TASK_ID,
            "reason": {
                "type": "string",
                "description": "Why the task is being stopped. Saved on the task.",
            },
            "target": {
                "type": "string",
                "description": "Part of the task to stop. Omit to stop the whole task.",
            },
        },
        ("task_id",),
        destructive=True,
    ),
    _nexus_cap(
        "list_nexus_task_files",
        "List files in a task's working directory.",
        {"task_id": _NEXUS_TASK_ID, "path": _TREE_DIR},
        ("task_id",),
    ),
    _nexus_cap(
        "get_nexus_task_file_metadata",
        "Get size, type, and modified time for one task file.",
        {"task_id": _NEXUS_TASK_ID, "path": _TREE_PATH},
        ("task_id", "path"),
    ),
    _nexus_cap(
        "read_nexus_task_file",
        "Read one task file. Text comes back as UTF-8, other files as base64.",
        {"task_id": _NEXUS_TASK_ID, "path": _TREE_PATH},
        ("task_id", "path"),
    ),
    _nexus_cap(
        "delete_nexus_task_file",
        "Delete one file from a task's working directory.",
        {"task_id": _NEXUS_TASK_ID, "path": _TREE_PATH},
        ("task_id", "path"),
        destructive=True,
    ),
]
