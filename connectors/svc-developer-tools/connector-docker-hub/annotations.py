"""Effect and scope annotations for the Docker Hub capabilities."""

SCOPE_ROLES = [
    {
        "name": "namespace",
        "label": "Docker Hub namespace",
        "description": "User or organization whose repositories, teams and settings the call acts on",
        "case_insensitive": True,
    },
    {
        "name": "repository",
        "label": "Repository",
        "description": "Repository name within the namespace",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "docker_hub.add_team_member": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.assign_repository_team": {
        "effect": "write",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.cancel_org_invite": {
        "effect": "destructive",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.check_repository": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.check_repository_tags": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.check_tag": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.create_org_invites": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.create_org_team": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.create_repository": {
        "effect": "write",
        "scopes": {"namespace": "namespace", "name": "repository"},
    },
    "docker_hub.create_repository_webhook": {
        "effect": "write",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.delete_org_access_token": {
        "effect": "destructive",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.delete_org_team": {
        "effect": "destructive",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.delete_personal_access_token": {"effect": "destructive"},
    "docker_hub.delete_repository": {
        "effect": "destructive",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.delete_repository_webhook": {
        "effect": "destructive",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.delete_tag": {
        "effect": "destructive",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.export_org_members": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.get_image_manifest": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.get_org_access_token": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.get_org_settings": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.get_org_team": {"effect": "read", "scopes": {"org_name": "namespace"}},
    "docker_hub.get_personal_access_token": {"effect": "read"},
    "docker_hub.get_repository": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.get_repository_download_count": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.get_tag": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.list_audit_log_actions": {
        "effect": "read",
        "scopes": {"account": "namespace"},
    },
    "docker_hub.list_audit_logs": {
        "effect": "read",
        "scopes": {"account": "namespace"},
    },
    "docker_hub.list_namespaces": {"effect": "read"},
    "docker_hub.list_org_access_tokens": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.list_org_invites": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.list_org_members": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.list_org_teams": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.list_orgs": {"effect": "read"},
    "docker_hub.list_personal_access_tokens": {"effect": "read"},
    "docker_hub.list_repositories": {
        "effect": "read",
        "scopes": {"namespace": "namespace"},
    },
    "docker_hub.list_repository_collaborators": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.list_repository_vulnerabilities": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.list_repository_webhooks": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.list_tags": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.list_team_members": {
        "effect": "read",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.remove_org_member": {
        "effect": "destructive",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.remove_team_member": {
        "effect": "destructive",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.resend_org_invite": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.search_repositories": {"effect": "read"},
    "docker_hub.set_repository_visibility": {
        "effect": "write",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.update_org_access_token": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.update_org_member_role": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.update_org_settings": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.update_org_team": {
        "effect": "write",
        "scopes": {"org_name": "namespace"},
    },
    "docker_hub.update_personal_access_token": {"effect": "write"},
    "docker_hub.update_repository": {
        "effect": "write",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.update_repository_immutable_tags": {
        "effect": "write",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.verify_repository_immutable_tags": {
        "effect": "read",
        "scopes": {"namespace": "namespace", "repository_name": "repository"},
    },
    "docker_hub.whoami": {"effect": "read", "unscoped": True},
}
