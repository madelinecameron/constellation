"""Effect and scope annotations for the Pinecone capabilities."""

SCOPE_ROLES = [
    {
        "name": "index",
        "label": "Pinecone index",
        "description": "Index name the call reads or changes",
        "case_insensitive": False,
    },
    {
        "name": "assistant",
        "label": "Pinecone Assistant",
        "description": "Assistant name the call reads or changes",
        "case_insensitive": False,
    },
    {
        "name": "workspace",
        "label": "Nexus workspace",
        "description": "Nexus workspace name the call reads or changes",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "pinecone.cancel_import": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.cancel_nexus_query": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.cancel_nexus_task": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.chat_assistant": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.chat_completion_assistant": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.configure_index": {"effect": "write", "scopes": {"index_name": "index"}},
    "pinecone.create_assistant": {"effect": "write", "scopes": {"name": "assistant"}},
    "pinecone.create_backup": {"effect": "write", "scopes": {"index_name": "index"}},
    "pinecone.create_backup_schedule": {
        "effect": "write",
        "scopes": {"index_name": "index"},
    },
    "pinecone.create_collection": {"effect": "write", "scopes": {"source": "index"}},
    "pinecone.create_context": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.create_index": {"effect": "write", "scopes": {"name": "index"}},
    "pinecone.create_index_for_model": {"effect": "write", "scopes": {"name": "index"}},
    "pinecone.create_index_from_backup": {
        "effect": "write",
        "scopes": {"name": "index"},
    },
    "pinecone.create_namespace": {"effect": "write", "scopes": {"index_name": "index"}},
    "pinecone.create_namespace_alias": {
        "effect": "write",
        "scopes": {"index_name": "index"},
    },
    "pinecone.create_nexus_connector": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.create_nexus_query_feedback": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.create_workspace": {"effect": "write", "scopes": {"name": "workspace"}},
    "pinecone.curate_context": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.delete_assistant": {
        "effect": "destructive",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.delete_assistant_file": {
        "effect": "destructive",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.delete_backup": {"effect": "destructive"},
    "pinecone.delete_backup_schedule": {"effect": "destructive"},
    "pinecone.delete_collection": {"effect": "destructive"},
    "pinecone.delete_context": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.delete_curated_sources": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.delete_documents": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.delete_index": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.delete_namespace": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.delete_namespace_alias": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.delete_nexus_connector": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.delete_nexus_session": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.delete_nexus_task_file": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.delete_source_file": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.delete_vectors": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.delete_workspace": {
        "effect": "destructive",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.describe_assistant": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.describe_assistant_file": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.describe_assistant_operation": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.describe_backup": {"effect": "read"},
    "pinecone.describe_backup_schedule": {"effect": "read"},
    "pinecone.describe_collection": {"effect": "read"},
    "pinecone.describe_context": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.describe_import": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.describe_index": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.describe_index_stats": {
        "effect": "read",
        "scopes": {"index_name": "index"},
    },
    "pinecone.describe_model": {"effect": "read", "unscoped": True},
    "pinecone.describe_namespace": {
        "effect": "read",
        "scopes": {"index_name": "index"},
    },
    "pinecone.describe_namespace_alias": {
        "effect": "read",
        "scopes": {"index_name": "index"},
    },
    "pinecone.describe_nexus_connector": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.describe_nexus_query": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.describe_nexus_session": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.describe_nexus_task": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.describe_restore_job": {"effect": "read"},
    "pinecone.describe_workspace": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.discover_metrics_targets": {"effect": "read"},
    "pinecone.embed": {"effect": "read", "unscoped": True},
    "pinecone.evaluate_alignment": {"effect": "read", "unscoped": True},
    "pinecone.explore_context": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.fetch_documents": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.fetch_vectors": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.fetch_vectors_by_metadata": {
        "effect": "read",
        "scopes": {"index_name": "index"},
    },
    "pinecone.get_context_manifest": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_context_task_stats": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_curation_ledger": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_knowledge_stats": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_nexus_identity": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_nexus_project": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_nexus_query_trace": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_nexus_task_file_metadata": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_nexus_task_stats": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_source_manifest": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.get_source_stats": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.import_context_sources": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_assistant_files": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.list_assistant_operations": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.list_assistants": {"effect": "read"},
    "pinecone.list_backup_schedule_history": {"effect": "read"},
    "pinecone.list_backup_schedules": {
        "effect": "read",
        "scopes": {"index_name": "index"},
    },
    "pinecone.list_backups": {"effect": "read"},
    "pinecone.list_collections": {"effect": "read"},
    "pinecone.list_context_connectors": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_contexts": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_documents": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.list_imports": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.list_index_backups": {
        "effect": "read",
        "scopes": {"index_name": "index"},
    },
    "pinecone.list_indexes": {"effect": "read"},
    "pinecone.list_knowledge_files": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_manifest_templates": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_models": {"effect": "read", "unscoped": True},
    "pinecone.list_namespace_aliases": {
        "effect": "read",
        "scopes": {"index_name": "index"},
    },
    "pinecone.list_namespaces": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.list_nexus_connector_items": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_nexus_connectors": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_nexus_models": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_nexus_sessions": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_nexus_task_files": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_nexus_tasks": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_restore_jobs": {"effect": "read"},
    "pinecone.list_source_files": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.list_vector_ids": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.list_workspaces": {"effect": "read"},
    "pinecone.optimize_context": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.profile_context": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.query_nexus": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.query_vectors": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.read_knowledge_file": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.read_nexus_task_file": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.read_source_file": {
        "effect": "read",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.repoint_namespace_alias": {
        "effect": "write",
        "scopes": {"index_name": "index"},
    },
    "pinecone.rerank": {"effect": "read", "unscoped": True},
    "pinecone.retrieve_assistant_context": {
        "effect": "read",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.search_documents": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.search_records": {"effect": "read", "scopes": {"index_name": "index"}},
    "pinecone.start_import": {"effect": "write", "scopes": {"index_name": "index"}},
    "pinecone.start_nexus_connector_oauth": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.update_assistant": {
        "effect": "write",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.update_backup_schedule": {"effect": "write"},
    "pinecone.update_context": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.update_context_connector": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.update_documents": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.update_vector": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.upload_assistant_file": {
        "effect": "write",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.upload_context_source": {
        "effect": "write",
        "scopes": {"workspace_name": "workspace"},
    },
    "pinecone.upsert_assistant_file": {
        "effect": "destructive",
        "scopes": {"assistant_name": "assistant"},
    },
    "pinecone.upsert_documents": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.upsert_records": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
    "pinecone.upsert_vectors": {
        "effect": "destructive",
        "scopes": {"index_name": "index"},
    },
}
