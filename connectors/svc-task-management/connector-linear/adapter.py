"""Linear connector adapter — pure business logic, no gRPC/proto.

Linear is GraphQL-only. The adapter constructs every query/mutation server-side
from typed params; it never accepts raw query strings from agents.

Auth: two flavours, distinguished by token_type in credentials:
  - OAuth2 access token: Authorization: Bearer <token>
  - Personal API key:    Authorization: <key>   (no Bearer prefix)
"""

from datetime import datetime, timezone
from typing import Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    probe_verify,
)

API_URL = "https://api.linear.app/graphql"

# Linear scale: 0=None, 1=urgent, 2=high, 3=normal, 4=low.
# We surface a canonical `priority_label` alongside the raw integer Linear
# returns so agents don't have to memorise the scale (and don't conflate it
# with the inverse Todoist scale).
_LINEAR_PRIORITY_LABELS = {
    0: "none",
    1: "urgent",
    2: "high",
    3: "normal",
    4: "low",
}


def _label_priority(native_value) -> Optional[str]:
    """Map Linear's 0-4 priority int to a canonical label."""
    try:
        return _LINEAR_PRIORITY_LABELS.get(int(native_value))
    except (TypeError, ValueError):
        return None


def _annotate_priority(issue: dict) -> dict:
    """Attach `priority_label` to a Linear issue when `priority` is present.

    Linear's GraphQL API also returns a `priorityLabel` field (`"Urgent"`,
    `"High"`, `"Medium"`, `"Low"`, `"No priority"`), but we standardise on the
    integer scale so the label matches what siblings produce."""
    if not isinstance(issue, dict):
        return issue
    if "priority" in issue:
        label = _label_priority(issue["priority"])
        if label:
            issue["priority_label"] = label
    return issue


_PAGE_INFO = "pageInfo { hasNextPage endCursor }"

_ISSUE_SUMMARY = """
    id identifier title priority url estimate dueDate createdAt updatedAt
    state { id name type } team { id key } assignee { id name }
"""
_ISSUE_RELATION_FIELDS = """
    id type createdAt updatedAt
    issue { id identifier title } relatedIssue { id identifier title }
"""
_ISSUE_HISTORY_FIELDS = """
    id createdAt actor { id name }
    fromState { id name } toState { id name }
    fromAssignee { id name } toAssignee { id name }
    fromPriority toPriority fromTitle toTitle
    fromProject { id name } toProject { id name }
    fromCycle { id number } toCycle { id number }
    fromParent { id identifier } toParent { id identifier }
    fromDueDate toDueDate fromEstimate toEstimate
    addedLabelIds removedLabelIds archived trashed updatedDescription
"""
_COMMENT_FIELDS = """
    id body url createdAt updatedAt editedAt resolvedAt
    user { id name } parent { id } issue { id identifier }
    resolvingUser { id name }
"""
_REACTION_FIELDS = "id emoji createdAt user { id name }"
_LABEL_FIELDS = """
    id name color description isGroup retiredAt createdAt updatedAt
    team { id key } parent { id name }
"""
_STATE_FIELDS = "id name type color position description team { id key }"
_TEAM_FIELDS = """
    id key name displayName description visibility timezone color icon
    cyclesEnabled cycleDuration cycleStartDay triageEnabled issueCount
    createdAt updatedAt archivedAt parent { id key }
"""
_MEMBERSHIP_FIELDS = """
    id owner sortOrder createdAt
    user { id name email } team { id key name }
"""
_CYCLE_FIELDS = """
    id name number description startsAt endsAt completedAt progress
    isActive isFuture isPast team { id key }
"""
_PROJECT_SUMMARY = """
    id name description url progress startDate targetDate
    status { id name type } lead { id name }
"""
_PROJECT_LABEL_FIELDS = (
    "id name color description isGroup retiredAt createdAt parent { id name }"
)
_MILESTONE_FIELDS = """
    id name description targetDate progress status sortOrder
    project { id name }
"""
_PROJECT_UPDATE_FIELDS = """
    id body health url createdAt updatedAt editedAt
    user { id name } project { id name }
"""
_PROJECT_STATUS_FIELDS = "id name type color description position indefinite"
_PROJECT_RELATION_FIELDS = """
    id type anchorType relatedAnchorType createdAt
    project { id name } relatedProject { id name }
    projectMilestone { id name } relatedProjectMilestone { id name }
"""
_DOCUMENT_FIELDS = """
    id title content icon color url slugId createdAt updatedAt
    creator { id name } project { id name } initiative { id name }
    team { id key } issue { id identifier }
"""
_DOCUMENT_SUMMARY = "id title icon url createdAt updatedAt"
_INITIATIVE_FIELDS = """
    id name description status health priority targetDate url icon color
    createdAt updatedAt owner { id name } leadTeam { id key }
"""
_INITIATIVE_UPDATE_FIELDS = """
    id body health url createdAt updatedAt editedAt
    user { id name } initiative { id name }
"""
_ATTACHMENT_FIELDS = """
    id title subtitle url metadata sourceType createdAt updatedAt
    issue { id identifier } creator { id name }
"""

_NOTIFICATION_FIELDS = """
    __typename id type category title subtitle url inboxUrl
    createdAt readAt snoozedUntilAt unsnoozedAt archivedAt
    actor { id name }
    ... on IssueNotification { issue { id identifier title } comment { id } }
    ... on ProjectNotification {
        project { id name } projectUpdate { id } comment { id }
    }
    ... on InitiativeNotification {
        initiative { id name } initiativeUpdate { id } comment { id }
    }
    ... on DocumentNotification { documentId commentId }
"""
_SUBSCRIPTION_FIELDS = """
    __typename id active contextViewType userContextViewType
    includeSubInitiativeUpdates createdAt updatedAt
    subscriber { id name } team { id key } project { id name }
    cycle { id number } label { id name } customView { id name }
    initiative { id name } customer { id name } user { id name }
"""
_CUSTOM_VIEW_SUMMARY = """
    id name description icon color shared slugId modelName createdAt updatedAt
    team { id key } owner { id name }
"""
_CUSTOM_VIEW_FIELDS = f"""
    {_CUSTOM_VIEW_SUMMARY}
    filterData projectFilterData initiativeFilterData creator {{ id name }}
"""
_FAVORITE_FIELDS = """
    id type title detail url folderName sortOrder createdAt parent { id }
    issue { id identifier } project { id name } cycle { id number }
    customView { id name } document { id title } initiative { id name }
    label { id name } projectLabel { id name } initiativeLabel { id name }
    user { id name }
"""
_TEMPLATE_SUMMARY = """
    id name type description icon color sortOrder createdAt updatedAt
    team { id key }
"""
_TEMPLATE_FIELDS = f"""
    {_TEMPLATE_SUMMARY}
    templateData creator {{ id name }} lastUpdatedBy {{ id name }}
"""
_EMOJI_FIELDS = "id name url source createdAt creator { id name }"
_INITIATIVE_LABEL_FIELDS = """
    id name color description isGroup retiredAt createdAt updatedAt
    parent { id name }
"""
_INITIATIVE_RELATION_FIELDS = """
    id sortOrder createdAt updatedAt
    initiative { id name } relatedInitiative { id name } user { id name }
"""
_INITIATIVE_PROJECT_LINK_FIELDS = """
    id sortOrder createdAt updatedAt initiative { id name } project { id name }
"""
_USER_FIELDS = """
    id name displayName email title description timezone avatarUrl
    active admin guest statusEmoji statusLabel statusUntilAt
"""
_USER_SETTINGS_FIELDS = """
    id subscribedToChangelog subscribedToDPA subscribedToInviteAccepted
    subscribedToPrivacyLegalUpdates autoAssignToSelf
    showFullUserNames feedSummarySchedule updatedAt
"""
# Webhook.secret is deliberately not selected: it is the signing key.
_WEBHOOK_FIELDS = """
    id label url enabled resourceTypes allPublicTeams teamIds
    createdAt updatedAt archivedAt team { id key } creator { id name }
"""
_INVITE_FIELDS = """
    id email role external createdAt expiresAt acceptedAt
    inviter { id name } invitee { id name }
"""
_NOTIFICATION_TARGETS = {
    "notification_id": "id",
    "issue_id": "issueId",
    "project_id": "projectId",
    "initiative_id": "initiativeId",
    "project_update_id": "projectUpdateId",
    "initiative_update_id": "initiativeUpdateId",
}
_CUSTOMER_FIELDS = """
    id name slugId url domains externalIds logoUrl revenue size
    approximateNeedCount slackChannelId mainSourceId createdAt updatedAt archivedAt
    owner { id name } status { id name displayName color }
    tier { id name displayName color } integration { id service }
"""
_CUSTOMER_NEED_FIELDS = """
    id body content priority url createdAt updatedAt archivedAt
    customer { id name } issue { id identifier title } project { id name }
    attachment { id title url } comment { id } creator { id name }
"""
_CUSTOMER_STATUS_FIELDS = """
    id name displayName description color position createdAt updatedAt archivedAt
"""
_CUSTOMER_TIER_FIELDS = _CUSTOMER_STATUS_FIELDS

_RELEASE_PIPELINE_FIELDS = """
    id name slugId type url isProduction includePathPatterns
    autoGenerateReleaseNotesOnCompletion rolloverIssuesOnCompletion
    approximateReleaseCount trashed createdAt updatedAt archivedAt
    teams { nodes { id key } }
"""
_RELEASE_STAGE_FIELDS = """
    id name type color position frozen createdAt updatedAt archivedAt
    pipeline { id name }
"""
_RELEASE_FIELDS = """
    id name version description slugId url commitSha issueCount
    startDate targetDate startedAt completedAt canceledAt trashed
    createdAt updatedAt archivedAt
    pipeline { id name } stage { id name type } creator { id name }
"""
_RELEASE_NOTE_FIELDS = """
    id title slugId url releaseCount generationStatus createdAt updatedAt archivedAt
    pipeline { id name } firstRelease { id name version }
    lastRelease { id name version } releases { id name version }
"""
_ISSUE_TO_RELEASE_FIELDS = """
    id createdAt updatedAt issue { id identifier title }
    release { id name version }
"""

_TIME_SCHEDULE_FIELDS = """
    id name externalId externalUrl createdAt updatedAt archivedAt
    entries { startsAt endsAt userId userEmail }
    integration { id service }
"""
_TRIAGE_RESPONSIBILITY_FIELDS = """
    id action createdAt updatedAt archivedAt
    team { id key } currentUser { id name }
    manualSelection { userIds } timeSchedule { id name }
"""
_GIT_TARGET_BRANCH_FIELDS = """
    id branchPattern isRegex createdAt updatedAt team { id key }
"""
_GIT_AUTOMATION_FIELDS = f"""
    id event createdAt updatedAt team {{ id key }} state {{ id name type }}
    targetBranch {{ {_GIT_TARGET_BRANCH_FIELDS} }}
"""
_EMAIL_INTAKE_FIELDS = """
    id address emailAddress type enabled forwardingEmailAddress senderName
    repliesEnabled useUserNamesInReplies reopenOnReply customerRequestsEnabled
    issueCreatedAutoReplyEnabled issueCreatedAutoReply
    issueCompletedAutoReplyEnabled issueCompletedAutoReply
    issueCanceledAutoReplyEnabled issueCanceledAutoReply
    lastUsedAt createdAt updatedAt
    team { id key } template { id name } creator { id name }
"""
_EXTERNAL_LINK_FIELDS = """
    id label url sortOrder createdAt updatedAt creator { id name }
    project { id name } initiative { id name }
"""
_EXTERNAL_LINK_PARENTS = {
    "project_id": ("project", "externalLinks"),
    "initiative_id": ("initiative", "links"),
    "release_id": ("release", "links"),
}
_SLA_FIELDS = "id name conditions removesSla sla slaType startMode"

_ATTACHMENT_LINKS = {
    "github_pr": (
        "attachmentLinkGitHubPR",
        {
            "url": ("url", "String!"),
            "link_kind": ("linkKind", "GitLinkKind"),
        },
    ),
    "github_issue": (
        "attachmentLinkGitHubIssue",
        {
            "url": ("url", "String!"),
        },
    ),
    "gitlab_mr": (
        "attachmentLinkGitLabMR",
        {
            "url": ("url", "String!"),
            "project_path": ("projectPathWithNamespace", "String!"),
            "number": ("number", "Float!"),
        },
    ),
    "jira_issue": (
        "attachmentLinkJiraIssue",
        {
            "jira_issue_id": ("jiraIssueId", "String!"),
            "url": ("url", "String"),
        },
    ),
    "slack_message": (
        "attachmentLinkSlack",
        {
            "url": ("url", "String!"),
            "sync_to_comment_thread": ("syncToCommentThread", "Boolean"),
        },
    ),
    "discord_message": (
        "attachmentLinkDiscord",
        {
            "url": ("url", "String!"),
            "channel_id": ("channelId", "String!"),
            "message_id": ("messageId", "String!"),
        },
    ),
    "front_conversation": (
        "attachmentLinkFront",
        {
            "conversation_id": ("conversationId", "String!"),
        },
    ),
    "intercom_conversation": (
        "attachmentLinkIntercom",
        {
            "conversation_id": ("conversationId", "String!"),
            "part_id": ("partId", "String"),
        },
    ),
    "zendesk_ticket": (
        "attachmentLinkZendesk",
        {
            "ticket_id": ("ticketId", "String!"),
            "url": ("url", "String"),
        },
    ),
    "salesforce_case": (
        "attachmentLinkSalesforce",
        {
            "url": ("url", "String!"),
        },
    ),
}
_EXTERNAL_USER_FIELDS = (
    "id name displayName email avatarUrl lastSeen createdAt updatedAt archivedAt"
)

_SESSION_FIELDS = """
    id name detailedName type client service browserType operatingSystem
    ip location countryCodes isCurrentSession lastActiveAt createdAt updatedAt
"""
_QUOTA_FIELDS = "id key name description limit scope"
_USAGE_ALERT_FIELDS = "id type metadata resolvedAt createdAt updatedAt archivedAt"
_INTEGRATION_FIELDS = (
    "id service createdAt updatedAt archivedAt team { id key } creator { id name }"
)
_INTEGRATION_TEMPLATE_FIELDS = """
    id foreignEntityId createdAt updatedAt
    integration { id service } template { id name type }
"""
_INTEGRATIONS_SETTINGS_FIELDS = """
    id contextViewType createdAt updatedAt
    team { id key } project { id name } initiative { id name }
    slackIssueAddedToTriage slackIssueAddedToView slackIssueNewComment
    slackIssueSlaBreached slackIssueSlaHighRisk slackIssueStatusChangedAll
    slackIssueStatusChangedDone slackProjectCommentCreated slackProjectUpdateCreated
    slackProjectUpdateCreatedToTeam slackProjectUpdateCreatedToWorkspace
    slackInitiativeCommentCreated slackInitiativeUpdateCreated
    microsoftTeamsProjectUpdateCreated
"""
_AGENT_SKILL_FIELDS = """
    id title slugId description body icon color shared teamId
    recentUsageCount lastUsedAt createdAt updatedAt
    owner { id name } creator { id name }
"""
_AGENT_SESSION_FIELDS = """
    id slugId status summary url createdAt updatedAt startedAt endedAt dismissedAt
    appUser { id name } creator { id name } issue { id identifier title }
    comment { id } externalLinks { label url }
"""
_AGENT_ACTIVITY_FIELDS = """
    id ephemeral signal createdAt updatedAt
    agentSession { id } user { id name }
    content {
        __typename
        ... on AgentActivityActionContent { action parameter result }
        ... on AgentActivityElicitationContent { body }
        ... on AgentActivityErrorContent { body }
        ... on AgentActivityPromptContent { body }
        ... on AgentActivityResponseContent { body }
        ... on AgentActivityThoughtContent { body }
    }
"""

_ARCHIVED_INTEGRATION_FIELDS = """
    id service archivedAt codeAccess enterpriseUrl externalOrgId orgLogin
    orgAvatarUrl
"""


_ISSUE_INPUT_FIELDS = {
    "title": "title",
    "description": "description",
    "project_id": "projectId",
    "assignee_id": "assigneeId",
    "state_id": "stateId",
    "priority": "priority",
    "label_ids": "labelIds",
    "due_date": "dueDate",
    "parent_id": "parentId",
    "cycle_id": "cycleId",
    "estimate": "estimate",
    "project_milestone_id": "projectMilestoneId",
}

_ISSUE_RELATION_TYPES = {"blocks", "duplicate", "related", "similar"}
_REACTION_TARGETS = {
    "issue_id": "issueId",
    "comment_id": "commentId",
    "project_update_id": "projectUpdateId",
    "initiative_update_id": "initiativeUpdateId",
}


def _require(params: dict, *keys: str) -> None:
    if any(params.get(k) in (None, "", []) for k in keys):
        verb = "is" if len(keys) == 1 else "are"
        raise ExecutionError(BAD_REQUEST, f"{' and '.join(keys)} {verb} required")


def _build_input(params: dict, fields: dict) -> dict:
    return {gql: params[name] for name, gql in fields.items() if name in params}


_SERVICE_FILTER_MAX_PAGES = 10


def _page_vars(params: dict, default: int) -> dict:
    variables: dict = {"first": params.get("first") or params.get("limit") or default}
    if params.get("after"):
        variables["after"] = params["after"]
    return variables


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class LinearAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "linear.viewer", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "linear.viewer": self._viewer,
            "linear.list_teams": self._list_teams,
            "linear.list_projects": self._list_projects,
            "linear.get_project": self._get_project,
            "linear.create_project": self._create_project,
            "linear.update_project": self._update_project,
            "linear.archive_project": self._archive_project,
            "linear.list_issues": self._list_issues,
            "linear.get_issue": self._get_issue,
            "linear.create_issue": self._create_issue,
            "linear.update_issue": self._update_issue,
            "linear.archive_issue": self._archive_issue,
            "linear.add_label_to_issue": self._add_label_to_issue,
            "linear.remove_label_from_issue": self._remove_label_from_issue,
            "linear.subscribe_issue": self._subscribe_issue,
            "linear.unsubscribe_issue": self._unsubscribe_issue,
            "linear.list_workflow_states": self._list_workflow_states,
            "linear.list_labels": self._list_labels,
            "linear.create_label": self._create_label,
            "linear.list_users": self._list_users,
            "linear.get_user": self._get_user,
            "linear.list_cycles": self._list_cycles,
            "linear.list_project_milestones": self._list_project_milestones,
            "linear.list_documents": self._list_documents,
            "linear.list_comments": self._list_comments,
            "linear.create_comment": self._create_comment,
            "linear.update_comment": self._update_comment,
            "linear.delete_comment": self._delete_comment,
            "linear.list_attachments": self._list_attachments,
            "linear.create_attachment": self._create_attachment,
            "linear.delete_attachment": self._delete_attachment,
            "linear.search_issues": self._search_issues,
            "linear.unarchive_issue": self._unarchive_issue,
            "linear.delete_issue": self._delete_issue,
            "linear.batch_create_issues": self._batch_create_issues,
            "linear.batch_update_issues": self._batch_update_issues,
            "linear.set_issue_reminder": self._set_issue_reminder,
            "linear.find_issue_by_branch": self._find_issue_by_branch,
            "linear.list_issue_priorities": self._list_issue_priorities,
            "linear.list_issue_history": self._list_issue_history,
            "linear.list_sub_issues": self._list_sub_issues,
            "linear.list_issue_relations": self._list_issue_relations,
            "linear.get_issue_relation": self._get_issue_relation,
            "linear.create_issue_relation": self._create_issue_relation,
            "linear.update_issue_relation": self._update_issue_relation,
            "linear.delete_issue_relation": self._delete_issue_relation,
            "linear.get_comment": self._get_comment,
            "linear.resolve_comment": self._resolve_comment,
            "linear.unresolve_comment": self._unresolve_comment,
            "linear.create_reaction": self._create_reaction,
            "linear.delete_reaction": self._delete_reaction,
            "linear.get_label": self._get_label,
            "linear.update_label": self._update_label,
            "linear.delete_label": self._delete_label,
            "linear.retire_label": self._retire_label,
            "linear.restore_label": self._restore_label,
            "linear.get_workflow_state": self._get_workflow_state,
            "linear.create_workflow_state": self._create_workflow_state,
            "linear.update_workflow_state": self._update_workflow_state,
            "linear.archive_workflow_state": self._archive_workflow_state,
            "linear.get_team": self._get_team,
            "linear.create_team": self._create_team,
            "linear.update_team": self._update_team,
            "linear.delete_team": self._delete_team,
            "linear.unarchive_team": self._unarchive_team,
            "linear.list_team_memberships": self._list_team_memberships,
            "linear.add_team_member": self._add_team_member,
            "linear.update_team_membership": self._update_team_membership,
            "linear.remove_team_member": self._remove_team_member,
            "linear.get_cycle": self._get_cycle,
            "linear.update_cycle": self._update_cycle,
            "linear.archive_cycle": self._archive_cycle,
            "linear.shift_cycles": self._shift_cycles,
            "linear.start_upcoming_cycle": self._start_upcoming_cycle,
            "linear.delete_project": self._delete_project,
            "linear.unarchive_project": self._unarchive_project,
            "linear.add_project_label": self._add_project_label,
            "linear.remove_project_label": self._remove_project_label,
            "linear.search_projects": self._search_projects,
            "linear.list_project_labels": self._list_project_labels,
            "linear.get_project_label": self._get_project_label,
            "linear.create_project_label": self._create_project_label,
            "linear.update_project_label": self._update_project_label,
            "linear.delete_project_label": self._delete_project_label,
            "linear.retire_project_label": self._retire_project_label,
            "linear.restore_project_label": self._restore_project_label,
            "linear.get_project_milestone": self._get_project_milestone,
            "linear.create_project_milestone": self._create_project_milestone,
            "linear.update_project_milestone": self._update_project_milestone,
            "linear.delete_project_milestone": self._delete_project_milestone,
            "linear.list_project_updates": self._list_project_updates,
            "linear.get_project_update": self._get_project_update,
            "linear.create_project_update": self._create_project_update,
            "linear.update_project_update": self._update_project_update,
            "linear.archive_project_update": self._archive_project_update,
            "linear.unarchive_project_update": self._unarchive_project_update,
            "linear.list_project_relations": self._list_project_relations,
            "linear.delete_project_relation": self._delete_project_relation,
            "linear.list_project_statuses": self._list_project_statuses,
            "linear.get_project_status": self._get_project_status,
            "linear.create_project_status": self._create_project_status,
            "linear.update_project_status": self._update_project_status,
            "linear.archive_project_status": self._archive_project_status,
            "linear.unarchive_project_status": self._unarchive_project_status,
            "linear.get_document": self._get_document,
            "linear.create_document": self._create_document,
            "linear.update_document": self._update_document,
            "linear.delete_document": self._delete_document,
            "linear.unarchive_document": self._unarchive_document,
            "linear.search_documents": self._search_documents,
            "linear.list_initiatives": self._list_initiatives,
            "linear.get_initiative": self._get_initiative,
            "linear.create_initiative": self._create_initiative,
            "linear.update_initiative": self._update_initiative,
            "linear.archive_initiative": self._archive_initiative,
            "linear.unarchive_initiative": self._unarchive_initiative,
            "linear.delete_initiative": self._delete_initiative,
            "linear.list_initiative_projects": self._list_initiative_projects,
            "linear.add_project_to_initiative": self._add_project_to_initiative,
            "linear.remove_project_from_initiative": (
                self._remove_project_from_initiative
            ),
            "linear.list_initiative_updates": self._list_initiative_updates,
            "linear.get_initiative_update": self._get_initiative_update,
            "linear.create_initiative_update": self._create_initiative_update,
            "linear.update_initiative_update": self._update_initiative_update,
            "linear.archive_initiative_update": self._archive_initiative_update,
            "linear.unarchive_initiative_update": self._unarchive_initiative_update,
            "linear.get_attachment": self._get_attachment,
            "linear.update_attachment": self._update_attachment,
            "linear.list_attachments_for_url": self._list_attachments_for_url,
            "linear.link_url_to_issue": self._link_url_to_issue,
            "linear.get_organization": self._get_organization,
            "linear.get_rate_limit_status": self._get_rate_limit_status,
            "linear.semantic_search": self._semantic_search,
            "linear.list_notifications": self._list_notifications,
            "linear.list_inbox_notifications": self._list_inbox_notifications,
            "linear.get_notification": self._get_notification,
            "linear.update_notification": self._update_notification,
            "linear.archive_notification": self._archive_notification,
            "linear.unarchive_notification": self._unarchive_notification,
            "linear.archive_notifications": self._archive_notifications,
            "linear.mark_notifications_read": self._mark_notifications_read,
            "linear.mark_notifications_unread": self._mark_notifications_unread,
            "linear.snooze_notifications": self._snooze_notifications,
            "linear.unsnooze_notifications": self._unsnooze_notifications,
            "linear.list_notification_subscriptions": self._list_notification_subscriptions,
            "linear.get_notification_subscription": self._get_notification_subscription,
            "linear.create_notification_subscription": self._create_notification_subscription,
            "linear.update_notification_subscription": self._update_notification_subscription,
            "linear.list_custom_views": self._list_custom_views,
            "linear.get_custom_view": self._get_custom_view,
            "linear.list_custom_view_issues": self._list_custom_view_issues,
            "linear.custom_view_has_subscribers": self._custom_view_has_subscribers,
            "linear.create_custom_view": self._create_custom_view,
            "linear.update_custom_view": self._update_custom_view,
            "linear.delete_custom_view": self._delete_custom_view,
            "linear.list_favorites": self._list_favorites,
            "linear.get_favorite": self._get_favorite,
            "linear.create_favorite": self._create_favorite,
            "linear.update_favorite": self._update_favorite,
            "linear.delete_favorite": self._delete_favorite,
            "linear.list_templates": self._list_templates,
            "linear.get_template": self._get_template,
            "linear.create_template": self._create_template,
            "linear.update_template": self._update_template,
            "linear.delete_template": self._delete_template,
            "linear.list_emojis": self._list_emojis,
            "linear.get_emoji": self._get_emoji,
            "linear.create_emoji": self._create_emoji,
            "linear.delete_emoji": self._delete_emoji,
            "linear.list_initiative_labels": self._list_initiative_labels,
            "linear.get_initiative_label": self._get_initiative_label,
            "linear.create_initiative_label": self._create_initiative_label,
            "linear.update_initiative_label": self._update_initiative_label,
            "linear.delete_initiative_label": self._delete_initiative_label,
            "linear.retire_initiative_label": self._retire_initiative_label,
            "linear.restore_initiative_label": self._restore_initiative_label,
            "linear.add_initiative_label": self._add_initiative_label,
            "linear.remove_initiative_label": self._remove_initiative_label,
            "linear.list_initiative_relations": self._list_initiative_relations,
            "linear.get_initiative_relation": self._get_initiative_relation,
            "linear.create_initiative_relation": self._create_initiative_relation,
            "linear.update_initiative_relation": self._update_initiative_relation,
            "linear.delete_initiative_relation": self._delete_initiative_relation,
            "linear.get_initiative_project_link": self._get_initiative_project_link,
            "linear.reorder_initiative_project": self._reorder_initiative_project,
            "linear.remind_initiative_update": self._remind_initiative_update,
            "linear.remind_project_update": self._remind_project_update,
            "linear.share_issue": self._share_issue,
            "linear.unshare_issue": self._unshare_issue,
            "linear.disable_issue_sync": self._disable_issue_sync,
            "linear.disable_project_sync": self._disable_project_sync,
            "linear.find_issues_by_figma_file": self._find_issues_by_figma_file,
            "linear.list_all_comments": self._list_all_comments,
            "linear.create_update_comment": self._create_update_comment,
            "linear.create_document_comment": self._create_document_comment,
            "linear.list_administrable_teams": self._list_administrable_teams,
            "linear.delete_team_cycles": self._delete_team_cycles,
            "linear.get_document_history": self._get_document_history,
            "linear.get_user_settings": self._get_user_settings,
            "linear.update_user_settings": self._update_user_settings,
            "linear.update_user": self._update_user,
            "linear.list_webhooks": self._list_webhooks,
            "linear.get_webhook": self._get_webhook,
            "linear.create_webhook": self._create_webhook,
            "linear.update_webhook": self._update_webhook,
            "linear.delete_webhook": self._delete_webhook,
            "linear.list_audit_entries": self._list_audit_entries,
            "linear.list_audit_entry_types": self._list_audit_entry_types,
            "linear.list_organization_invites": self._list_organization_invites,
            "linear.get_organization_invite": self._get_organization_invite,
            "linear.create_organization_invite": self._create_organization_invite,
            "linear.update_organization_invite": self._update_organization_invite,
            "linear.delete_organization_invite": self._delete_organization_invite,
            "linear.resend_organization_invite": self._resend_organization_invite,
            "linear.change_user_role": self._change_user_role,
            "linear.suspend_user": self._suspend_user,
            "linear.unsuspend_user": self._unsuspend_user,
            "linear.list_customers": self._list_customers,
            "linear.get_customer": self._get_customer,
            "linear.create_customer": self._create_customer,
            "linear.update_customer": self._update_customer,
            "linear.upsert_customer": self._upsert_customer,
            "linear.merge_customers": self._merge_customers,
            "linear.unsync_customer": self._unsync_customer,
            "linear.delete_customer": self._delete_customer,
            "linear.list_customer_needs": self._list_customer_needs,
            "linear.get_customer_need": self._get_customer_need,
            "linear.create_customer_need": self._create_customer_need,
            "linear.create_customer_need_from_attachment": (
                self._create_customer_need_from_attachment
            ),
            "linear.update_customer_need": self._update_customer_need,
            "linear.archive_customer_need": self._archive_customer_need,
            "linear.unarchive_customer_need": self._unarchive_customer_need,
            "linear.delete_customer_need": self._delete_customer_need,
            "linear.list_customer_statuses": self._list_customer_statuses,
            "linear.get_customer_status": self._get_customer_status,
            "linear.create_customer_status": self._create_customer_status,
            "linear.update_customer_status": self._update_customer_status,
            "linear.delete_customer_status": self._delete_customer_status,
            "linear.list_customer_tiers": self._list_customer_tiers,
            "linear.get_customer_tier": self._get_customer_tier,
            "linear.create_customer_tier": self._create_customer_tier,
            "linear.update_customer_tier": self._update_customer_tier,
            "linear.delete_customer_tier": self._delete_customer_tier,
            "linear.list_release_pipelines": self._list_release_pipelines,
            "linear.get_release_pipeline": self._get_release_pipeline,
            "linear.create_release_pipeline": self._create_release_pipeline,
            "linear.update_release_pipeline": self._update_release_pipeline,
            "linear.archive_release_pipeline": self._archive_release_pipeline,
            "linear.unarchive_release_pipeline": self._unarchive_release_pipeline,
            "linear.delete_release_pipeline": self._delete_release_pipeline,
            "linear.list_release_stages": self._list_release_stages,
            "linear.get_release_stage": self._get_release_stage,
            "linear.create_release_stage": self._create_release_stage,
            "linear.update_release_stage": self._update_release_stage,
            "linear.archive_release_stage": self._archive_release_stage,
            "linear.unarchive_release_stage": self._unarchive_release_stage,
            "linear.list_releases": self._list_releases,
            "linear.search_releases": self._search_releases,
            "linear.get_release": self._get_release,
            "linear.list_release_issues": self._list_release_issues,
            "linear.create_release": self._create_release,
            "linear.update_release": self._update_release,
            "linear.update_release_by_pipeline": self._update_release_by_pipeline,
            "linear.complete_release": self._complete_release,
            "linear.sync_release": self._sync_release,
            "linear.archive_release": self._archive_release,
            "linear.unarchive_release": self._unarchive_release,
            "linear.delete_release": self._delete_release,
            "linear.list_release_notes": self._list_release_notes,
            "linear.get_release_note": self._get_release_note,
            "linear.create_release_note": self._create_release_note,
            "linear.update_release_note": self._update_release_note,
            "linear.delete_release_note": self._delete_release_note,
            "linear.list_issue_releases": self._list_issue_releases,
            "linear.list_issue_release_links": self._list_issue_release_links,
            "linear.get_issue_release_link": self._get_issue_release_link,
            "linear.add_issue_to_release": self._add_issue_to_release,
            "linear.remove_issue_from_release": self._remove_issue_from_release,
            "linear.list_time_schedules": self._list_time_schedules,
            "linear.get_time_schedule": self._get_time_schedule,
            "linear.create_time_schedule": self._create_time_schedule,
            "linear.update_time_schedule": self._update_time_schedule,
            "linear.upsert_external_time_schedule": (
                self._upsert_external_time_schedule
            ),
            "linear.refresh_time_schedule": self._refresh_time_schedule,
            "linear.delete_time_schedule": self._delete_time_schedule,
            "linear.list_triage_responsibilities": self._list_triage_responsibilities,
            "linear.get_triage_responsibility": self._get_triage_responsibility,
            "linear.create_triage_responsibility": self._create_triage_responsibility,
            "linear.update_triage_responsibility": self._update_triage_responsibility,
            "linear.delete_triage_responsibility": self._delete_triage_responsibility,
            "linear.list_git_automations": self._list_git_automations,
            "linear.create_git_automation": self._create_git_automation,
            "linear.update_git_automation": self._update_git_automation,
            "linear.delete_git_automation": self._delete_git_automation,
            "linear.create_git_target_branch": self._create_git_target_branch,
            "linear.update_git_target_branch": self._update_git_target_branch,
            "linear.delete_git_target_branch": self._delete_git_target_branch,
            "linear.list_email_intake_addresses": self._list_email_intake_addresses,
            "linear.get_email_intake_address": self._get_email_intake_address,
            "linear.create_email_intake_address": self._create_email_intake_address,
            "linear.update_email_intake_address": self._update_email_intake_address,
            "linear.rotate_email_intake_address": self._rotate_email_intake_address,
            "linear.refresh_email_intake_domain": self._refresh_email_intake_domain,
            "linear.delete_email_intake_address": self._delete_email_intake_address,
            "linear.list_external_links": self._list_external_links,
            "linear.get_external_link": self._get_external_link,
            "linear.create_external_link": self._create_external_link,
            "linear.update_external_link": self._update_external_link,
            "linear.delete_external_link": self._delete_external_link,
            "linear.list_all_team_memberships": self._list_all_team_memberships,
            "linear.list_sla_configurations": self._list_sla_configurations,
            "linear.link_github_pr_to_issue": self._link_github_pr_to_issue,
            "linear.link_github_issue_to_issue": self._link_github_issue_to_issue,
            "linear.link_gitlab_mr_to_issue": self._link_gitlab_mr_to_issue,
            "linear.link_jira_issue_to_issue": self._link_jira_issue_to_issue,
            "linear.link_slack_message_to_issue": self._link_slack_message_to_issue,
            "linear.link_discord_message_to_issue": self._link_discord_message_to_issue,
            "linear.link_front_conversation_to_issue": self._link_front_conversation_to_issue,
            "linear.link_intercom_conversation_to_issue": self._link_intercom_conversation_to_issue,
            "linear.link_zendesk_ticket_to_issue": self._link_zendesk_ticket_to_issue,
            "linear.link_salesforce_case_to_issue": self._link_salesforce_case_to_issue,
            "linear.sync_attachment_to_slack": self._sync_attachment_to_slack,
            "linear.list_all_attachments": self._list_all_attachments,
            "linear.get_project_relation": self._get_project_relation,
            "linear.create_project_relation": self._create_project_relation,
            "linear.update_project_relation": self._update_project_relation,
            "linear.list_external_users": self._list_external_users,
            "linear.get_external_user": self._get_external_user,
            "linear.set_notification_channel": self._set_notification_channel,
            "linear.resend_organization_invite_by_email": (
                self._resend_organization_invite_by_email
            ),
            "linear.update_organization": self._update_organization,
            "linear.export_workspace_csv": self._export_workspace_csv,
            "linear.list_sessions": self._list_sessions,
            "linear.list_user_sessions": self._list_user_sessions,
            "linear.revoke_user_session": self._revoke_user_session,
            "linear.revoke_all_user_sessions": self._revoke_all_user_sessions,
            "linear.list_quotas": self._list_quotas,
            "linear.list_usage_alerts": self._list_usage_alerts,
            "linear.get_usage_alert": self._get_usage_alert,
            "linear.list_integrations": self._list_integrations,
            "linear.get_integration": self._get_integration,
            "linear.check_integration_scopes": self._check_integration_scopes,
            "linear.archive_integration": self._archive_integration,
            "linear.delete_integration": self._delete_integration,
            "linear.list_integration_templates": self._list_integration_templates,
            "linear.get_integration_template": self._get_integration_template,
            "linear.create_integration_template": self._create_integration_template,
            "linear.delete_integration_template": self._delete_integration_template,
            "linear.list_templates_for_integration": (
                self._list_templates_for_integration
            ),
            "linear.get_integration_settings": self._get_integration_settings,
            "linear.create_integration_settings": self._create_integration_settings,
            "linear.update_integration_settings": self._update_integration_settings,
            "linear.list_agent_skills": self._list_agent_skills,
            "linear.get_agent_skill": self._get_agent_skill,
            "linear.create_agent_skill": self._create_agent_skill,
            "linear.update_agent_skill": self._update_agent_skill,
            "linear.delete_agent_skill": self._delete_agent_skill,
            "linear.list_agent_sessions": self._list_agent_sessions,
            "linear.get_agent_session": self._get_agent_session,
            "linear.list_agent_activities": self._list_agent_activities,
            "linear.get_agent_activity": self._get_agent_activity,
            "linear.list_all_issue_relations": self._list_all_issue_relations,
            "linear.list_all_workflow_states": self._list_all_workflow_states,
            "linear.update_inbox_notification": self._update_inbox_notification,
            "linear.get_dependency_package_metadata": (
                self._get_dependency_package_metadata
            ),
            "linear.disconnect_external_user": self._disconnect_external_user,
            "linear.request_integration": self._request_integration,
            "linear.list_archived_integrations": self._list_archived_integrations,
            "linear.refresh_github_import": self._refresh_github_import,
            "linear.remove_github_code_access": self._remove_github_code_access,
            "linear.test_gitlab_connection": self._test_gitlab_connection,
            "linear.set_gitlab_token_rotation": self._set_gitlab_token_rotation,
            "linear.rotate_gitlab_token": self._rotate_gitlab_token,
            "linear.refresh_slack_team_name": self._refresh_slack_team_name,
            "linear.refresh_google_sheets": self._refresh_google_sheets,
            "linear.disconnect_intercom": self._disconnect_intercom,
            "linear.unlink_user_identity_provider": (
                self._unlink_user_identity_provider
            ),
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # ── HTTP plumbing ─────────────────────────────────────────────

    def _auth_header(self, credentials: dict) -> str:
        # OAuth access tokens go under access_token and use "Bearer" prefix.
        # Personal API keys go under api_key and use the raw value (no prefix).
        if credentials.get("access_token"):
            return f"Bearer {credentials['access_token']}"
        if credentials.get("api_key"):
            return credentials["api_key"]
        raise ExecutionError(INVALID_TOKEN, "missing access_token or api_key")

    def _graphql(
        self,
        query: str,
        credentials: dict,
        variables: Optional[dict] = None,
    ) -> dict:
        headers = {
            "Authorization": self._auth_header(credentials),
            "Content-Type": "application/json",
        }
        body: dict = {"query": query}
        if variables is not None:
            body["variables"] = variables

        http = self._http_factory()
        resp = http.post(API_URL, headers=headers, json=body)
        data = resp.json()

        if "errors" in data and data["errors"]:
            err = data["errors"][0]
            err_msg = err.get("message", "unknown error")
            extensions = err.get("extensions") or {}
            code = (extensions.get("code") or "").lower()
            err_type = (extensions.get("type") or "").lower()
            lowered = err_msg.lower()

            if (
                code in {"authentication_error", "unauthenticated"}
                or "authentication" in lowered
            ):
                raise ExecutionError(INVALID_TOKEN, err_msg)
            if (
                code == "ratelimited"
                or err_type == "ratelimited"
                or "rate limit" in lowered
            ):
                raise ExecutionError(RATE_LIMITED, err_msg, retryable=True)
            if code in {"entity_not_found", "not_found"} or "not found" in lowered:
                raise ExecutionError(NOT_FOUND, err_msg)
            raise ExecutionError(UPSTREAM_ERROR, err_msg)

        return data.get("data", {})

    def _fetch(
        self, field: str, selection: str, entity_id: str, credentials: dict
    ) -> dict:
        query = f"query ($id: String!) {{ {field}(id: $id) {{ {selection} }} }}"
        data = self._graphql(query, credentials, variables={"id": entity_id})
        entity = data.get(field)
        if not entity:
            raise ExecutionError(NOT_FOUND, f"{field} {entity_id} not found")
        return entity

    def _paged(
        self, query: str, credentials: dict, variables: dict, path: list
    ) -> tuple:
        node = self._graphql(query, credentials, variables=variables)
        for key in path[:-1]:
            node = node.get(key)
            if not node:
                raise ExecutionError(NOT_FOUND, f"{key} not found")
        conn = node.get(path[-1]) or {}
        return conn.get("nodes", []), conn.get("pageInfo") or {}

    def _mutate(
        self,
        op: str,
        arg_types: dict,
        selection: str,
        variables: dict,
        credentials: dict,
    ) -> dict:
        decl = ", ".join(f"${name}: {typ}" for name, typ in arg_types.items())
        call = ", ".join(f"{name}: ${name}" for name in arg_types)
        mutation = f"mutation ({decl}) {{ {op}({call}) {{ success {selection} }} }}"
        data = self._graphql(mutation, credentials, variables=variables)
        result = data.get(op) or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, f"{op} returned success=false")
        return result

    def _mutate_by_id(
        self, op: str, entity_id: str, credentials: dict, selection: str = ""
    ) -> dict:
        return self._mutate(
            op, {"id": "String!"}, selection, {"id": entity_id}, credentials
        )

    # ── Capabilities ──────────────────────────────────────────────

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($first: Int!, $after: String) {
                teams(first: $first, after: $after) {
                    nodes {
                        id key name description
                        private timezone
                        organization { id name urlKey }
                    }
                    pageInfo { hasNextPage endCursor }
                }
            }
        """
        teams, page_info = self._paged(
            query, credentials, _page_vars(params, 50), ["teams"]
        )
        return {"teams": teams, "page_info": page_info}

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        variables = _page_vars(params, 50)
        team_id = params.get("team_id")

        if team_id:
            query = """
                query ($team_id: String!, $first: Int!, $after: String) {
                    team(id: $team_id) {
                        projects(first: $first, after: $after) {
                            nodes {
                                id name description state
                                progress startDate targetDate
                                lead { id name email }
                            }
                            pageInfo { hasNextPage endCursor }
                        }
                    }
                }
            """
            variables["team_id"] = team_id
            data = self._graphql(query, credentials, variables=variables)
            team = data.get("team")
            if not team:
                raise ExecutionError(NOT_FOUND, f"team {team_id} not found")
            conn = team.get("projects") or {}
            return {
                "projects": conn.get("nodes", []),
                "page_info": conn.get("pageInfo") or {},
            }

        query = """
            query ($first: Int!, $after: String) {
                projects(first: $first, after: $after) {
                    nodes {
                        id name description state
                        progress startDate targetDate
                        lead { id name email }
                    }
                    pageInfo { hasNextPage endCursor }
                }
            }
        """
        projects, page_info = self._paged(query, credentials, variables, ["projects"])
        return {"projects": projects, "page_info": page_info}

    def _list_issues(self, params: dict, credentials: dict) -> dict:
        team_id = params.get("team_id")
        project_id = params.get("project_id")
        state_id = params.get("state_id")
        assignee_id = params.get("assignee_id")

        filt: dict = {}
        if team_id:
            filt["team"] = {"id": {"eq": team_id}}
        if project_id:
            filt["project"] = {"id": {"eq": project_id}}
        if state_id:
            filt["state"] = {"id": {"eq": state_id}}
        if assignee_id:
            filt["assignee"] = {"id": {"eq": assignee_id}}
        if params.get("cycle_id"):
            filt["cycle"] = {"id": {"eq": params["cycle_id"]}}
        if params.get("parent_id"):
            filt["parent"] = {"id": {"eq": params["parent_id"]}}
        if params.get("label_id"):
            filt["labels"] = {"some": {"id": {"eq": params["label_id"]}}}

        query = """
            query ($filter: IssueFilter, $first: Int!, $after: String) {
                issues(filter: $filter, first: $first, after: $after) {
                    nodes {
                        id identifier title description priority
                        url branchName
                        createdAt updatedAt completedAt dueDate
                        state { id name type color }
                        team { id key name }
                        project { id name }
                        assignee { id name email }
                        creator { id name }
                        labels { nodes { id name color } }
                        parent { id identifier }
                        cycle { id number name }
                    }
                    pageInfo { hasNextPage endCursor }
                }
            }
        """
        variables = _page_vars(params, 25)
        if filt:
            variables["filter"] = filt
        issues, page_info = self._paged(query, credentials, variables, ["issues"])
        return {
            "issues": [_annotate_priority(i) for i in issues],
            "page_info": page_info,
        }

    def _get_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id") or params.get("id_or_identifier")
        if not issue_id:
            raise ExecutionError(BAD_REQUEST, "issue_id is required")
        query = """
            query ($id: String!) {
                issue(id: $id) {
                    id identifier title description priority priorityLabel
                    url branchName estimate
                    createdAt updatedAt completedAt dueDate
                    state { id name type color }
                    team { id key name }
                    project { id name }
                    assignee { id name email }
                    creator { id name email }
                    labels { nodes { id name color } }
                    comments(first: 25) {
                        nodes {
                            id body createdAt
                            user { id name }
                        }
                    }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"id": issue_id})
        issue = data.get("issue")
        if not issue:
            raise ExecutionError(NOT_FOUND, f"issue {issue_id} not found")
        return {"issue": _annotate_priority(issue)}

    def _create_issue(self, params: dict, credentials: dict) -> dict:
        team_id = params.get("team_id")
        title = params.get("title")
        if not team_id or not title:
            raise ExecutionError(BAD_REQUEST, "team_id and title are required")

        input_obj = _build_input(params, _ISSUE_INPUT_FIELDS)
        input_obj["teamId"] = team_id

        mutation = """
            mutation ($input: IssueCreateInput!) {
                issueCreate(input: $input) {
                    success
                    issue {
                        id identifier title url
                        state { id name }
                        team { id key }
                        assignee { id name }
                        createdAt
                    }
                }
            }
        """
        data = self._graphql(mutation, credentials, variables={"input": input_obj})
        result = data.get("issueCreate") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "issueCreate returned success=false")
        return {"issue": result.get("issue", {})}

    def _update_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        if not issue_id:
            raise ExecutionError(BAD_REQUEST, "issue_id is required")

        update = _build_input(
            params,
            {
                **_ISSUE_INPUT_FIELDS,
                "team_id": "teamId",
                "added_label_ids": "addedLabelIds",
                "removed_label_ids": "removedLabelIds",
            },
        )

        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )

        mutation = """
            mutation ($id: String!, $input: IssueUpdateInput!) {
                issueUpdate(id: $id, input: $input) {
                    success
                    issue {
                        id identifier title url
                        state { id name }
                        assignee { id name }
                        updatedAt
                    }
                }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"id": issue_id, "input": update}
        )
        result = data.get("issueUpdate") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "issueUpdate returned success=false")
        return {"issue": result.get("issue", {})}

    def _list_workflow_states(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        query = """
            query ($team_id: String!, $first: Int!, $after: String) {
                team(id: $team_id) {
                    states(first: $first, after: $after) {
                        nodes { id name type color position description }
                        pageInfo { hasNextPage endCursor }
                    }
                }
            }
        """
        variables = {**_page_vars(params, 50), "team_id": params["team_id"]}
        states, page_info = self._paged(
            query, credentials, variables, ["team", "states"]
        )
        return {"workflow_states": states, "page_info": page_info}

    def _list_users(self, params: dict, credentials: dict) -> dict:
        include_inactive = bool(
            params.get("include_archived") or params.get("include_disabled")
        )
        query = """
            query (
                $filter: UserFilter, $first: Int!, $after: String,
                $includeDisabled: Boolean, $includeArchived: Boolean
            ) {
                users(
                    filter: $filter, first: $first, after: $after,
                    includeDisabled: $includeDisabled, includeArchived: $includeArchived
                ) {
                    nodes {
                        id name displayName email active admin
                        avatarUrl
                    }
                    pageInfo { hasNextPage endCursor }
                }
            }
        """
        variables = _page_vars(params, 50)
        if include_inactive:
            variables["includeDisabled"] = True
            variables["includeArchived"] = True
        else:
            variables["filter"] = {"active": {"eq": True}}
        users, page_info = self._paged(query, credentials, variables, ["users"])
        return {"users": users, "page_info": page_info}

    def _create_comment(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        body = params.get("body")
        if not issue_id or not body:
            raise ExecutionError(BAD_REQUEST, "issue_id and body are required")
        mutation = """
            mutation ($input: CommentCreateInput!) {
                commentCreate(input: $input) {
                    success
                    comment {
                        id body createdAt
                        user { id name }
                        issue { id identifier }
                    }
                }
            }
        """
        input_obj: dict = {"issueId": issue_id, "body": body}
        if params.get("parent_id"):
            input_obj["parentId"] = params["parent_id"]
        data = self._graphql(mutation, credentials, variables={"input": input_obj})
        result = data.get("commentCreate") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "commentCreate returned success=false")
        return {"comment": result.get("comment", {})}

    def _search_issues(self, params: dict, credentials: dict) -> dict:
        term = params.get("term") or params.get("query")
        if not term:
            raise ExecutionError(BAD_REQUEST, "term is required")
        first = params.get("limit") or params.get("first") or 25
        team_id = params.get("team_id")

        query = """
            query (
                $term: String!, $teamId: String, $first: Int!, $after: String,
                $includeArchived: Boolean
            ) {
                searchIssues(
                    term: $term, teamId: $teamId, first: $first, after: $after,
                    includeArchived: $includeArchived
                ) {
                    nodes {
                        id identifier title url priority
                        state { id name type }
                        team { id key }
                        assignee { id name }
                        createdAt updatedAt
                    }
                    pageInfo { hasNextPage endCursor }
                }
            }
        """
        variables: dict = {"term": term, "first": first}
        if team_id:
            variables["teamId"] = team_id
        if params.get("after"):
            variables["after"] = params["after"]
        if "include_archived" in params:
            variables["includeArchived"] = params["include_archived"]
        issues, page_info = self._paged(query, credentials, variables, ["searchIssues"])
        return {
            "issues": [_annotate_priority(i) for i in issues],
            "page_info": page_info,
        }

    # ── Viewer ────────────────────────────────────────────────────

    def _viewer(self, params: dict, credentials: dict) -> dict:
        query = """
            query { viewer { id email name displayName admin } }
        """
        data = self._graphql(query, credentials)
        return {"viewer": data.get("viewer") or {}}

    # ── Project mutations ────────────────────────────────────────

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        query = """
            query ($id: String!) {
                project(id: $id) {
                    id name description state progress startDate targetDate
                    lead { id name email }
                    teams(first: 50) { nodes { id key name } }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"id": project_id})
        project = data.get("project")
        if not project:
            raise ExecutionError(NOT_FOUND, f"project {project_id} not found")
        return {"project": project}

    def _project_status_for_state(self, state: str, credentials: dict) -> str:
        query = "query { projectStatuses(first: 100) { nodes { id type } } }"
        statuses, _ = self._paged(query, credentials, {}, ["projectStatuses"])
        wanted = str(state).lower()
        for status in statuses:
            if (status.get("type") or "").lower() == wanted:
                return status["id"]
        raise ExecutionError(BAD_REQUEST, f"no project status of type {state}")

    def _create_project(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        team_ids = params.get("team_ids")
        if not name or not team_ids:
            raise ExecutionError(BAD_REQUEST, "name and team_ids are required")
        input_obj: dict = {"name": name, "teamIds": team_ids}
        if "description" in params:
            input_obj["description"] = params["description"]
        if "lead_id" in params:
            input_obj["leadId"] = params["lead_id"]
        if "target_date" in params:
            input_obj["targetDate"] = params["target_date"]
        input_obj.update(
            _build_input(
                params,
                {
                    "status_id": "statusId",
                    "start_date": "startDate",
                    "priority": "priority",
                    "label_ids": "labelIds",
                    "member_ids": "memberIds",
                    "content": "content",
                    "icon": "icon",
                    "color": "color",
                },
            )
        )
        if "state" in params and "statusId" not in input_obj:
            input_obj["statusId"] = self._project_status_for_state(
                params["state"], credentials
            )
        mutation = """
            mutation ($input: ProjectCreateInput!) {
                projectCreate(input: $input) {
                    success
                    project { id name state }
                }
            }
        """
        data = self._graphql(mutation, credentials, variables={"input": input_obj})
        result = data.get("projectCreate") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "projectCreate returned success=false")
        return {"project": result.get("project", {})}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        update: dict = {}
        if "name" in params:
            update["name"] = params["name"]
        if "description" in params:
            update["description"] = params["description"]
        if "lead_id" in params:
            update["leadId"] = params["lead_id"]
        if "target_date" in params:
            update["targetDate"] = params["target_date"]
        update.update(
            _build_input(
                params,
                {
                    "status_id": "statusId",
                    "start_date": "startDate",
                    "priority": "priority",
                    "label_ids": "labelIds",
                    "member_ids": "memberIds",
                    "content": "content",
                    "icon": "icon",
                    "color": "color",
                },
            )
        )
        if "state" in params and "statusId" not in update:
            update["statusId"] = self._project_status_for_state(
                params["state"], credentials
            )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        mutation = """
            mutation ($id: String!, $input: ProjectUpdateInput!) {
                projectUpdate(id: $id, input: $input) {
                    success
                    project { id name state updatedAt }
                }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"id": project_id, "input": update}
        )
        result = data.get("projectUpdate") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "projectUpdate returned success=false")
        return {"project": result.get("project", {})}

    def _archive_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        mutation = """
            mutation ($id: String!) {
                projectArchive(id: $id) { success entity { id } }
            }
        """
        data = self._graphql(mutation, credentials, variables={"id": project_id})
        result = data.get("projectArchive") or {}
        if not result.get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "projectArchive returned success=false"
            )
        return {"archived_project_id": project_id}

    # ── Issue mutations ──────────────────────────────────────────

    def _archive_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        if not issue_id:
            raise ExecutionError(BAD_REQUEST, "issue_id is required")
        mutation = """
            mutation ($id: String!) {
                issueArchive(id: $id) { success }
            }
        """
        data = self._graphql(mutation, credentials, variables={"id": issue_id})
        result = data.get("issueArchive") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "issueArchive returned success=false")
        return {"archived_issue_id": issue_id}

    def _add_label_to_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        label_id = params.get("label_id")
        if not issue_id or not label_id:
            raise ExecutionError(BAD_REQUEST, "issue_id and label_id are required")
        mutation = """
            mutation ($id: String!, $labelId: String!) {
                issueAddLabel(id: $id, labelId: $labelId) { success }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"id": issue_id, "labelId": label_id}
        )
        result = data.get("issueAddLabel") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "issueAddLabel returned success=false")
        return {"issue_id": issue_id, "label_id": label_id}

    def _remove_label_from_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        label_id = params.get("label_id")
        if not issue_id or not label_id:
            raise ExecutionError(BAD_REQUEST, "issue_id and label_id are required")
        mutation = """
            mutation ($id: String!, $labelId: String!) {
                issueRemoveLabel(id: $id, labelId: $labelId) { success }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"id": issue_id, "labelId": label_id}
        )
        result = data.get("issueRemoveLabel") or {}
        if not result.get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "issueRemoveLabel returned success=false"
            )
        return {"issue_id": issue_id, "label_id": label_id}

    def _subscribe_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        if not issue_id:
            raise ExecutionError(BAD_REQUEST, "issue_id is required")
        mutation = """
            mutation ($id: String!) {
                issueSubscribe(id: $id) { success }
            }
        """
        data = self._graphql(mutation, credentials, variables={"id": issue_id})
        result = data.get("issueSubscribe") or {}
        if not result.get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "issueSubscribe returned success=false"
            )
        return {"subscribed_issue_id": issue_id}

    def _unsubscribe_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        if not issue_id:
            raise ExecutionError(BAD_REQUEST, "issue_id is required")
        mutation = """
            mutation ($id: String!) {
                issueUnsubscribe(id: $id) { success }
            }
        """
        data = self._graphql(mutation, credentials, variables={"id": issue_id})
        result = data.get("issueUnsubscribe") or {}
        if not result.get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "issueUnsubscribe returned success=false"
            )
        return {"unsubscribed_issue_id": issue_id}

    # ── Labels ───────────────────────────────────────────────────

    def _list_labels(self, params: dict, credentials: dict) -> dict:
        variables = _page_vars(params, 50)
        team_id = params.get("team_id")
        if team_id:
            query = """
                query ($team_id: String!, $first: Int!, $after: String) {
                    team(id: $team_id) {
                        labels(first: $first, after: $after) {
                            nodes { id name color description }
                            pageInfo { hasNextPage endCursor }
                        }
                    }
                }
            """
            variables["team_id"] = team_id
            path = ["team", "labels"]
        else:
            query = """
                query ($first: Int!, $after: String) {
                    issueLabels(first: $first, after: $after) {
                        nodes { id name color description }
                        pageInfo { hasNextPage endCursor }
                    }
                }
            """
            path = ["issueLabels"]
        labels, page_info = self._paged(query, credentials, variables, path)
        return {"labels": labels, "page_info": page_info}

    def _create_label(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        input_obj: dict = {"name": name}
        if "team_id" in params:
            input_obj["teamId"] = params["team_id"]
        if "color" in params:
            input_obj["color"] = params["color"]
        if "description" in params:
            input_obj["description"] = params["description"]
        input_obj.update(
            _build_input(params, {"parent_id": "parentId", "is_group": "isGroup"})
        )
        mutation = """
            mutation ($input: IssueLabelCreateInput!) {
                issueLabelCreate(input: $input) {
                    success
                    issueLabel { id name color }
                }
            }
        """
        data = self._graphql(mutation, credentials, variables={"input": input_obj})
        result = data.get("issueLabelCreate") or {}
        if not result.get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "issueLabelCreate returned success=false"
            )
        return {"label": result.get("issueLabel", {})}

    # ── Users ────────────────────────────────────────────────────

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id")
        if not user_id:
            raise ExecutionError(BAD_REQUEST, "user_id is required")
        query = """
            query ($id: String!) {
                user(id: $id) {
                    id name displayName email active admin avatarUrl
                }
            }
        """
        data = self._graphql(query, credentials, variables={"id": user_id})
        user = data.get("user")
        if not user:
            raise ExecutionError(NOT_FOUND, f"user {user_id} not found")
        return {"user": user}

    # ── Cycles / milestones / documents ──────────────────────────

    def _list_cycles(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        query = """
            query ($team_id: String!, $first: Int!, $after: String) {
                team(id: $team_id) {
                    cycles(first: $first, after: $after) {
                        nodes { id name number startsAt endsAt }
                        pageInfo { hasNextPage endCursor }
                    }
                }
            }
        """
        variables = {**_page_vars(params, 50), "team_id": params["team_id"]}
        cycles, page_info = self._paged(
            query, credentials, variables, ["team", "cycles"]
        )
        return {"cycles": cycles, "page_info": page_info}

    def _list_project_milestones(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = """
            query ($id: String!, $first: Int!, $after: String) {
                project(id: $id) {
                    projectMilestones(first: $first, after: $after) {
                        nodes { id name description targetDate }
                        pageInfo { hasNextPage endCursor }
                    }
                }
            }
        """
        variables = {**_page_vars(params, 50), "id": params["project_id"]}
        milestones, page_info = self._paged(
            query, credentials, variables, ["project", "projectMilestones"]
        )
        return {"milestones": milestones, "page_info": page_info}

    def _list_documents(self, params: dict, credentials: dict) -> dict:
        variables = _page_vars(params, 50)
        project_id = params.get("project_id")
        if project_id:
            query = """
                query ($id: String!, $first: Int!, $after: String) {
                    project(id: $id) {
                        documents(first: $first, after: $after) {
                            nodes { id title icon createdAt updatedAt }
                            pageInfo { hasNextPage endCursor }
                        }
                    }
                }
            """
            variables["id"] = project_id
            path = ["project", "documents"]
        else:
            query = """
                query ($first: Int!, $after: String) {
                    documents(first: $first, after: $after) {
                        nodes { id title icon createdAt updatedAt }
                        pageInfo { hasNextPage endCursor }
                    }
                }
            """
            path = ["documents"]
        docs, page_info = self._paged(query, credentials, variables, path)
        return {"documents": docs, "page_info": page_info}

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id")
        query = """
            query ($id: String!, $first: Int!, $after: String) {
                issue(id: $id) {
                    comments(first: $first, after: $after) {
                        nodes {
                            id body createdAt updatedAt
                            user { id name }
                        }
                        pageInfo { hasNextPage endCursor }
                    }
                }
            }
        """
        variables = {**_page_vars(params, 50), "id": params["issue_id"]}
        comments, page_info = self._paged(
            query, credentials, variables, ["issue", "comments"]
        )
        return {"comments": comments, "page_info": page_info}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = params.get("comment_id")
        body = params.get("body")
        if not comment_id or not body:
            raise ExecutionError(BAD_REQUEST, "comment_id and body are required")
        mutation = """
            mutation ($id: String!, $input: CommentUpdateInput!) {
                commentUpdate(id: $id, input: $input) {
                    success
                    comment { id body updatedAt }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"id": comment_id, "input": {"body": body}},
        )
        result = data.get("commentUpdate") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "commentUpdate returned success=false")
        return {"comment": result.get("comment", {})}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = params.get("comment_id")
        if not comment_id:
            raise ExecutionError(BAD_REQUEST, "comment_id is required")
        mutation = """
            mutation ($id: String!) {
                commentDelete(id: $id) { success }
            }
        """
        data = self._graphql(mutation, credentials, variables={"id": comment_id})
        result = data.get("commentDelete") or {}
        if not result.get("success"):
            raise ExecutionError(UPSTREAM_ERROR, "commentDelete returned success=false")
        return {"deleted_comment_id": comment_id}

    # ── Attachments ──────────────────────────────────────────────

    def _list_attachments(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id")
        query = """
            query ($id: String!, $first: Int!, $after: String) {
                issue(id: $id) {
                    attachments(first: $first, after: $after) {
                        nodes {
                            id title url subtitle createdAt updatedAt
                        }
                        pageInfo { hasNextPage endCursor }
                    }
                }
            }
        """
        variables = {**_page_vars(params, 50), "id": params["issue_id"]}
        atts, page_info = self._paged(
            query, credentials, variables, ["issue", "attachments"]
        )
        return {"attachments": atts, "page_info": page_info}

    def _create_attachment(self, params: dict, credentials: dict) -> dict:
        issue_id = params.get("issue_id")
        url = params.get("url")
        title = params.get("title")
        if not issue_id or not url or not title:
            raise ExecutionError(BAD_REQUEST, "issue_id, url, and title are required")
        input_obj: dict = {"issueId": issue_id, "url": url, "title": title}
        if "subtitle" in params:
            input_obj["subtitle"] = params["subtitle"]
        if "icon_url" in params:
            input_obj["iconUrl"] = params["icon_url"]
        if "metadata" in params:
            input_obj["metadata"] = params["metadata"]
        mutation = """
            mutation ($input: AttachmentCreateInput!) {
                attachmentCreate(input: $input) {
                    success
                    attachment { id title url }
                }
            }
        """
        data = self._graphql(mutation, credentials, variables={"input": input_obj})
        result = data.get("attachmentCreate") or {}
        if not result.get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "attachmentCreate returned success=false"
            )
        return {"attachment": result.get("attachment", {})}

    def _delete_attachment(self, params: dict, credentials: dict) -> dict:
        attachment_id = params.get("attachment_id")
        if not attachment_id:
            raise ExecutionError(BAD_REQUEST, "attachment_id is required")
        mutation = """
            mutation ($id: String!) {
                attachmentDelete(id: $id) { success }
            }
        """
        data = self._graphql(mutation, credentials, variables={"id": attachment_id})
        result = data.get("attachmentDelete") or {}
        if not result.get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "attachmentDelete returned success=false"
            )
        return {"deleted_attachment_id": attachment_id}

    # ── Issue lifecycle, batches, relations ──────────────────────

    def _unarchive_issue(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id")
        self._mutate_by_id("issueUnarchive", params["issue_id"], credentials)
        return {"unarchived_issue_id": params["issue_id"]}

    def _delete_issue(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id")
        variables: dict = {"id": params["issue_id"]}
        if "permanently_delete" in params:
            variables["permanentlyDelete"] = bool(params["permanently_delete"])
        self._mutate(
            "issueDelete",
            {"id": "String!", "permanentlyDelete": "Boolean"},
            "",
            variables,
            credentials,
        )
        return {"deleted_issue_id": params["issue_id"]}

    def _batch_create_issues(self, params: dict, credentials: dict) -> dict:
        _require(params, "issues")
        inputs = []
        for item in params["issues"]:
            if not isinstance(item, dict) or not item.get("team_id"):
                raise ExecutionError(BAD_REQUEST, "every issue needs a team_id")
            if not item.get("title"):
                raise ExecutionError(BAD_REQUEST, "every issue needs a title")
            entry = _build_input(item, _ISSUE_INPUT_FIELDS)
            entry["teamId"] = item["team_id"]
            inputs.append(entry)
        result = self._mutate(
            "issueBatchCreate",
            {"input": "IssueBatchCreateInput!"},
            f"issues {{ {_ISSUE_SUMMARY} }}",
            {"input": {"issues": inputs}},
            credentials,
        )
        return {"issues": [_annotate_priority(i) for i in result.get("issues", [])]}

    def _batch_update_issues(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_ids")
        update = _build_input(
            params,
            {
                "state_id": "stateId",
                "assignee_id": "assigneeId",
                "project_id": "projectId",
                "cycle_id": "cycleId",
                "priority": "priority",
                "estimate": "estimate",
                "due_date": "dueDate",
                "added_label_ids": "addedLabelIds",
                "removed_label_ids": "removedLabelIds",
                "project_milestone_id": "projectMilestoneId",
            },
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "issueBatchUpdate",
            {"ids": "[UUID!]!", "input": "IssueUpdateInput!"},
            f"issues {{ {_ISSUE_SUMMARY} }}",
            {"ids": params["issue_ids"], "input": update},
            credentials,
        )
        return {"issues": [_annotate_priority(i) for i in result.get("issues", [])]}

    def _set_issue_reminder(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id", "reminder_at")
        result = self._mutate(
            "issueReminder",
            {"id": "String!", "reminderAt": "DateTime!"},
            "issue { id identifier title }",
            {"id": params["issue_id"], "reminderAt": params["reminder_at"]},
            credentials,
        )
        return {
            "issue": result.get("issue") or {},
            "reminder_at": params["reminder_at"],
        }

    def _find_issue_by_branch(self, params: dict, credentials: dict) -> dict:
        _require(params, "branch_name")
        query = f"""
            query ($branchName: String!) {{
                issueVcsBranchSearch(branchName: $branchName) {{
                    {_ISSUE_SUMMARY} branchName
                }}
            }}
        """
        data = self._graphql(
            query, credentials, variables={"branchName": params["branch_name"]}
        )
        issue = data.get("issueVcsBranchSearch")
        if not issue:
            raise ExecutionError(
                NOT_FOUND, f"no issue for branch {params['branch_name']}"
            )
        return {"issue": _annotate_priority(issue)}

    def _list_issue_priorities(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            "query { issuePriorityValues { priority label } }", credentials
        )
        values = data.get("issuePriorityValues") or []
        return {"priorities": [_annotate_priority(v) for v in values]}

    def _issue_connection(
        self, params: dict, credentials: dict, field: str, selection: str
    ) -> tuple:
        _require(params, "issue_id")
        query = f"""
            query ($id: String!, $first: Int!, $after: String) {{
                issue(id: $id) {{
                    {field}(first: $first, after: $after) {{
                        nodes {{ {selection} }}
                        {_PAGE_INFO}
                    }}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        variables["id"] = params["issue_id"]
        return self._paged(query, credentials, variables, ["issue", field])

    def _list_issue_history(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._issue_connection(
            params, credentials, "history", _ISSUE_HISTORY_FIELDS
        )
        return {"history": nodes, "page_info": page_info}

    def _list_sub_issues(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._issue_connection(
            params, credentials, "children", _ISSUE_SUMMARY
        )
        return {
            "issues": [_annotate_priority(i) for i in nodes],
            "page_info": page_info,
        }

    def _list_issue_relations(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id")
        query = f"""
            query ($id: String!, $first: Int!) {{
                issue(id: $id) {{
                    relations(first: $first) {{ nodes {{ {_ISSUE_RELATION_FIELDS} }} }}
                    inverseRelations(first: $first) {{
                        nodes {{ {_ISSUE_RELATION_FIELDS} }}
                    }}
                }}
            }}
        """
        first = params.get("first") or params.get("limit") or 50
        data = self._graphql(
            query, credentials, variables={"id": params["issue_id"], "first": first}
        )
        issue = data.get("issue")
        if not issue:
            raise ExecutionError(NOT_FOUND, f"issue {params['issue_id']} not found")
        return {
            "relations": (issue.get("relations") or {}).get("nodes", []),
            "inverse_relations": (issue.get("inverseRelations") or {}).get("nodes", []),
        }

    def _get_issue_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        relation = self._fetch(
            "issueRelation", _ISSUE_RELATION_FIELDS, params["relation_id"], credentials
        )
        return {"relation": relation}

    def _create_issue_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id", "related_issue_id", "type")
        if params["type"] not in _ISSUE_RELATION_TYPES:
            raise ExecutionError(
                BAD_REQUEST, f"unsupported relation type {params['type']}"
            )
        input_obj = {
            "issueId": params["issue_id"],
            "relatedIssueId": params["related_issue_id"],
            "type": params["type"],
        }
        result = self._mutate(
            "issueRelationCreate",
            {"input": "IssueRelationCreateInput!"},
            f"issueRelation {{ {_ISSUE_RELATION_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"relation": result.get("issueRelation") or {}}

    def _update_issue_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        if "type" in params and params["type"] not in _ISSUE_RELATION_TYPES:
            raise ExecutionError(
                BAD_REQUEST, f"unsupported relation type {params['type']}"
            )
        update = _build_input(
            params,
            {
                "type": "type",
                "issue_id": "issueId",
                "related_issue_id": "relatedIssueId",
            },
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "issueRelationUpdate",
            {"id": "String!", "input": "IssueRelationUpdateInput!"},
            f"issueRelation {{ {_ISSUE_RELATION_FIELDS} }}",
            {"id": params["relation_id"], "input": update},
            credentials,
        )
        return {"relation": result.get("issueRelation") or {}}

    def _delete_issue_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        self._mutate_by_id("issueRelationDelete", params["relation_id"], credentials)
        return {"deleted_relation_id": params["relation_id"]}

    # ── Comment threads and reactions ────────────────────────────

    def _get_comment(self, params: dict, credentials: dict) -> dict:
        _require(params, "comment_id")
        selection = f"{_COMMENT_FIELDS} reactions {{ {_REACTION_FIELDS} }}"
        comment = self._fetch("comment", selection, params["comment_id"], credentials)
        return {"comment": comment}

    def _resolve_comment(self, params: dict, credentials: dict) -> dict:
        _require(params, "comment_id")
        variables: dict = {"id": params["comment_id"]}
        if params.get("resolving_comment_id"):
            variables["resolvingCommentId"] = params["resolving_comment_id"]
        result = self._mutate(
            "commentResolve",
            {"id": "String!", "resolvingCommentId": "String"},
            f"comment {{ {_COMMENT_FIELDS} }}",
            variables,
            credentials,
        )
        return {"comment": result.get("comment") or {}}

    def _unresolve_comment(self, params: dict, credentials: dict) -> dict:
        _require(params, "comment_id")
        result = self._mutate_by_id(
            "commentUnresolve",
            params["comment_id"],
            credentials,
            f"comment {{ {_COMMENT_FIELDS} }}",
        )
        return {"comment": result.get("comment") or {}}

    def _create_reaction(self, params: dict, credentials: dict) -> dict:
        _require(params, "emoji")
        targets = _build_input(params, _REACTION_TARGETS)
        if len(targets) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of issue_id, comment_id, project_update_id, "
                "initiative_update_id is required",
            )
        result = self._mutate(
            "reactionCreate",
            {"input": "ReactionCreateInput!"},
            f"reaction {{ {_REACTION_FIELDS} }}",
            {"input": {"emoji": params["emoji"], **targets}},
            credentials,
        )
        return {"reaction": result.get("reaction") or {}}

    def _delete_reaction(self, params: dict, credentials: dict) -> dict:
        _require(params, "reaction_id")
        self._mutate_by_id("reactionDelete", params["reaction_id"], credentials)
        return {"deleted_reaction_id": params["reaction_id"]}

    # ── Issue labels ─────────────────────────────────────────────

    def _get_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        label = self._fetch(
            "issueLabel", _LABEL_FIELDS, params["label_id"], credentials
        )
        return {"label": label}

    def _update_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        update = _build_input(
            params,
            {
                "name": "name",
                "color": "color",
                "description": "description",
                "parent_id": "parentId",
                "is_group": "isGroup",
            },
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "issueLabelUpdate",
            {"id": "String!", "input": "IssueLabelUpdateInput!"},
            f"issueLabel {{ {_LABEL_FIELDS} }}",
            {"id": params["label_id"], "input": update},
            credentials,
        )
        return {"label": result.get("issueLabel") or {}}

    def _delete_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        self._mutate_by_id("issueLabelDelete", params["label_id"], credentials)
        return {"deleted_label_id": params["label_id"]}

    def _retire_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        result = self._mutate_by_id(
            "issueLabelRetire",
            params["label_id"],
            credentials,
            f"issueLabel {{ {_LABEL_FIELDS} }}",
        )
        return {"label": result.get("issueLabel") or {}}

    def _restore_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        result = self._mutate_by_id(
            "issueLabelRestore",
            params["label_id"],
            credentials,
            f"issueLabel {{ {_LABEL_FIELDS} }}",
        )
        return {"label": result.get("issueLabel") or {}}

    # ── Workflow states ──────────────────────────────────────────

    def _get_workflow_state(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_id")
        state = self._fetch(
            "workflowState", _STATE_FIELDS, params["state_id"], credentials
        )
        return {"workflow_state": state}

    def _create_workflow_state(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "name", "type", "color")
        input_obj = _build_input(
            params,
            {
                "team_id": "teamId",
                "name": "name",
                "type": "type",
                "color": "color",
                "description": "description",
                "position": "position",
            },
        )
        result = self._mutate(
            "workflowStateCreate",
            {"input": "WorkflowStateCreateInput!"},
            f"workflowState {{ {_STATE_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"workflow_state": result.get("workflowState") or {}}

    def _update_workflow_state(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_id")
        update = _build_input(
            params,
            {
                "name": "name",
                "color": "color",
                "description": "description",
                "position": "position",
            },
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "workflowStateUpdate",
            {"id": "String!", "input": "WorkflowStateUpdateInput!"},
            f"workflowState {{ {_STATE_FIELDS} }}",
            {"id": params["state_id"], "input": update},
            credentials,
        )
        return {"workflow_state": result.get("workflowState") or {}}

    def _archive_workflow_state(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_id")
        self._mutate_by_id("workflowStateArchive", params["state_id"], credentials)
        return {"archived_state_id": params["state_id"]}

    # ── Teams and memberships ────────────────────────────────────

    _TEAM_INPUT_FIELDS = {
        "name": "name",
        "key": "key",
        "description": "description",
        "timezone": "timezone",
        "color": "color",
        "icon": "icon",
        "cycles_enabled": "cyclesEnabled",
        "cycle_duration": "cycleDuration",
        "cycle_start_day": "cycleStartDay",
        "triage_enabled": "triageEnabled",
        "parent_id": "parentId",
    }
    _TEAM_UPDATE_FIELDS = {**_TEAM_INPUT_FIELDS, "private": "private"}

    def _get_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        team = self._fetch("team", _TEAM_FIELDS, params["team_id"], credentials)
        return {"team": team}

    def _create_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        variables: dict = {"input": _build_input(params, self._TEAM_INPUT_FIELDS)}
        if params.get("copy_settings_from_team_id"):
            variables["copySettingsFromTeamId"] = params["copy_settings_from_team_id"]
        result = self._mutate(
            "teamCreate",
            {"input": "TeamCreateInput!", "copySettingsFromTeamId": "String"},
            f"team {{ {_TEAM_FIELDS} }}",
            variables,
            credentials,
        )
        return {"team": result.get("team") or {}}

    def _update_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        update = _build_input(params, self._TEAM_UPDATE_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "teamUpdate",
            {"id": "String!", "input": "TeamUpdateInput!"},
            f"team {{ {_TEAM_FIELDS} }}",
            {"id": params["team_id"], "input": update},
            credentials,
        )
        return {"team": result.get("team") or {}}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        self._mutate_by_id("teamDelete", params["team_id"], credentials)
        return {"deleted_team_id": params["team_id"]}

    def _unarchive_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        self._mutate_by_id("teamUnarchive", params["team_id"], credentials)
        return {"unarchived_team_id": params["team_id"]}

    def _list_team_memberships(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        query = f"""
            query ($id: String!, $first: Int!, $after: String) {{
                team(id: $id) {{
                    memberships(first: $first, after: $after) {{
                        nodes {{ {_MEMBERSHIP_FIELDS} }}
                        {_PAGE_INFO}
                    }}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        variables["id"] = params["team_id"]
        nodes, page_info = self._paged(
            query, credentials, variables, ["team", "memberships"]
        )
        return {"memberships": nodes, "page_info": page_info}

    def _add_team_member(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "user_id")
        input_obj = _build_input(params, {"team_id": "teamId", "user_id": "userId"})
        result = self._mutate(
            "teamMembershipCreate",
            {"input": "TeamMembershipCreateInput!"},
            f"teamMembership {{ {_MEMBERSHIP_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"membership": result.get("teamMembership") or {}}

    def _update_team_membership(self, params: dict, credentials: dict) -> dict:
        _require(params, "membership_id")
        update = _build_input(params, {"sort_order": "sortOrder"})
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "teamMembershipUpdate",
            {"id": "String!", "input": "TeamMembershipUpdateInput!"},
            f"teamMembership {{ {_MEMBERSHIP_FIELDS} }}",
            {"id": params["membership_id"], "input": update},
            credentials,
        )
        return {"membership": result.get("teamMembership") or {}}

    def _remove_team_member(self, params: dict, credentials: dict) -> dict:
        _require(params, "membership_id")
        variables: dict = {"id": params["membership_id"]}
        if "also_leave_parent_teams" in params:
            variables["alsoLeaveParentTeams"] = bool(params["also_leave_parent_teams"])
        self._mutate(
            "teamMembershipDelete",
            {"id": "String!", "alsoLeaveParentTeams": "Boolean"},
            "",
            variables,
            credentials,
        )
        return {"removed_membership_id": params["membership_id"]}

    # ── Cycles ───────────────────────────────────────────────────

    def _get_cycle(self, params: dict, credentials: dict) -> dict:
        _require(params, "cycle_id")
        cycle = self._fetch("cycle", _CYCLE_FIELDS, params["cycle_id"], credentials)
        return {"cycle": cycle}

    def _update_cycle(self, params: dict, credentials: dict) -> dict:
        _require(params, "cycle_id")
        update = _build_input(
            params,
            {
                "name": "name",
                "description": "description",
                "starts_at": "startsAt",
                "ends_at": "endsAt",
                "completed_at": "completedAt",
            },
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "cycleUpdate",
            {"id": "String!", "input": "CycleUpdateInput!"},
            f"cycle {{ {_CYCLE_FIELDS} }}",
            {"id": params["cycle_id"], "input": update},
            credentials,
        )
        return {"cycle": result.get("cycle") or {}}

    def _archive_cycle(self, params: dict, credentials: dict) -> dict:
        _require(params, "cycle_id")
        self._mutate_by_id("cycleArchive", params["cycle_id"], credentials)
        return {"archived_cycle_id": params["cycle_id"]}

    def _shift_cycles(self, params: dict, credentials: dict) -> dict:
        _require(params, "cycle_id", "days_to_shift")
        result = self._mutate(
            "cycleShiftAll",
            {"input": "CycleShiftAllInput!"},
            f"cycle {{ {_CYCLE_FIELDS} }}",
            {
                "input": {
                    "id": params["cycle_id"],
                    "daysToShift": params["days_to_shift"],
                }
            },
            credentials,
        )
        return {"cycle": result.get("cycle") or {}}

    def _start_upcoming_cycle(self, params: dict, credentials: dict) -> dict:
        _require(params, "cycle_id")
        result = self._mutate_by_id(
            "cycleStartUpcomingCycleToday",
            params["cycle_id"],
            credentials,
            f"cycle {{ {_CYCLE_FIELDS} }}",
        )
        return {"cycle": result.get("cycle") or {}}

    # ── Project lifecycle, labels, search ────────────────────────

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        self._mutate_by_id("projectDelete", params["project_id"], credentials)
        return {"deleted_project_id": params["project_id"]}

    def _unarchive_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        self._mutate_by_id("projectUnarchive", params["project_id"], credentials)
        return {"unarchived_project_id": params["project_id"]}

    def _project_label_op(self, op: str, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "label_id")
        self._mutate(
            op,
            {"id": "String!", "labelId": "String!"},
            "project { id }",
            {"id": params["project_id"], "labelId": params["label_id"]},
            credentials,
        )
        return {"project_id": params["project_id"], "label_id": params["label_id"]}

    def _add_project_label(self, params: dict, credentials: dict) -> dict:
        return self._project_label_op("projectAddLabel", params, credentials)

    def _remove_project_label(self, params: dict, credentials: dict) -> dict:
        return self._project_label_op("projectRemoveLabel", params, credentials)

    def _text_search(
        self, field: str, selection: str, params: dict, credentials: dict
    ) -> tuple:
        term = params.get("query") or params.get("term")
        if not term:
            raise ExecutionError(BAD_REQUEST, "query is required")
        query = f"""
            query (
                $term: String!, $teamId: String, $first: Int!, $after: String,
                $includeArchived: Boolean
            ) {{
                {field}(
                    term: $term, teamId: $teamId, first: $first, after: $after,
                    includeArchived: $includeArchived
                ) {{
                    nodes {{ {selection} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 25)
        variables["term"] = term
        if params.get("team_id"):
            variables["teamId"] = params["team_id"]
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        return self._paged(query, credentials, variables, [field])

    def _search_projects(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._text_search(
            "searchProjects", _PROJECT_SUMMARY, params, credentials
        )
        return {"projects": nodes, "page_info": page_info}

    # ── Project labels ───────────────────────────────────────────

    _PROJECT_LABEL_INPUT_FIELDS = {
        "name": "name",
        "color": "color",
        "description": "description",
        "parent_id": "parentId",
        "is_group": "isGroup",
    }

    def _list_project_labels(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String) {{
                projectLabels(first: $first, after: $after) {{
                    nodes {{ {_PROJECT_LABEL_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        nodes, page_info = self._paged(
            query, credentials, _page_vars(params, 50), ["projectLabels"]
        )
        return {"project_labels": nodes, "page_info": page_info}

    def _get_project_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        label = self._fetch(
            "projectLabel", _PROJECT_LABEL_FIELDS, params["label_id"], credentials
        )
        return {"project_label": label}

    def _create_project_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        result = self._mutate(
            "projectLabelCreate",
            {"input": "ProjectLabelCreateInput!"},
            f"projectLabel {{ {_PROJECT_LABEL_FIELDS} }}",
            {"input": _build_input(params, self._PROJECT_LABEL_INPUT_FIELDS)},
            credentials,
        )
        return {"project_label": result.get("projectLabel") or {}}

    def _update_project_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        update = _build_input(params, self._PROJECT_LABEL_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "projectLabelUpdate",
            {"id": "String!", "input": "ProjectLabelUpdateInput!"},
            f"projectLabel {{ {_PROJECT_LABEL_FIELDS} }}",
            {"id": params["label_id"], "input": update},
            credentials,
        )
        return {"project_label": result.get("projectLabel") or {}}

    def _delete_project_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        self._mutate_by_id("projectLabelDelete", params["label_id"], credentials)
        return {"deleted_project_label_id": params["label_id"]}

    def _retire_project_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        result = self._mutate_by_id(
            "projectLabelRetire",
            params["label_id"],
            credentials,
            f"projectLabel {{ {_PROJECT_LABEL_FIELDS} }}",
        )
        return {"project_label": result.get("projectLabel") or {}}

    def _restore_project_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        result = self._mutate_by_id(
            "projectLabelRestore",
            params["label_id"],
            credentials,
            f"projectLabel {{ {_PROJECT_LABEL_FIELDS} }}",
        )
        return {"project_label": result.get("projectLabel") or {}}

    # ── Project milestones ───────────────────────────────────────

    _MILESTONE_INPUT_FIELDS = {
        "name": "name",
        "description": "description",
        "target_date": "targetDate",
        "sort_order": "sortOrder",
    }

    def _get_project_milestone(self, params: dict, credentials: dict) -> dict:
        _require(params, "milestone_id")
        milestone = self._fetch(
            "projectMilestone", _MILESTONE_FIELDS, params["milestone_id"], credentials
        )
        return {"milestone": milestone}

    def _create_project_milestone(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "name")
        input_obj = _build_input(params, self._MILESTONE_INPUT_FIELDS)
        input_obj["projectId"] = params["project_id"]
        result = self._mutate(
            "projectMilestoneCreate",
            {"input": "ProjectMilestoneCreateInput!"},
            f"projectMilestone {{ {_MILESTONE_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"milestone": result.get("projectMilestone") or {}}

    def _update_project_milestone(self, params: dict, credentials: dict) -> dict:
        _require(params, "milestone_id")
        update = _build_input(
            params, {**self._MILESTONE_INPUT_FIELDS, "project_id": "projectId"}
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "projectMilestoneUpdate",
            {"id": "String!", "input": "ProjectMilestoneUpdateInput!"},
            f"projectMilestone {{ {_MILESTONE_FIELDS} }}",
            {"id": params["milestone_id"], "input": update},
            credentials,
        )
        return {"milestone": result.get("projectMilestone") or {}}

    def _delete_project_milestone(self, params: dict, credentials: dict) -> dict:
        _require(params, "milestone_id")
        self._mutate_by_id(
            "projectMilestoneDelete", params["milestone_id"], credentials
        )
        return {"deleted_milestone_id": params["milestone_id"]}

    # ── Project updates (status posts) ───────────────────────────

    def _list_project_updates(self, params: dict, credentials: dict) -> dict:
        variables = _page_vars(params, 25)
        if params.get("project_id"):
            variables["id"] = params["project_id"]
            query = f"""
                query ($id: String!, $first: Int!, $after: String) {{
                    project(id: $id) {{
                        projectUpdates(first: $first, after: $after) {{
                            nodes {{ {_PROJECT_UPDATE_FIELDS} }}
                            {_PAGE_INFO}
                        }}
                    }}
                }}
            """
            path = ["project", "projectUpdates"]
        else:
            query = f"""
                query ($first: Int!, $after: String) {{
                    projectUpdates(first: $first, after: $after) {{
                        nodes {{ {_PROJECT_UPDATE_FIELDS} }}
                        {_PAGE_INFO}
                    }}
                }}
            """
            path = ["projectUpdates"]
        nodes, page_info = self._paged(query, credentials, variables, path)
        return {"project_updates": nodes, "page_info": page_info}

    def _get_project_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        update = self._fetch(
            "projectUpdate", _PROJECT_UPDATE_FIELDS, params["update_id"], credentials
        )
        return {"project_update": update}

    def _create_project_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "body")
        input_obj = _build_input(
            params, {"project_id": "projectId", "body": "body", "health": "health"}
        )
        result = self._mutate(
            "projectUpdateCreate",
            {"input": "ProjectUpdateCreateInput!"},
            f"projectUpdate {{ {_PROJECT_UPDATE_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"project_update": result.get("projectUpdate") or {}}

    def _update_project_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        update = _build_input(params, {"body": "body", "health": "health"})
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "projectUpdateUpdate",
            {"id": "String!", "input": "ProjectUpdateUpdateInput!"},
            f"projectUpdate {{ {_PROJECT_UPDATE_FIELDS} }}",
            {"id": params["update_id"], "input": update},
            credentials,
        )
        return {"project_update": result.get("projectUpdate") or {}}

    def _archive_project_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        self._mutate_by_id("projectUpdateArchive", params["update_id"], credentials)
        return {"archived_update_id": params["update_id"]}

    def _unarchive_project_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        self._mutate_by_id("projectUpdateUnarchive", params["update_id"], credentials)
        return {"unarchived_update_id": params["update_id"]}

    # ── Project relations ────────────────────────────────────────

    def _list_project_relations(self, params: dict, credentials: dict) -> dict:
        variables = _page_vars(params, 50)
        if params.get("project_id"):
            variables["id"] = params["project_id"]
            query = f"""
                query ($id: String!, $first: Int!, $after: String) {{
                    project(id: $id) {{
                        relations(first: $first, after: $after) {{
                            nodes {{ {_PROJECT_RELATION_FIELDS} }}
                            {_PAGE_INFO}
                        }}
                    }}
                }}
            """
            path = ["project", "relations"]
        else:
            query = f"""
                query ($first: Int!, $after: String) {{
                    projectRelations(first: $first, after: $after) {{
                        nodes {{ {_PROJECT_RELATION_FIELDS} }}
                        {_PAGE_INFO}
                    }}
                }}
            """
            path = ["projectRelations"]
        nodes, page_info = self._paged(query, credentials, variables, path)
        return {"relations": nodes, "page_info": page_info}

    def _delete_project_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        self._mutate_by_id("projectRelationDelete", params["relation_id"], credentials)
        return {"deleted_relation_id": params["relation_id"]}

    # ── Project statuses ─────────────────────────────────────────

    _PROJECT_STATUS_INPUT_FIELDS = {
        "name": "name",
        "type": "type",
        "color": "color",
        "position": "position",
        "description": "description",
        "indefinite": "indefinite",
    }

    def _list_project_statuses(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String) {{
                projectStatuses(first: $first, after: $after) {{
                    nodes {{ {_PROJECT_STATUS_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        nodes, page_info = self._paged(
            query, credentials, _page_vars(params, 50), ["projectStatuses"]
        )
        return {"project_statuses": nodes, "page_info": page_info}

    def _get_project_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "status_id")
        status = self._fetch(
            "projectStatus", _PROJECT_STATUS_FIELDS, params["status_id"], credentials
        )
        return {"project_status": status}

    def _create_project_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "type", "color", "position")
        result = self._mutate(
            "projectStatusCreate",
            {"input": "ProjectStatusCreateInput!"},
            f"status {{ {_PROJECT_STATUS_FIELDS} }}",
            {"input": _build_input(params, self._PROJECT_STATUS_INPUT_FIELDS)},
            credentials,
        )
        return {"project_status": result.get("status") or {}}

    def _update_project_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "status_id")
        update = _build_input(params, self._PROJECT_STATUS_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "projectStatusUpdate",
            {"id": "String!", "input": "ProjectStatusUpdateInput!"},
            f"status {{ {_PROJECT_STATUS_FIELDS} }}",
            {"id": params["status_id"], "input": update},
            credentials,
        )
        return {"project_status": result.get("status") or {}}

    def _archive_project_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "status_id")
        self._mutate_by_id("projectStatusArchive", params["status_id"], credentials)
        return {"archived_status_id": params["status_id"]}

    def _unarchive_project_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "status_id")
        self._mutate_by_id("projectStatusUnarchive", params["status_id"], credentials)
        return {"unarchived_status_id": params["status_id"]}

    # ── Documents ────────────────────────────────────────────────

    _DOCUMENT_INPUT_FIELDS = {
        "title": "title",
        "content": "content",
        "icon": "icon",
        "color": "color",
        "project_id": "projectId",
        "issue_id": "issueId",
    }

    def _get_document(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_id")
        document = self._fetch(
            "document", _DOCUMENT_FIELDS, params["document_id"], credentials
        )
        return {"document": document}

    def _create_document(self, params: dict, credentials: dict) -> dict:
        _require(params, "title")
        result = self._mutate(
            "documentCreate",
            {"input": "DocumentCreateInput!"},
            f"document {{ {_DOCUMENT_FIELDS} }}",
            {"input": _build_input(params, self._DOCUMENT_INPUT_FIELDS)},
            credentials,
        )
        return {"document": result.get("document") or {}}

    def _update_document(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_id")
        update = _build_input(params, self._DOCUMENT_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "documentUpdate",
            {"id": "String!", "input": "DocumentUpdateInput!"},
            f"document {{ {_DOCUMENT_FIELDS} }}",
            {"id": params["document_id"], "input": update},
            credentials,
        )
        return {"document": result.get("document") or {}}

    def _delete_document(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_id")
        self._mutate_by_id("documentDelete", params["document_id"], credentials)
        return {"deleted_document_id": params["document_id"]}

    def _unarchive_document(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_id")
        self._mutate_by_id("documentUnarchive", params["document_id"], credentials)
        return {"unarchived_document_id": params["document_id"]}

    def _search_documents(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._text_search(
            "searchDocuments", _DOCUMENT_SUMMARY, params, credentials
        )
        return {"documents": nodes, "page_info": page_info}

    # ── Initiatives ──────────────────────────────────────────────

    _INITIATIVE_INPUT_FIELDS = {
        "name": "name",
        "description": "description",
        "content": "content",
        "owner_id": "ownerId",
        "status": "status",
        "target_date": "targetDate",
        "priority": "priority",
        "color": "color",
        "icon": "icon",
    }

    def _list_initiatives(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $filter: InitiativeFilter) {{
                initiatives(first: $first, after: $after, filter: $filter) {{
                    nodes {{ {_INITIATIVE_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if params.get("status"):
            variables["filter"] = {"status": {"eq": params["status"]}}
        nodes, page_info = self._paged(query, credentials, variables, ["initiatives"])
        return {"initiatives": nodes, "page_info": page_info}

    def _get_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id")
        initiative = self._fetch(
            "initiative", _INITIATIVE_FIELDS, params["initiative_id"], credentials
        )
        return {"initiative": initiative}

    def _create_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        result = self._mutate(
            "initiativeCreate",
            {"input": "InitiativeCreateInput!"},
            f"initiative {{ {_INITIATIVE_FIELDS} }}",
            {"input": _build_input(params, self._INITIATIVE_INPUT_FIELDS)},
            credentials,
        )
        return {"initiative": result.get("initiative") or {}}

    def _update_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id")
        update = _build_input(params, self._INITIATIVE_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "initiativeUpdate",
            {"id": "String!", "input": "InitiativeUpdateInput!"},
            f"initiative {{ {_INITIATIVE_FIELDS} }}",
            {"id": params["initiative_id"], "input": update},
            credentials,
        )
        return {"initiative": result.get("initiative") or {}}

    def _archive_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id")
        self._mutate_by_id("initiativeArchive", params["initiative_id"], credentials)
        return {"archived_initiative_id": params["initiative_id"]}

    def _unarchive_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id")
        self._mutate_by_id("initiativeUnarchive", params["initiative_id"], credentials)
        return {"unarchived_initiative_id": params["initiative_id"]}

    def _delete_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id")
        self._mutate_by_id("initiativeDelete", params["initiative_id"], credentials)
        return {"deleted_initiative_id": params["initiative_id"]}

    def _list_initiative_projects(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id")
        query = f"""
            query ($id: String!, $first: Int!, $after: String) {{
                initiative(id: $id) {{
                    projects(first: $first, after: $after) {{
                        nodes {{ {_PROJECT_SUMMARY} }}
                        {_PAGE_INFO}
                    }}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        variables["id"] = params["initiative_id"]
        nodes, page_info = self._paged(
            query, credentials, variables, ["initiative", "projects"]
        )
        return {"projects": nodes, "page_info": page_info}

    def _add_project_to_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id", "project_id")
        result = self._mutate(
            "initiativeToProjectCreate",
            {"input": "InitiativeToProjectCreateInput!"},
            "initiativeToProject { id initiative { id name } project { id name } }",
            {
                "input": {
                    "initiativeId": params["initiative_id"],
                    "projectId": params["project_id"],
                }
            },
            credentials,
        )
        return {"initiative_to_project": result.get("initiativeToProject") or {}}

    def _remove_project_from_initiative(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id", "project_id")
        query = """
            query ($id: String!) {
                project(id: $id) {
                    initiativeToProjects(first: 250) {
                        nodes { id initiative { id } }
                    }
                }
            }
        """
        links, _ = self._paged(
            query,
            credentials,
            {"id": params["project_id"]},
            ["project", "initiativeToProjects"],
        )
        link_id = next(
            (
                link["id"]
                for link in links
                if (link.get("initiative") or {}).get("id") == params["initiative_id"]
            ),
            None,
        )
        if not link_id:
            raise ExecutionError(
                NOT_FOUND,
                f"project {params['project_id']} is not in initiative "
                f"{params['initiative_id']}",
            )
        self._mutate_by_id("initiativeToProjectDelete", link_id, credentials)
        return {
            "initiative_id": params["initiative_id"],
            "project_id": params["project_id"],
            "deleted_initiative_to_project_id": link_id,
        }

    # ── Initiative updates (status posts) ────────────────────────

    def _list_initiative_updates(self, params: dict, credentials: dict) -> dict:
        variables = _page_vars(params, 25)
        if params.get("initiative_id"):
            variables["id"] = params["initiative_id"]
            query = f"""
                query ($id: String!, $first: Int!, $after: String) {{
                    initiative(id: $id) {{
                        initiativeUpdates(first: $first, after: $after) {{
                            nodes {{ {_INITIATIVE_UPDATE_FIELDS} }}
                            {_PAGE_INFO}
                        }}
                    }}
                }}
            """
            path = ["initiative", "initiativeUpdates"]
        else:
            query = f"""
                query ($first: Int!, $after: String) {{
                    initiativeUpdates(first: $first, after: $after) {{
                        nodes {{ {_INITIATIVE_UPDATE_FIELDS} }}
                        {_PAGE_INFO}
                    }}
                }}
            """
            path = ["initiativeUpdates"]
        nodes, page_info = self._paged(query, credentials, variables, path)
        return {"initiative_updates": nodes, "page_info": page_info}

    def _get_initiative_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        update = self._fetch(
            "initiativeUpdate",
            _INITIATIVE_UPDATE_FIELDS,
            params["update_id"],
            credentials,
        )
        return {"initiative_update": update}

    def _create_initiative_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id", "body")
        input_obj = _build_input(
            params,
            {"initiative_id": "initiativeId", "body": "body", "health": "health"},
        )
        result = self._mutate(
            "initiativeUpdateCreate",
            {"input": "InitiativeUpdateCreateInput!"},
            f"initiativeUpdate {{ {_INITIATIVE_UPDATE_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"initiative_update": result.get("initiativeUpdate") or {}}

    def _update_initiative_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        update = _build_input(params, {"body": "body", "health": "health"})
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "initiativeUpdateUpdate",
            {"id": "String!", "input": "InitiativeUpdateUpdateInput!"},
            f"initiativeUpdate {{ {_INITIATIVE_UPDATE_FIELDS} }}",
            {"id": params["update_id"], "input": update},
            credentials,
        )
        return {"initiative_update": result.get("initiativeUpdate") or {}}

    def _archive_initiative_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        self._mutate_by_id("initiativeUpdateArchive", params["update_id"], credentials)
        return {"archived_update_id": params["update_id"]}

    def _unarchive_initiative_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        self._mutate_by_id(
            "initiativeUpdateUnarchive", params["update_id"], credentials
        )
        return {"unarchived_update_id": params["update_id"]}

    # ── Attachments (extra) ──────────────────────────────────────

    def _get_attachment(self, params: dict, credentials: dict) -> dict:
        _require(params, "attachment_id")
        attachment = self._fetch(
            "attachment", _ATTACHMENT_FIELDS, params["attachment_id"], credentials
        )
        return {"attachment": attachment}

    def _update_attachment(self, params: dict, credentials: dict) -> dict:
        _require(params, "attachment_id", "title")
        update = _build_input(
            params,
            {
                "title": "title",
                "subtitle": "subtitle",
                "icon_url": "iconUrl",
                "metadata": "metadata",
            },
        )
        result = self._mutate(
            "attachmentUpdate",
            {"id": "String!", "input": "AttachmentUpdateInput!"},
            f"attachment {{ {_ATTACHMENT_FIELDS} }}",
            {"id": params["attachment_id"], "input": update},
            credentials,
        )
        return {"attachment": result.get("attachment") or {}}

    def _list_attachments_for_url(self, params: dict, credentials: dict) -> dict:
        _require(params, "url")
        query = f"""
            query ($url: String!, $first: Int!, $after: String) {{
                attachmentsForURL(url: $url, first: $first, after: $after) {{
                    nodes {{ {_ATTACHMENT_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        variables["url"] = params["url"]
        nodes, page_info = self._paged(
            query, credentials, variables, ["attachmentsForURL"]
        )
        return {"attachments": nodes, "page_info": page_info}

    def _link_url_to_issue(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id", "url")
        variables: dict = {"issueId": params["issue_id"], "url": params["url"]}
        if params.get("title"):
            variables["title"] = params["title"]
        result = self._mutate(
            "attachmentLinkURL",
            {"issueId": "String!", "url": "String!", "title": "String"},
            f"attachment {{ {_ATTACHMENT_FIELDS} }}",
            variables,
            credentials,
        )
        return {"attachment": result.get("attachment") or {}}

    # ── Workspace ────────────────────────────────────────────────

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        query = """
            query {
                organization {
                    id name urlKey logoUrl createdAt userCount createdIssueCount
                    securitySettings
                    samlEnabled scimEnabled roadmapEnabled
                    gitBranchFormat fiscalYearStartMonth
                    trialEndsAt
                }
            }
        """
        data = self._graphql(query, credentials)
        return {"organization": data.get("organization") or {}}

    def _get_rate_limit_status(self, params: dict, credentials: dict) -> dict:
        query = """
            query {
                rateLimitStatus {
                    identifier kind
                    limits {
                        type allowedAmount remainingAmount requestedAmount
                        period reset
                    }
                }
            }
        """
        data = self._graphql(query, credentials)
        return {"rate_limit": data.get("rateLimitStatus") or {}}

    def _semantic_search(self, params: dict, credentials: dict) -> dict:
        term = params.get("query")
        if not term:
            raise ExecutionError(BAD_REQUEST, "query is required")
        query = """
            query (
                $query: String!, $types: [SemanticSearchResultType!],
                $maxResults: Int, $includeArchived: Boolean
            ) {
                semanticSearch(
                    query: $query, types: $types, maxResults: $maxResults,
                    includeArchived: $includeArchived
                ) {
                    results {
                        id type
                        issue { id identifier title url }
                        project { id name url }
                        initiative { id name url }
                        document { id title url }
                    }
                }
            }
        """
        variables: dict = {"query": term}
        variables.update(
            _build_input(
                params,
                {
                    "types": "types",
                    "max_results": "maxResults",
                    "include_archived": "includeArchived",
                },
            )
        )
        data = self._graphql(query, credentials, variables=variables)
        return {"results": (data.get("semanticSearch") or {}).get("results", [])}

    # ── Notifications ────────────────────────────────────────────

    def _notification_target(self, params: dict) -> dict:
        target = _build_input(params, _NOTIFICATION_TARGETS)
        if len(target) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of " + ", ".join(_NOTIFICATION_TARGETS) + " is required",
            )
        return target

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query (
                $first: Int!, $after: String, $filter: NotificationFilter,
                $includeArchived: Boolean
            ) {{
                notifications(
                    first: $first, after: $after, filter: $filter,
                    includeArchived: $includeArchived
                ) {{
                    nodes {{ {_NOTIFICATION_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if params.get("type"):
            variables["filter"] = {"type": {"eq": params["type"]}}
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        nodes, page_info = self._paged(query, credentials, variables, ["notifications"])
        return {"notifications": nodes, "page_info": page_info}

    def _list_inbox_notifications(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $unreadOnly: Boolean) {{
                inboxNotifications(
                    first: $first, after: $after, unreadOnly: $unreadOnly
                ) {{
                    nodes {{ {_NOTIFICATION_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if "unread_only" in params:
            variables["unreadOnly"] = bool(params["unread_only"])
        nodes, page_info = self._paged(
            query, credentials, variables, ["inboxNotifications"]
        )
        return {"notifications": nodes, "page_info": page_info}

    def _get_notification(self, params: dict, credentials: dict) -> dict:
        _require(params, "notification_id")
        notification = self._fetch(
            "notification",
            _NOTIFICATION_FIELDS,
            params["notification_id"],
            credentials,
        )
        return {"notification": notification}

    def _update_notification(self, params: dict, credentials: dict) -> dict:
        _require(params, "notification_id")
        update = _build_input(
            params, {"read_at": "readAt", "snoozed_until_at": "snoozedUntilAt"}
        )
        if not update:
            raise ExecutionError(BAD_REQUEST, "read_at or snoozed_until_at is required")
        result = self._mutate(
            "notificationUpdate",
            {"id": "String!", "input": "NotificationUpdateInput!"},
            f"notification {{ {_NOTIFICATION_FIELDS} }}",
            {"id": params["notification_id"], "input": update},
            credentials,
        )
        return {"notification": result.get("notification") or {}}

    def _archive_notification(self, params: dict, credentials: dict) -> dict:
        _require(params, "notification_id")
        self._mutate_by_id(
            "notificationArchive", params["notification_id"], credentials
        )
        return {"archived_notification_id": params["notification_id"]}

    def _unarchive_notification(self, params: dict, credentials: dict) -> dict:
        _require(params, "notification_id")
        self._mutate_by_id(
            "notificationUnarchive", params["notification_id"], credentials
        )
        return {"unarchived_notification_id": params["notification_id"]}

    def _notification_batch(
        self,
        op: str,
        params: dict,
        credentials: dict,
        time_arg: Optional[str] = None,
        time_value: Optional[str] = None,
    ) -> dict:
        arg_types = {"input": "NotificationEntityInput!"}
        variables: dict = {"input": self._notification_target(params)}
        if time_arg:
            arg_types[time_arg] = "DateTime!"
            variables[time_arg] = time_value
        result = self._mutate(
            op, arg_types, "notifications { id }", variables, credentials
        )
        ids = [n.get("id") for n in result.get("notifications") or []]
        return {"notification_ids": ids}

    def _archive_notifications(self, params: dict, credentials: dict) -> dict:
        return self._notification_batch("notificationArchiveAll", params, credentials)

    def _mark_notifications_read(self, params: dict, credentials: dict) -> dict:
        return self._notification_batch(
            "notificationMarkReadAll",
            params,
            credentials,
            "readAt",
            params.get("read_at") or _now_iso(),
        )

    def _mark_notifications_unread(self, params: dict, credentials: dict) -> dict:
        return self._notification_batch(
            "notificationMarkUnreadAll", params, credentials
        )

    def _snooze_notifications(self, params: dict, credentials: dict) -> dict:
        _require(params, "snoozed_until_at")
        return self._notification_batch(
            "notificationSnoozeAll",
            params,
            credentials,
            "snoozedUntilAt",
            params["snoozed_until_at"],
        )

    def _unsnooze_notifications(self, params: dict, credentials: dict) -> dict:
        return self._notification_batch(
            "notificationUnsnoozeAll",
            params,
            credentials,
            "unsnoozedAt",
            _now_iso(),
        )

    # ── Notification subscriptions ───────────────────────────────

    _SUBSCRIPTION_TARGETS = {
        "team_id": "teamId",
        "project_id": "projectId",
        "cycle_id": "cycleId",
        "label_id": "labelId",
        "custom_view_id": "customViewId",
        "initiative_id": "initiativeId",
        "user_id": "userId",
    }
    _SUBSCRIPTION_SETTINGS = {
        "active": "active",
        "notification_subscription_types": "notificationSubscriptionTypes",
        "include_sub_initiative_updates": "includeSubInitiativeUpdates",
    }

    def _list_notification_subscriptions(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $includeArchived: Boolean) {{
                notificationSubscriptions(
                    first: $first, after: $after, includeArchived: $includeArchived
                ) {{
                    nodes {{ {_SUBSCRIPTION_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        nodes, page_info = self._paged(
            query, credentials, variables, ["notificationSubscriptions"]
        )
        return {"subscriptions": nodes, "page_info": page_info}

    def _get_notification_subscription(self, params: dict, credentials: dict) -> dict:
        _require(params, "subscription_id")
        subscription = self._fetch(
            "notificationSubscription",
            _SUBSCRIPTION_FIELDS,
            params["subscription_id"],
            credentials,
        )
        return {"subscription": subscription}

    def _create_notification_subscription(
        self, params: dict, credentials: dict
    ) -> dict:
        target = _build_input(params, self._SUBSCRIPTION_TARGETS)
        if len(target) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of "
                + ", ".join(self._SUBSCRIPTION_TARGETS)
                + " is required",
            )
        input_obj = {
            **target,
            **_build_input(params, self._SUBSCRIPTION_SETTINGS),
            **_build_input(params, {"context_view_type": "contextViewType"}),
        }
        result = self._mutate(
            "notificationSubscriptionCreate",
            {"input": "NotificationSubscriptionCreateInput!"},
            f"notificationSubscription {{ {_SUBSCRIPTION_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"subscription": result.get("notificationSubscription") or {}}

    def _update_notification_subscription(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "subscription_id")
        update = _build_input(params, self._SUBSCRIPTION_SETTINGS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "notificationSubscriptionUpdate",
            {"id": "String!", "input": "NotificationSubscriptionUpdateInput!"},
            f"notificationSubscription {{ {_SUBSCRIPTION_FIELDS} }}",
            {"id": params["subscription_id"], "input": update},
            credentials,
        )
        return {"subscription": result.get("notificationSubscription") or {}}

    # ── Custom views ─────────────────────────────────────────────

    _CUSTOM_VIEW_INPUT_FIELDS = {
        "name": "name",
        "description": "description",
        "icon": "icon",
        "color": "color",
        "team_id": "teamId",
        "project_id": "projectId",
        "initiative_id": "initiativeId",
        "owner_id": "ownerId",
        "shared": "shared",
        "filter_data": "filterData",
        "project_filter_data": "projectFilterData",
    }
    _CUSTOM_VIEW_UPDATE_FIELDS = {
        k: v
        for k, v in _CUSTOM_VIEW_INPUT_FIELDS.items()
        if k not in ("project_id", "initiative_id")
    }

    def _list_custom_views(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query (
                $first: Int!, $after: String, $filter: CustomViewFilter,
                $includeArchived: Boolean
            ) {{
                customViews(
                    first: $first, after: $after, filter: $filter,
                    includeArchived: $includeArchived
                ) {{
                    nodes {{ {_CUSTOM_VIEW_SUMMARY} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        filt: dict = {}
        if params.get("team_id"):
            filt["team"] = {"id": {"eq": params["team_id"]}}
        if "shared" in params:
            filt["shared"] = {"eq": bool(params["shared"])}
        if filt:
            variables["filter"] = filt
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        nodes, page_info = self._paged(query, credentials, variables, ["customViews"])
        return {"custom_views": nodes, "page_info": page_info}

    def _get_custom_view(self, params: dict, credentials: dict) -> dict:
        _require(params, "view_id")
        view = self._fetch(
            "customView", _CUSTOM_VIEW_FIELDS, params["view_id"], credentials
        )
        return {"custom_view": view}

    def _list_custom_view_issues(self, params: dict, credentials: dict) -> dict:
        _require(params, "view_id")
        query = f"""
            query ($id: String!, $first: Int!, $after: String) {{
                customView(id: $id) {{
                    issues(first: $first, after: $after) {{
                        nodes {{ {_ISSUE_SUMMARY} }}
                        {_PAGE_INFO}
                    }}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        variables["id"] = params["view_id"]
        nodes, page_info = self._paged(
            query, credentials, variables, ["customView", "issues"]
        )
        return {
            "issues": [_annotate_priority(n) for n in nodes],
            "page_info": page_info,
        }

    def _custom_view_has_subscribers(self, params: dict, credentials: dict) -> dict:
        _require(params, "view_id")
        data = self._graphql(
            "query ($id: String!) { customViewHasSubscribers(id: $id) "
            "{ hasSubscribers } }",
            credentials,
            variables={"id": params["view_id"]},
        )
        payload = data.get("customViewHasSubscribers") or {}
        return {
            "view_id": params["view_id"],
            "has_subscribers": bool(payload.get("hasSubscribers")),
        }

    def _create_custom_view(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        result = self._mutate(
            "customViewCreate",
            {"input": "CustomViewCreateInput!"},
            f"customView {{ {_CUSTOM_VIEW_FIELDS} }}",
            {"input": _build_input(params, self._CUSTOM_VIEW_INPUT_FIELDS)},
            credentials,
        )
        return {"custom_view": result.get("customView") or {}}

    def _update_custom_view(self, params: dict, credentials: dict) -> dict:
        _require(params, "view_id")
        update = _build_input(params, self._CUSTOM_VIEW_UPDATE_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "customViewUpdate",
            {"id": "String!", "input": "CustomViewUpdateInput!"},
            f"customView {{ {_CUSTOM_VIEW_FIELDS} }}",
            {"id": params["view_id"], "input": update},
            credentials,
        )
        return {"custom_view": result.get("customView") or {}}

    def _delete_custom_view(self, params: dict, credentials: dict) -> dict:
        _require(params, "view_id")
        self._mutate_by_id("customViewDelete", params["view_id"], credentials)
        return {"deleted_view_id": params["view_id"]}

    # ── Favorites ────────────────────────────────────────────────

    _FAVORITE_TARGETS = {
        "issue_id": "issueId",
        "project_id": "projectId",
        "cycle_id": "cycleId",
        "custom_view_id": "customViewId",
        "document_id": "documentId",
        "label_id": "labelId",
        "project_label_id": "projectLabelId",
        "user_id": "userId",
        "folder_name": "folderName",
    }
    _FAVORITE_PLACEMENT = {"parent_id": "parentId", "sort_order": "sortOrder"}

    def _list_favorites(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String) {{
                favorites(first: $first, after: $after) {{
                    nodes {{ {_FAVORITE_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        nodes, page_info = self._paged(
            query, credentials, _page_vars(params, 50), ["favorites"]
        )
        return {"favorites": nodes, "page_info": page_info}

    def _get_favorite(self, params: dict, credentials: dict) -> dict:
        _require(params, "favorite_id")
        selection = f"{_FAVORITE_FIELDS} children(first: 100) {{ nodes {{ {_FAVORITE_FIELDS} }} }}"
        favorite = self._fetch(
            "favorite", selection, params["favorite_id"], credentials
        )
        return {"favorite": favorite}

    def _create_favorite(self, params: dict, credentials: dict) -> dict:
        target = _build_input(params, self._FAVORITE_TARGETS)
        if len(target) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of " + ", ".join(self._FAVORITE_TARGETS) + " is required",
            )
        result = self._mutate(
            "favoriteCreate",
            {"input": "FavoriteCreateInput!"},
            f"favorite {{ {_FAVORITE_FIELDS} }}",
            {"input": {**target, **_build_input(params, self._FAVORITE_PLACEMENT)}},
            credentials,
        )
        return {"favorite": result.get("favorite") or {}}

    def _update_favorite(self, params: dict, credentials: dict) -> dict:
        _require(params, "favorite_id")
        update = _build_input(
            params, {"folder_name": "folderName", **self._FAVORITE_PLACEMENT}
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "favoriteUpdate",
            {"id": "String!", "input": "FavoriteUpdateInput!"},
            f"favorite {{ {_FAVORITE_FIELDS} }}",
            {"id": params["favorite_id"], "input": update},
            credentials,
        )
        return {"favorite": result.get("favorite") or {}}

    def _delete_favorite(self, params: dict, credentials: dict) -> dict:
        _require(params, "favorite_id")
        self._mutate_by_id("favoriteDelete", params["favorite_id"], credentials)
        return {"deleted_favorite_id": params["favorite_id"]}

    # ── Templates ────────────────────────────────────────────────

    _TEMPLATE_INPUT_FIELDS = {
        "name": "name",
        "description": "description",
        "team_id": "teamId",
        "template_data": "templateData",
        "icon": "icon",
        "color": "color",
        "sort_order": "sortOrder",
    }

    def _list_templates(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("type"):
            filt["type"] = {"eq": params["type"]}
        if params.get("team_id"):
            filt["team"] = {"id": {"eq": params["team_id"]}}
        if filt:
            query = f"""
                query ($filter: TemplateFilter) {{
                    templateSearch(filter: $filter, first: 250) {{
                        {_TEMPLATE_SUMMARY}
                    }}
                }}
            """
            data = self._graphql(query, credentials, variables={"filter": filt})
            return {"templates": data.get("templateSearch") or []}
        data = self._graphql(
            f"query {{ templates {{ {_TEMPLATE_SUMMARY} }} }}", credentials
        )
        return {"templates": data.get("templates") or []}

    def _get_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "template_id")
        template = self._fetch(
            "template", _TEMPLATE_FIELDS, params["template_id"], credentials
        )
        return {"template": template}

    def _create_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "type", "name", "template_data")
        input_obj = {
            "type": params["type"],
            **_build_input(params, self._TEMPLATE_INPUT_FIELDS),
        }
        result = self._mutate(
            "templateCreate",
            {"input": "TemplateCreateInput!"},
            f"template {{ {_TEMPLATE_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"template": result.get("template") or {}}

    def _update_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "template_id")
        update = _build_input(params, self._TEMPLATE_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "templateUpdate",
            {"id": "String!", "input": "TemplateUpdateInput!"},
            f"template {{ {_TEMPLATE_FIELDS} }}",
            {"id": params["template_id"], "input": update},
            credentials,
        )
        return {"template": result.get("template") or {}}

    def _delete_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "template_id")
        self._mutate_by_id("templateDelete", params["template_id"], credentials)
        return {"deleted_template_id": params["template_id"]}

    # ── Emojis ───────────────────────────────────────────────────

    def _list_emojis(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $filter: EmojiFilter) {{
                emojis(first: $first, after: $after, filter: $filter) {{
                    nodes {{ {_EMOJI_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if params.get("name"):
            variables["filter"] = {"name": {"eq": params["name"]}}
        nodes, page_info = self._paged(query, credentials, variables, ["emojis"])
        return {"emojis": nodes, "page_info": page_info}

    def _get_emoji(self, params: dict, credentials: dict) -> dict:
        _require(params, "emoji_id")
        emoji = self._fetch("emoji", _EMOJI_FIELDS, params["emoji_id"], credentials)
        return {"emoji": emoji}

    def _create_emoji(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "url")
        result = self._mutate(
            "emojiCreate",
            {"input": "EmojiCreateInput!"},
            f"emoji {{ {_EMOJI_FIELDS} }}",
            {"input": {"name": params["name"], "url": params["url"]}},
            credentials,
        )
        return {"emoji": result.get("emoji") or {}}

    def _delete_emoji(self, params: dict, credentials: dict) -> dict:
        _require(params, "emoji_id")
        self._mutate_by_id("emojiDelete", params["emoji_id"], credentials)
        return {"deleted_emoji_id": params["emoji_id"]}

    # ── Initiative labels ────────────────────────────────────────

    _INITIATIVE_LABEL_INPUT_FIELDS = {
        "name": "name",
        "color": "color",
        "description": "description",
        "is_group": "isGroup",
        "parent_id": "parentId",
    }

    def _list_initiative_labels(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $includeArchived: Boolean) {{
                initiativeLabels(
                    first: $first, after: $after, includeArchived: $includeArchived
                ) {{
                    nodes {{ {_INITIATIVE_LABEL_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        nodes, page_info = self._paged(
            query, credentials, variables, ["initiativeLabels"]
        )
        return {"initiative_labels": nodes, "page_info": page_info}

    def _get_initiative_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        label = self._fetch(
            "initiativeLabel", _INITIATIVE_LABEL_FIELDS, params["label_id"], credentials
        )
        return {"initiative_label": label}

    def _create_initiative_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        result = self._mutate(
            "initiativeLabelCreate",
            {"input": "InitiativeLabelCreateInput!"},
            f"initiativeLabel {{ {_INITIATIVE_LABEL_FIELDS} }}",
            {"input": _build_input(params, self._INITIATIVE_LABEL_INPUT_FIELDS)},
            credentials,
        )
        return {"initiative_label": result.get("initiativeLabel") or {}}

    def _update_initiative_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        update = _build_input(params, self._INITIATIVE_LABEL_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "initiativeLabelUpdate",
            {"id": "String!", "input": "InitiativeLabelUpdateInput!"},
            f"initiativeLabel {{ {_INITIATIVE_LABEL_FIELDS} }}",
            {"id": params["label_id"], "input": update},
            credentials,
        )
        return {"initiative_label": result.get("initiativeLabel") or {}}

    def _delete_initiative_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        self._mutate_by_id("initiativeLabelDelete", params["label_id"], credentials)
        return {"deleted_initiative_label_id": params["label_id"]}

    def _retire_initiative_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        result = self._mutate_by_id(
            "initiativeLabelRetire",
            params["label_id"],
            credentials,
            f"initiativeLabel {{ {_INITIATIVE_LABEL_FIELDS} }}",
        )
        return {"initiative_label": result.get("initiativeLabel") or {}}

    def _restore_initiative_label(self, params: dict, credentials: dict) -> dict:
        _require(params, "label_id")
        result = self._mutate_by_id(
            "initiativeLabelRestore",
            params["label_id"],
            credentials,
            f"initiativeLabel {{ {_INITIATIVE_LABEL_FIELDS} }}",
        )
        return {"initiative_label": result.get("initiativeLabel") or {}}

    def _initiative_label_op(self, op: str, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id", "label_id")
        result = self._mutate(
            op,
            {"id": "String!", "labelId": "String!"},
            "initiative { id name labels { nodes { id name } } }",
            {"id": params["initiative_id"], "labelId": params["label_id"]},
            credentials,
        )
        return {"initiative": result.get("initiative") or {}}

    def _add_initiative_label(self, params: dict, credentials: dict) -> dict:
        return self._initiative_label_op("initiativeAddLabel", params, credentials)

    def _remove_initiative_label(self, params: dict, credentials: dict) -> dict:
        return self._initiative_label_op("initiativeRemoveLabel", params, credentials)

    # ── Initiative relations ─────────────────────────────────────

    def _list_initiative_relations(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $includeArchived: Boolean) {{
                initiativeRelations(
                    first: $first, after: $after, includeArchived: $includeArchived
                ) {{
                    nodes {{ {_INITIATIVE_RELATION_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        nodes, page_info = self._paged(
            query, credentials, variables, ["initiativeRelations"]
        )
        return {"initiative_relations": nodes, "page_info": page_info}

    def _get_initiative_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        relation = self._fetch(
            "initiativeRelation",
            _INITIATIVE_RELATION_FIELDS,
            params["relation_id"],
            credentials,
        )
        return {"initiative_relation": relation}

    def _create_initiative_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "initiative_id", "related_initiative_id")
        input_obj = _build_input(
            params,
            {
                "initiative_id": "initiativeId",
                "related_initiative_id": "relatedInitiativeId",
                "sort_order": "sortOrder",
            },
        )
        result = self._mutate(
            "initiativeRelationCreate",
            {"input": "InitiativeRelationCreateInput!"},
            f"initiativeRelation {{ {_INITIATIVE_RELATION_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"initiative_relation": result.get("initiativeRelation") or {}}

    def _update_initiative_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        if params.get("sort_order") is None:
            raise ExecutionError(BAD_REQUEST, "sort_order is required")
        result = self._mutate(
            "initiativeRelationUpdate",
            {"id": "String!", "input": "InitiativeRelationUpdateInput!"},
            f"initiativeRelation {{ {_INITIATIVE_RELATION_FIELDS} }}",
            {"id": params["relation_id"], "input": {"sortOrder": params["sort_order"]}},
            credentials,
        )
        return {"initiative_relation": result.get("initiativeRelation") or {}}

    def _delete_initiative_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        self._mutate_by_id(
            "initiativeRelationDelete", params["relation_id"], credentials
        )
        return {"deleted_relation_id": params["relation_id"]}

    # ── Initiative and project extras ────────────────────────────

    def _get_initiative_project_link(self, params: dict, credentials: dict) -> dict:
        _require(params, "link_id")
        link = self._fetch(
            "initiativeToProject",
            _INITIATIVE_PROJECT_LINK_FIELDS,
            params["link_id"],
            credentials,
        )
        return {"initiative_to_project": link}

    def _reorder_initiative_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "link_id")
        if params.get("sort_order") is None:
            raise ExecutionError(BAD_REQUEST, "sort_order is required")
        result = self._mutate(
            "initiativeToProjectUpdate",
            {"id": "String!", "input": "InitiativeToProjectUpdateInput!"},
            f"initiativeToProject {{ {_INITIATIVE_PROJECT_LINK_FIELDS} }}",
            {"id": params["link_id"], "input": {"sortOrder": params["sort_order"]}},
            credentials,
        )
        return {"initiative_to_project": result.get("initiativeToProject") or {}}

    def _update_reminder(
        self, op: str, id_param: str, id_arg: str, params: dict, credentials: dict
    ) -> dict:
        _require(params, id_param)
        arg_types = {id_arg: "String!", "userId": "String"}
        variables: dict = {id_arg: params[id_param]}
        if params.get("user_id"):
            variables["userId"] = params["user_id"]
        self._mutate(op, arg_types, "", variables, credentials)
        return {id_param: params[id_param], "reminded": True}

    def _remind_initiative_update(self, params: dict, credentials: dict) -> dict:
        return self._update_reminder(
            "createInitiativeUpdateReminder",
            "initiative_id",
            "initiativeId",
            params,
            credentials,
        )

    def _remind_project_update(self, params: dict, credentials: dict) -> dict:
        return self._update_reminder(
            "createProjectUpdateReminder",
            "project_id",
            "projectId",
            params,
            credentials,
        )

    def _disable_project_sync(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "sync_source")
        result = self._mutate(
            "projectExternalSyncDisable",
            {"projectId": "String!", "syncSource": "ExternalSyncService!"},
            f"project {{ {_PROJECT_SUMMARY} }}",
            {"projectId": params["project_id"], "syncSource": params["sync_source"]},
            credentials,
        )
        return {"project": result.get("project") or {}}

    # ── Issue extras ─────────────────────────────────────────────

    def _issue_share_op(self, op: str, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id", "user_id")
        result = self._mutate(
            op,
            {"id": "String!", "userId": "String!"},
            f"issue {{ {_ISSUE_SUMMARY} }}",
            {"id": params["issue_id"], "userId": params["user_id"]},
            credentials,
        )
        return {"issue": _annotate_priority(result.get("issue") or {})}

    def _share_issue(self, params: dict, credentials: dict) -> dict:
        return self._issue_share_op("issueShare", params, credentials)

    def _unshare_issue(self, params: dict, credentials: dict) -> dict:
        return self._issue_share_op("issueUnshare", params, credentials)

    def _disable_issue_sync(self, params: dict, credentials: dict) -> dict:
        _require(params, "attachment_id")
        result = self._mutate(
            "issueExternalSyncDisable",
            {"attachmentId": "String!"},
            f"issue {{ {_ISSUE_SUMMARY} }}",
            {"attachmentId": params["attachment_id"]},
            credentials,
        )
        return {"issue": _annotate_priority(result.get("issue") or {})}

    def _find_issues_by_figma_file(self, params: dict, credentials: dict) -> dict:
        _require(params, "file_key")
        query = f"""
            query ($fileKey: String!, $first: Int!, $after: String) {{
                issueFigmaFileKeySearch(
                    fileKey: $fileKey, first: $first, after: $after
                ) {{
                    nodes {{ {_ISSUE_SUMMARY} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        variables["fileKey"] = params["file_key"]
        nodes, page_info = self._paged(
            query, credentials, variables, ["issueFigmaFileKeySearch"]
        )
        return {
            "issues": [_annotate_priority(n) for n in nodes],
            "page_info": page_info,
        }

    # ── Comments (workspace) ─────────────────────────────────────

    def _list_all_comments(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query (
                $first: Int!, $after: String, $filter: CommentFilter,
                $includeArchived: Boolean
            ) {{
                comments(
                    first: $first, after: $after, filter: $filter,
                    includeArchived: $includeArchived
                ) {{
                    nodes {{
                        {_COMMENT_FIELDS}
                        projectUpdate {{ id }} initiativeUpdate {{ id }}
                        documentContent {{ id document {{ id title }} }}
                    }}
                    {_PAGE_INFO}
                }}
            }}
        """
        filt: dict = {}
        if params.get("user_id"):
            filt["user"] = {"id": {"eq": params["user_id"]}}
        if params.get("issue_id"):
            filt["issue"] = {"id": {"eq": params["issue_id"]}}
        if params.get("project_update_id"):
            filt["projectUpdate"] = {"id": {"eq": params["project_update_id"]}}
        if params.get("initiative_update_id"):
            filt["initiativeUpdate"] = {"id": {"eq": params["initiative_update_id"]}}
        if params.get("document_id"):
            filt["documentContent"] = {
                "document": {"id": {"eq": params["document_id"]}}
            }
        if params.get("body_contains"):
            filt["body"] = {"containsIgnoreCase": params["body_contains"]}
        variables = _page_vars(params, 50)
        if filt:
            variables["filter"] = filt
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        nodes, page_info = self._paged(query, credentials, variables, ["comments"])
        return {"comments": nodes, "page_info": page_info}

    def _comment_create(self, input_obj: dict, credentials: dict) -> dict:
        result = self._mutate(
            "commentCreate",
            {"input": "CommentCreateInput!"},
            f"comment {{ {_COMMENT_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"comment": result.get("comment") or {}}

    def _create_update_comment(self, params: dict, credentials: dict) -> dict:
        _require(params, "body")
        target = _build_input(
            params,
            {
                "project_update_id": "projectUpdateId",
                "initiative_update_id": "initiativeUpdateId",
            },
        )
        if len(target) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of project_update_id, initiative_update_id is required",
            )
        input_obj = {
            **target,
            "body": params["body"],
            **_build_input(params, {"parent_id": "parentId"}),
        }
        return self._comment_create(input_obj, credentials)

    def _document_content_id(self, document_id: str, credentials: dict) -> str:
        document = self._fetch(
            "document", "id documentContentId", document_id, credentials
        )
        content_id = document.get("documentContentId")
        if not content_id:
            raise ExecutionError(NOT_FOUND, f"document {document_id} has no content")
        return content_id

    def _create_document_comment(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_id", "body")
        input_obj = {
            "documentContentId": self._document_content_id(
                params["document_id"], credentials
            ),
            "body": params["body"],
            **_build_input(
                params, {"parent_id": "parentId", "quoted_text": "quotedText"}
            ),
        }
        return self._comment_create(input_obj, credentials)

    # ── Teams and documents (extra) ──────────────────────────────

    def _list_administrable_teams(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String) {{
                administrableTeams(first: $first, after: $after) {{
                    nodes {{ {_TEAM_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        nodes, page_info = self._paged(
            query, credentials, _page_vars(params, 50), ["administrableTeams"]
        )
        return {"teams": nodes, "page_info": page_info}

    def _delete_team_cycles(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        result = self._mutate_by_id(
            "teamCyclesDelete",
            params["team_id"],
            credentials,
            f"team {{ {_TEAM_FIELDS} }}",
        )
        return {"team": result.get("team") or {}}

    def _get_document_history(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_id")
        content_id = self._document_content_id(params["document_id"], credentials)
        query = """
            query ($id: String!) {
                documentContentHistory(id: $id) {
                    success
                    history {
                        id createdAt contentDataSnapshotAt actorIds
                        contentData metadata
                    }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"id": content_id})
        payload = data.get("documentContentHistory") or {}
        return {
            "document_id": params["document_id"],
            "history": payload.get("history") or [],
        }

    # ── Users and settings ───────────────────────────────────────

    _USER_SETTINGS_INPUT_FIELDS = {
        "subscribed_to_changelog": "subscribedToChangelog",
        "subscribed_to_dpa": "subscribedToDPA",
        "subscribed_to_invite_accepted": "subscribedToInviteAccepted",
        "subscribed_to_privacy_legal_updates": "subscribedToPrivacyLegalUpdates",
    }
    _USER_INPUT_FIELDS = {
        "name": "name",
        "display_name": "displayName",
        "description": "description",
        "title": "title",
        "timezone": "timezone",
        "status_emoji": "statusEmoji",
        "status_label": "statusLabel",
        "status_until_at": "statusUntilAt",
        "avatar_url": "avatarUrl",
    }

    def _get_user_settings(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            f"query {{ userSettings {{ {_USER_SETTINGS_FIELDS} }} }}", credentials
        )
        return {"user_settings": data.get("userSettings") or {}}

    def _update_user_settings(self, params: dict, credentials: dict) -> dict:
        update = _build_input(params, self._USER_SETTINGS_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        current = self._graphql("query { userSettings { id } }", credentials)
        settings_id = (current.get("userSettings") or {}).get("id")
        if not settings_id:
            raise ExecutionError(NOT_FOUND, "user settings not found")
        result = self._mutate(
            "userSettingsUpdate",
            {"id": "String!", "input": "UserSettingsUpdateInput!"},
            f"userSettings {{ {_USER_SETTINGS_FIELDS} }}",
            {"id": settings_id, "input": update},
            credentials,
        )
        return {"user_settings": result.get("userSettings") or {}}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        update = _build_input(params, self._USER_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "userUpdate",
            {"id": "String!", "input": "UserUpdateInput!"},
            f"user {{ {_USER_FIELDS} }}",
            {"id": params["user_id"], "input": update},
            credentials,
        )
        return {"user": result.get("user") or {}}

    def _change_user_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id", "role")
        self._mutate(
            "userChangeRole",
            {"id": "String!", "role": "UserRoleType!"},
            "",
            {"id": params["user_id"], "role": params["role"]},
            credentials,
        )
        return {"user_id": params["user_id"], "role": params["role"]}

    def _suspend_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        self._mutate_by_id("userSuspend", params["user_id"], credentials)
        return {"suspended_user_id": params["user_id"]}

    def _unsuspend_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        self._mutate_by_id("userUnsuspend", params["user_id"], credentials)
        return {"unsuspended_user_id": params["user_id"]}

    # ── Webhooks ─────────────────────────────────────────────────

    _WEBHOOK_INPUT_FIELDS = {
        "url": "url",
        "resource_types": "resourceTypes",
        "label": "label",
        "enabled": "enabled",
        "secret": "secret",
    }

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $includeArchived: Boolean) {{
                webhooks(
                    first: $first, after: $after, includeArchived: $includeArchived
                ) {{
                    nodes {{ {_WEBHOOK_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        nodes, page_info = self._paged(query, credentials, variables, ["webhooks"])
        return {"webhooks": nodes, "page_info": page_info}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "webhook_id")
        selection = (
            f"{_WEBHOOK_FIELDS} "
            "failures { id createdAt httpStatus responseOrError executionId }"
        )
        webhook = self._fetch("webhook", selection, params["webhook_id"], credentials)
        return {"webhook": webhook}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "url", "resource_types")
        if not params.get("team_id") and not params.get("all_public_teams"):
            raise ExecutionError(
                BAD_REQUEST, "team_id or all_public_teams=true is required"
            )
        input_obj = _build_input(
            params,
            {
                **self._WEBHOOK_INPUT_FIELDS,
                "team_id": "teamId",
                "all_public_teams": "allPublicTeams",
            },
        )
        result = self._mutate(
            "webhookCreate",
            {"input": "WebhookCreateInput!"},
            f"webhook {{ {_WEBHOOK_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"webhook": result.get("webhook") or {}}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "webhook_id")
        update = _build_input(params, self._WEBHOOK_INPUT_FIELDS)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "webhookUpdate",
            {"id": "String!", "input": "WebhookUpdateInput!"},
            f"webhook {{ {_WEBHOOK_FIELDS} }}",
            {"id": params["webhook_id"], "input": update},
            credentials,
        )
        return {"webhook": result.get("webhook") or {}}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "webhook_id")
        self._mutate_by_id("webhookDelete", params["webhook_id"], credentials)
        return {"deleted_webhook_id": params["webhook_id"]}

    # ── Audit log ────────────────────────────────────────────────

    def _list_audit_entries(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $filter: AuditEntryFilter) {{
                auditEntries(first: $first, after: $after, filter: $filter) {{
                    nodes {{
                        id type createdAt ip countryCode metadata
                        actorId actor {{ id name email }}
                    }}
                    {_PAGE_INFO}
                }}
            }}
        """
        filt: dict = {}
        if params.get("type"):
            filt["type"] = {"eq": params["type"]}
        if params.get("actor_id"):
            filt["actor"] = {"id": {"eq": params["actor_id"]}}
        created = _build_input(params, {"created_after": "gt", "created_before": "lt"})
        if created:
            filt["createdAt"] = created
        variables = _page_vars(params, 50)
        if filt:
            variables["filter"] = filt
        nodes, page_info = self._paged(query, credentials, variables, ["auditEntries"])
        return {"audit_entries": nodes, "page_info": page_info}

    def _list_audit_entry_types(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            "query { auditEntryTypes { type description } }", credentials
        )
        return {"audit_entry_types": data.get("auditEntryTypes") or []}

    # ── Invites ──────────────────────────────────────────────────

    def _list_organization_invites(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String) {{
                organizationInvites(first: $first, after: $after) {{
                    nodes {{ {_INVITE_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        nodes, page_info = self._paged(
            query, credentials, _page_vars(params, 50), ["organizationInvites"]
        )
        return {"invites": nodes, "page_info": page_info}

    def _get_organization_invite(self, params: dict, credentials: dict) -> dict:
        _require(params, "invite_id")
        invite = self._fetch(
            "organizationInvite", _INVITE_FIELDS, params["invite_id"], credentials
        )
        return {"invite": invite}

    def _create_organization_invite(self, params: dict, credentials: dict) -> dict:
        _require(params, "email")
        input_obj = _build_input(
            params, {"email": "email", "role": "role", "team_ids": "teamIds"}
        )
        result = self._mutate(
            "organizationInviteCreate",
            {"input": "OrganizationInviteCreateInput!"},
            f"organizationInvite {{ {_INVITE_FIELDS} }}",
            {"input": input_obj},
            credentials,
        )
        return {"invite": result.get("organizationInvite") or {}}

    def _update_organization_invite(self, params: dict, credentials: dict) -> dict:
        _require(params, "invite_id")
        if not isinstance(params.get("team_ids"), list):
            raise ExecutionError(BAD_REQUEST, "team_ids is required")
        result = self._mutate(
            "organizationInviteUpdate",
            {"id": "String!", "input": "OrganizationInviteUpdateInput!"},
            f"organizationInvite {{ {_INVITE_FIELDS} }}",
            {"id": params["invite_id"], "input": {"teamIds": params["team_ids"]}},
            credentials,
        )
        return {"invite": result.get("organizationInvite") or {}}

    def _delete_organization_invite(self, params: dict, credentials: dict) -> dict:
        _require(params, "invite_id")
        self._mutate_by_id("organizationInviteDelete", params["invite_id"], credentials)
        return {"deleted_invite_id": params["invite_id"]}

    def _resend_organization_invite(self, params: dict, credentials: dict) -> dict:
        _require(params, "invite_id")
        self._mutate_by_id("resendOrganizationInvite", params["invite_id"], credentials)
        return {"resent_invite_id": params["invite_id"]}

    # ── Generic entity helpers ───────────────────────────────────

    def _list_connection(
        self,
        field: str,
        selection: str,
        params: dict,
        credentials: dict,
        filter_type: Optional[str] = None,
        filt: Optional[dict] = None,
    ) -> tuple:
        decl = "$first: Int!, $after: String, $includeArchived: Boolean"
        call = "first: $first, after: $after, includeArchived: $includeArchived"
        if filter_type:
            decl += f", $filter: {filter_type}"
            call += ", filter: $filter"
        query = (
            f"query ({decl}) {{ {field}({call}) "
            f"{{ nodes {{ {selection} }} {_PAGE_INFO} }} }}"
        )
        variables = _page_vars(params, 50)
        if filt:
            variables["filter"] = filt
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        return self._paged(query, credentials, variables, [field])

    def _create_entity(
        self,
        op: str,
        input_type: str,
        key: str,
        selection: str,
        input_obj: dict,
        credentials: dict,
    ) -> dict:
        result = self._mutate(
            op,
            {"input": f"{input_type}!"},
            f"{key} {{ {selection} }}",
            {"input": input_obj},
            credentials,
        )
        return result.get(key) or {}

    def _update_entity(
        self,
        op: str,
        input_type: str,
        key: str,
        selection: str,
        entity_id: str,
        update: dict,
        credentials: dict,
    ) -> dict:
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            op,
            {"id": "String!", "input": f"{input_type}!"},
            f"{key} {{ {selection} }}",
            {"id": entity_id, "input": update},
            credentials,
        )
        return result.get(key) or {}

    # ── Customers ────────────────────────────────────────────────

    _CUSTOMER_INPUT_FIELDS = {
        "name": "name",
        "domains": "domains",
        "external_ids": "externalIds",
        "main_source_id": "mainSourceId",
        "logo_url": "logoUrl",
        "owner_id": "ownerId",
        "revenue": "revenue",
        "size": "size",
        "slack_channel_id": "slackChannelId",
        "status_id": "statusId",
        "tier_id": "tierId",
    }
    _CUSTOMER_NEED_INPUT_FIELDS = {
        "customer_id": "customerId",
        "customer_external_id": "customerExternalId",
        "issue_id": "issueId",
        "body": "body",
        "priority": "priority",
        "attachment_url": "attachmentUrl",
    }
    _CUSTOMER_STATUS_INPUT_FIELDS = {
        "name": "name",
        "display_name": "displayName",
        "description": "description",
        "color": "color",
        "position": "position",
    }

    def _list_customers(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("name_contains"):
            filt["name"] = {"containsIgnoreCase": params["name_contains"]}
        if params.get("domain"):
            filt["domains"] = {"some": {"eq": params["domain"]}}
        if params.get("status_id"):
            filt["status"] = {"id": {"eq": params["status_id"]}}
        if params.get("tier_id"):
            filt["tier"] = {"id": {"eq": params["tier_id"]}}
        if params.get("owner_id"):
            filt["owner"] = {"id": {"eq": params["owner_id"]}}
        nodes, page_info = self._list_connection(
            "customers", _CUSTOMER_FIELDS, params, credentials, "CustomerFilter", filt
        )
        return {"customers": nodes, "page_info": page_info}

    def _get_customer(self, params: dict, credentials: dict) -> dict:
        _require(params, "customer_id")
        selection = f"{_CUSTOMER_FIELDS} needs {{ {_CUSTOMER_NEED_FIELDS} }}"
        customer = self._fetch(
            "customer", selection, params["customer_id"], credentials
        )
        return {"customer": customer}

    def _create_customer(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        customer = self._create_entity(
            "customerCreate",
            "CustomerCreateInput",
            "customer",
            _CUSTOMER_FIELDS,
            _build_input(params, self._CUSTOMER_INPUT_FIELDS),
            credentials,
        )
        return {"customer": customer}

    def _update_customer(self, params: dict, credentials: dict) -> dict:
        _require(params, "customer_id")
        customer = self._update_entity(
            "customerUpdate",
            "CustomerUpdateInput",
            "customer",
            _CUSTOMER_FIELDS,
            params["customer_id"],
            _build_input(params, self._CUSTOMER_INPUT_FIELDS),
            credentials,
        )
        return {"customer": customer}

    def _upsert_customer(self, params: dict, credentials: dict) -> dict:
        if not params.get("customer_id") and not params.get("external_id"):
            raise ExecutionError(BAD_REQUEST, "customer_id or external_id is required")
        if params.get("tier_id") and params.get("tier_name"):
            raise ExecutionError(BAD_REQUEST, "pass tier_id or tier_name, not both")
        fields = {
            k: v
            for k, v in self._CUSTOMER_INPUT_FIELDS.items()
            if k not in {"external_ids", "main_source_id"}
        }
        input_obj = _build_input(
            params,
            {
                **fields,
                "customer_id": "id",
                "external_id": "externalId",
                "tier_name": "tierName",
            },
        )
        customer = self._create_entity(
            "customerUpsert",
            "CustomerUpsertInput",
            "customer",
            _CUSTOMER_FIELDS,
            input_obj,
            credentials,
        )
        return {"customer": customer}

    def _merge_customers(self, params: dict, credentials: dict) -> dict:
        _require(params, "source_customer_id", "target_customer_id")
        if params["source_customer_id"] == params["target_customer_id"]:
            raise ExecutionError(BAD_REQUEST, "source and target must differ")
        result = self._mutate(
            "customerMerge",
            {"sourceCustomerId": "String!", "targetCustomerId": "String!"},
            f"customer {{ {_CUSTOMER_FIELDS} }}",
            {
                "sourceCustomerId": params["source_customer_id"],
                "targetCustomerId": params["target_customer_id"],
            },
            credentials,
        )
        return {
            "customer": result.get("customer") or {},
            "merged_customer_id": params["source_customer_id"],
        }

    def _unsync_customer(self, params: dict, credentials: dict) -> dict:
        _require(params, "customer_id")
        result = self._mutate_by_id(
            "customerUnsync",
            params["customer_id"],
            credentials,
            f"customer {{ {_CUSTOMER_FIELDS} }}",
        )
        return {"customer": result.get("customer") or {}}

    def _delete_customer(self, params: dict, credentials: dict) -> dict:
        _require(params, "customer_id")
        self._mutate_by_id("customerDelete", params["customer_id"], credentials)
        return {"deleted_customer_id": params["customer_id"]}

    def _list_customer_needs(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("customer_id"):
            filt["customer"] = {"id": {"eq": params["customer_id"]}}
        if params.get("issue_id"):
            filt["issue"] = {"id": {"eq": params["issue_id"]}}
        if params.get("project_id"):
            filt["project"] = {"id": {"eq": params["project_id"]}}
        if params.get("important_only"):
            filt["priority"] = {"eq": 1}
        nodes, page_info = self._list_connection(
            "customerNeeds",
            _CUSTOMER_NEED_FIELDS,
            params,
            credentials,
            "CustomerNeedFilter",
            filt,
        )
        return {"customer_needs": nodes, "page_info": page_info}

    def _get_customer_need(self, params: dict, credentials: dict) -> dict:
        _require(params, "need_id")
        need = self._fetch(
            "customerNeed", _CUSTOMER_NEED_FIELDS, params["need_id"], credentials
        )
        return {"customer_need": need}

    def _create_customer_need(self, params: dict, credentials: dict) -> dict:
        if params.get("customer_id") and params.get("customer_external_id"):
            raise ExecutionError(
                BAD_REQUEST, "pass customer_id or customer_external_id, not both"
            )
        if not params.get("issue_id") and not params.get("attachment_id"):
            raise ExecutionError(BAD_REQUEST, "issue_id or attachment_id is required")
        input_obj = _build_input(
            params,
            {
                **self._CUSTOMER_NEED_INPUT_FIELDS,
                "attachment_id": "attachmentId",
                "comment_id": "commentId",
            },
        )
        need = self._create_entity(
            "customerNeedCreate",
            "CustomerNeedCreateInput",
            "need",
            _CUSTOMER_NEED_FIELDS,
            input_obj,
            credentials,
        )
        return {"customer_need": need}

    def _create_customer_need_from_attachment(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "attachment_id")
        need = self._create_entity(
            "customerNeedCreateFromAttachment",
            "CustomerNeedCreateFromAttachmentInput",
            "need",
            _CUSTOMER_NEED_FIELDS,
            {"attachmentId": params["attachment_id"]},
            credentials,
        )
        return {"customer_need": need}

    def _update_customer_need(self, params: dict, credentials: dict) -> dict:
        _require(params, "need_id")
        update = _build_input(
            params,
            {
                **self._CUSTOMER_NEED_INPUT_FIELDS,
                "apply_priority_to_related_needs": "applyPriorityToRelatedNeeds",
            },
        )
        clear = bool(params.get("clear_attachment"))
        if not update and not clear:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "customerNeedUpdate",
            {
                "id": "String!",
                "input": "CustomerNeedUpdateInput!",
                "clearAttachment": "Boolean",
            },
            f"need {{ {_CUSTOMER_NEED_FIELDS} }} updatedRelatedNeeds {{ id }}",
            {"id": params["need_id"], "input": update, "clearAttachment": clear},
            credentials,
        )
        return {
            "customer_need": result.get("need") or {},
            "updated_related_need_ids": [
                n.get("id") for n in result.get("updatedRelatedNeeds") or []
            ],
        }

    def _archive_customer_need(self, params: dict, credentials: dict) -> dict:
        _require(params, "need_id")
        self._mutate_by_id("customerNeedArchive", params["need_id"], credentials)
        return {"archived_need_id": params["need_id"]}

    def _unarchive_customer_need(self, params: dict, credentials: dict) -> dict:
        _require(params, "need_id")
        self._mutate_by_id("customerNeedUnarchive", params["need_id"], credentials)
        return {"unarchived_need_id": params["need_id"]}

    def _delete_customer_need(self, params: dict, credentials: dict) -> dict:
        _require(params, "need_id")
        variables: dict = {"id": params["need_id"]}
        arg_types = {"id": "String!"}
        if "keep_attachment" in params:
            arg_types["keepAttachment"] = "Boolean"
            variables["keepAttachment"] = bool(params["keep_attachment"])
        self._mutate("customerNeedDelete", arg_types, "", variables, credentials)
        return {"deleted_need_id": params["need_id"]}

    def _list_customer_statuses(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "customerStatuses", _CUSTOMER_STATUS_FIELDS, params, credentials
        )
        return {"customer_statuses": nodes, "page_info": page_info}

    def _get_customer_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "status_id")
        status = self._fetch(
            "customerStatus", _CUSTOMER_STATUS_FIELDS, params["status_id"], credentials
        )
        return {"customer_status": status}

    def _create_customer_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "color")
        if not params.get("name") and not params.get("display_name"):
            raise ExecutionError(BAD_REQUEST, "name or display_name is required")
        status = self._create_entity(
            "customerStatusCreate",
            "CustomerStatusCreateInput",
            "status",
            _CUSTOMER_STATUS_FIELDS,
            _build_input(params, self._CUSTOMER_STATUS_INPUT_FIELDS),
            credentials,
        )
        return {"customer_status": status}

    def _update_customer_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "status_id")
        status = self._update_entity(
            "customerStatusUpdate",
            "CustomerStatusUpdateInput",
            "status",
            _CUSTOMER_STATUS_FIELDS,
            params["status_id"],
            _build_input(params, self._CUSTOMER_STATUS_INPUT_FIELDS),
            credentials,
        )
        return {"customer_status": status}

    def _delete_customer_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "status_id")
        self._mutate_by_id("customerStatusDelete", params["status_id"], credentials)
        return {"deleted_status_id": params["status_id"]}

    def _list_customer_tiers(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "customerTiers", _CUSTOMER_TIER_FIELDS, params, credentials
        )
        return {"customer_tiers": nodes, "page_info": page_info}

    def _get_customer_tier(self, params: dict, credentials: dict) -> dict:
        _require(params, "tier_id")
        tier = self._fetch(
            "customerTier", _CUSTOMER_TIER_FIELDS, params["tier_id"], credentials
        )
        return {"customer_tier": tier}

    def _create_customer_tier(self, params: dict, credentials: dict) -> dict:
        _require(params, "color")
        if not params.get("name") and not params.get("display_name"):
            raise ExecutionError(BAD_REQUEST, "name or display_name is required")
        tier = self._create_entity(
            "customerTierCreate",
            "CustomerTierCreateInput",
            "tier",
            _CUSTOMER_TIER_FIELDS,
            _build_input(params, self._CUSTOMER_STATUS_INPUT_FIELDS),
            credentials,
        )
        return {"customer_tier": tier}

    def _update_customer_tier(self, params: dict, credentials: dict) -> dict:
        _require(params, "tier_id")
        tier = self._update_entity(
            "customerTierUpdate",
            "CustomerTierUpdateInput",
            "tier",
            _CUSTOMER_TIER_FIELDS,
            params["tier_id"],
            _build_input(params, self._CUSTOMER_STATUS_INPUT_FIELDS),
            credentials,
        )
        return {"customer_tier": tier}

    def _delete_customer_tier(self, params: dict, credentials: dict) -> dict:
        _require(params, "tier_id")
        self._mutate_by_id("customerTierDelete", params["tier_id"], credentials)
        return {"deleted_tier_id": params["tier_id"]}

    # ── Releases ─────────────────────────────────────────────────

    def _child_connection(
        self,
        parent: str,
        parent_id: str,
        field: str,
        selection: str,
        params: dict,
        credentials: dict,
    ) -> tuple:
        query = f"""
            query (
                $id: String!, $first: Int!, $after: String,
                $includeArchived: Boolean
            ) {{
                {parent}(id: $id) {{
                    {field}(
                        first: $first, after: $after,
                        includeArchived: $includeArchived
                    ) {{
                        nodes {{ {selection} }}
                        {_PAGE_INFO}
                    }}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        variables["id"] = parent_id
        if "include_archived" in params:
            variables["includeArchived"] = bool(params["include_archived"])
        return self._paged(query, credentials, variables, [parent, field])

    _RELEASE_PIPELINE_INPUT_FIELDS = {
        "name": "name",
        "type": "type",
        "slug_id": "slugId",
        "team_ids": "teamIds",
        "is_production": "isProduction",
        "include_path_patterns": "includePathPatterns",
        "auto_generate_release_notes": "autoGenerateReleaseNotesOnCompletion",
        "rollover_issues_on_completion": "rolloverIssuesOnCompletion",
    }
    _RELEASE_STAGE_INPUT_FIELDS = {
        "name": "name",
        "color": "color",
        "position": "position",
        "frozen": "frozen",
    }
    _RELEASE_INPUT_FIELDS = {
        "name": "name",
        "version": "version",
        "description": "description",
        "commit_sha": "commitSha",
        "stage_id": "stageId",
        "start_date": "startDate",
        "target_date": "targetDate",
        "started_at": "startedAt",
        "completed_at": "completedAt",
    }
    _RELEASE_NOTE_INPUT_FIELDS = {
        "title": "title",
        "content": "content",
        "release_ids": "releaseIds",
        "range_from_release_id": "rangeFromReleaseId",
        "range_to_release_id": "rangeToReleaseId",
    }

    def _list_release_pipelines(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("team_id"):
            filt["teams"] = {"some": {"id": {"eq": params["team_id"]}}}
        if params.get("type"):
            filt["type"] = {"eq": params["type"]}
        if "is_production" in params:
            filt["isProduction"] = {"eq": bool(params["is_production"])}
        nodes, page_info = self._list_connection(
            "releasePipelines",
            _RELEASE_PIPELINE_FIELDS,
            params,
            credentials,
            "ReleasePipelineFilter",
            filt,
        )
        return {"release_pipelines": nodes, "page_info": page_info}

    def _get_release_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        selection = (
            f"{_RELEASE_PIPELINE_FIELDS} "
            f"stages {{ nodes {{ {_RELEASE_STAGE_FIELDS} }} }}"
        )
        pipeline = self._fetch(
            "releasePipeline", selection, params["pipeline_id"], credentials
        )
        return {"release_pipeline": pipeline}

    def _create_release_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        pipeline = self._create_entity(
            "releasePipelineCreate",
            "ReleasePipelineCreateInput",
            "releasePipeline",
            _RELEASE_PIPELINE_FIELDS,
            _build_input(params, self._RELEASE_PIPELINE_INPUT_FIELDS),
            credentials,
        )
        return {"release_pipeline": pipeline}

    def _update_release_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        pipeline = self._update_entity(
            "releasePipelineUpdate",
            "ReleasePipelineUpdateInput",
            "releasePipeline",
            _RELEASE_PIPELINE_FIELDS,
            params["pipeline_id"],
            _build_input(params, self._RELEASE_PIPELINE_INPUT_FIELDS),
            credentials,
        )
        return {"release_pipeline": pipeline}

    def _archive_release_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        self._mutate_by_id("releasePipelineArchive", params["pipeline_id"], credentials)
        return {"archived_pipeline_id": params["pipeline_id"]}

    def _unarchive_release_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        self._mutate_by_id(
            "releasePipelineUnarchive", params["pipeline_id"], credentials
        )
        return {"unarchived_pipeline_id": params["pipeline_id"]}

    def _delete_release_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        self._mutate_by_id("releasePipelineDelete", params["pipeline_id"], credentials)
        return {"deleted_pipeline_id": params["pipeline_id"]}

    def _list_release_stages(self, params: dict, credentials: dict) -> dict:
        if not params.get("pipeline_id"):
            filt = {"type": {"eq": params["type"]}} if params.get("type") else None
            nodes, page_info = self._list_connection(
                "releaseStages",
                _RELEASE_STAGE_FIELDS,
                params,
                credentials,
                "ReleaseStageFilter",
                filt,
            )
            return {"release_stages": nodes, "page_info": page_info}
        nodes, page_info = self._child_connection(
            "releasePipeline",
            params["pipeline_id"],
            "stages",
            _RELEASE_STAGE_FIELDS,
            params,
            credentials,
        )
        if params.get("type"):
            nodes = [n for n in nodes if n.get("type") == params["type"]]
        return {"release_stages": nodes, "page_info": page_info}

    def _get_release_stage(self, params: dict, credentials: dict) -> dict:
        _require(params, "stage_id")
        stage = self._fetch(
            "releaseStage", _RELEASE_STAGE_FIELDS, params["stage_id"], credentials
        )
        return {"release_stage": stage}

    def _create_release_stage(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id", "name", "color", "type")
        if params.get("position") is None:
            raise ExecutionError(BAD_REQUEST, "position is required")
        input_obj = {
            "pipelineId": params["pipeline_id"],
            "type": params["type"],
            **_build_input(params, self._RELEASE_STAGE_INPUT_FIELDS),
        }
        stage = self._create_entity(
            "releaseStageCreate",
            "ReleaseStageCreateInput",
            "releaseStage",
            _RELEASE_STAGE_FIELDS,
            input_obj,
            credentials,
        )
        return {"release_stage": stage}

    def _update_release_stage(self, params: dict, credentials: dict) -> dict:
        _require(params, "stage_id")
        stage = self._update_entity(
            "releaseStageUpdate",
            "ReleaseStageUpdateInput",
            "releaseStage",
            _RELEASE_STAGE_FIELDS,
            params["stage_id"],
            _build_input(params, self._RELEASE_STAGE_INPUT_FIELDS),
            credentials,
        )
        return {"release_stage": stage}

    def _archive_release_stage(self, params: dict, credentials: dict) -> dict:
        _require(params, "stage_id")
        self._mutate_by_id("releaseStageArchive", params["stage_id"], credentials)
        return {"archived_stage_id": params["stage_id"]}

    def _unarchive_release_stage(self, params: dict, credentials: dict) -> dict:
        _require(params, "stage_id")
        self._mutate_by_id("releaseStageUnarchive", params["stage_id"], credentials)
        return {"unarchived_stage_id": params["stage_id"]}

    def _release_filter(self, params: dict) -> dict:
        filt: dict = {}
        if params.get("pipeline_id"):
            filt["pipeline"] = {"id": {"eq": params["pipeline_id"]}}
        stage: dict = {}
        if params.get("stage_id"):
            stage["id"] = {"eq": params["stage_id"]}
        if params.get("stage_type"):
            stage["type"] = {"eq": params["stage_type"]}
        if stage:
            filt["stage"] = stage
        if "has_release_notes" in params:
            filt["hasReleaseNotes"] = {"eq": bool(params["has_release_notes"])}
        return filt

    def _list_releases(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "releases",
            _RELEASE_FIELDS,
            params,
            credentials,
            "ReleaseFilter",
            self._release_filter(params),
        )
        return {"releases": nodes, "page_info": page_info}

    def _search_releases(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($term: String, $first: Int, $filter: ReleaseFilter) {{
                releaseSearch(term: $term, first: $first, filter: $filter) {{
                    {_RELEASE_FIELDS}
                }}
            }}
        """
        variables: dict = {"first": params.get("first") or 25}
        if params.get("query"):
            variables["term"] = params["query"]
        filt = self._release_filter(params)
        if filt:
            variables["filter"] = filt
        data = self._graphql(query, credentials, variables=variables)
        return {"releases": data.get("releaseSearch") or []}

    def _get_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_id")
        selection = (
            f"{_RELEASE_FIELDS} currentProgress "
            "releaseNotes { id title url } links { nodes { id label url } }"
        )
        release = self._fetch("release", selection, params["release_id"], credentials)
        return {"release": release}

    def _list_release_issues(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_id")
        nodes, page_info = self._child_connection(
            "release",
            params["release_id"],
            "issues",
            _ISSUE_SUMMARY,
            params,
            credentials,
        )
        return {
            "issues": [_annotate_priority(n) for n in nodes],
            "page_info": page_info,
        }

    def _create_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id", "name")
        input_obj = {
            "pipelineId": params["pipeline_id"],
            **_build_input(params, self._RELEASE_INPUT_FIELDS),
        }
        release = self._create_entity(
            "releaseCreate",
            "ReleaseCreateInput",
            "release",
            _RELEASE_FIELDS,
            input_obj,
            credentials,
        )
        return {"release": release}

    def _update_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_id")
        release = self._update_entity(
            "releaseUpdate",
            "ReleaseUpdateInput",
            "release",
            _RELEASE_FIELDS,
            params["release_id"],
            _build_input(params, self._RELEASE_INPUT_FIELDS),
            credentials,
        )
        return {"release": release}

    def _release_attachments(self, params: dict) -> dict:
        extra: dict = {}
        if params.get("release_notes"):
            extra["releaseNotes"] = _build_input(
                params["release_notes"], {"content": "content", "title": "title"}
            )
        if params.get("links"):
            extra["links"] = [
                _build_input(link, {"url": "url", "label": "label"})
                for link in params["links"]
            ]
        if params.get("documents"):
            extra["documents"] = [
                _build_input(doc, {"title": "title", "content": "content"})
                for doc in params["documents"]
            ]
        return extra

    def _pipeline_release_mutation(
        self, op: str, input_type: str, input_obj: dict, credentials: dict
    ) -> dict:
        release = self._create_entity(
            op, input_type, "release", _RELEASE_FIELDS, input_obj, credentials
        )
        return {"release": release}

    def _update_release_by_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        input_obj = {
            "pipelineId": params["pipeline_id"],
            **_build_input(
                params,
                {
                    "version": "version",
                    "stage": "stage",
                    "name": "name",
                    "description": "description",
                },
            ),
            **self._release_attachments(params),
        }
        return self._pipeline_release_mutation(
            "releaseUpdateByPipeline",
            "ReleaseUpdateByPipelineInput",
            input_obj,
            credentials,
        )

    def _complete_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        input_obj = {
            "pipelineId": params["pipeline_id"],
            **_build_input(
                params,
                {
                    "version": "version",
                    "commit_sha": "commitSha",
                    "name": "name",
                    "description": "description",
                },
            ),
            **self._release_attachments(params),
        }
        return self._pipeline_release_mutation(
            "releaseComplete", "ReleaseCompleteInput", input_obj, credentials
        )

    def _sync_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id", "commit_sha")
        input_obj = {
            "pipelineId": params["pipeline_id"],
            "commitSha": params["commit_sha"],
            **_build_input(
                params,
                {
                    "version": "version",
                    "name": "name",
                    "description": "description",
                    "preserve_stored_commit_sha": "preserveStoredCommitSha",
                },
            ),
            **self._release_attachments(params),
        }
        ref_fields = {"identifier": "identifier", "commit_sha": "commitSha"}
        for name, gql in (
            ("issue_references", "issueReferences"),
            ("reverted_issue_references", "revertedIssueReferences"),
        ):
            if params.get(name):
                input_obj[gql] = [_build_input(r, ref_fields) for r in params[name]]
        if params.get("pull_request_references"):
            input_obj["pullRequestReferences"] = [
                _build_input(
                    r,
                    {
                        "repository_owner": "repositoryOwner",
                        "repository_name": "repositoryName",
                        "number": "number",
                    },
                )
                for r in params["pull_request_references"]
            ]
        if params.get("repository"):
            input_obj["repository"] = _build_input(
                params["repository"],
                {
                    "owner": "owner",
                    "name": "name",
                    "provider": "provider",
                    "url": "url",
                },
            )
        return self._pipeline_release_mutation(
            "releaseSync", "ReleaseSyncInput", input_obj, credentials
        )

    def _archive_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_id")
        self._mutate_by_id("releaseArchive", params["release_id"], credentials)
        return {"archived_release_id": params["release_id"]}

    def _unarchive_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_id")
        self._mutate_by_id("releaseUnarchive", params["release_id"], credentials)
        return {"unarchived_release_id": params["release_id"]}

    def _delete_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_id")
        self._mutate_by_id("releaseDelete", params["release_id"], credentials)
        return {"deleted_release_id": params["release_id"]}

    def _list_release_notes(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("pipeline_id"):
            filt["pipeline"] = {"id": {"eq": params["pipeline_id"]}}
        if params.get("release_id"):
            filt["release"] = {"id": {"eq": params["release_id"]}}
        nodes, page_info = self._list_connection(
            "releaseNotes",
            _RELEASE_NOTE_FIELDS,
            params,
            credentials,
            "ReleaseNoteFilter",
            filt,
        )
        return {"release_notes": nodes, "page_info": page_info}

    def _get_release_note(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_note_id")
        selection = f"{_RELEASE_NOTE_FIELDS} documentContent {{ content }}"
        note = self._fetch(
            "releaseNote", selection, params["release_note_id"], credentials
        )
        return {"release_note": note}

    def _release_note_range(self, params: dict) -> dict:
        update = _build_input(params, self._RELEASE_NOTE_INPUT_FIELDS)
        has_ids = "releaseIds" in update
        has_from = "rangeFromReleaseId" in update
        has_to = "rangeToReleaseId" in update
        if has_ids and (has_from or has_to):
            raise ExecutionError(
                BAD_REQUEST, "pass release_ids or a release range, not both"
            )
        if has_from != has_to:
            raise ExecutionError(
                BAD_REQUEST,
                "range_from_release_id and range_to_release_id go together",
            )
        return update

    def _create_release_note(self, params: dict, credentials: dict) -> dict:
        _require(params, "pipeline_id")
        update = self._release_note_range(params)
        if "releaseIds" not in update and "rangeFromReleaseId" not in update:
            raise ExecutionError(
                BAD_REQUEST, "release_ids or a release range is required"
            )
        note = self._create_entity(
            "releaseNoteCreate",
            "ReleaseNoteCreateInput",
            "releaseNote",
            _RELEASE_NOTE_FIELDS,
            {"pipelineId": params["pipeline_id"], **update},
            credentials,
        )
        return {"release_note": note}

    def _update_release_note(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_note_id")
        note = self._update_entity(
            "releaseNoteUpdate",
            "ReleaseNoteUpdateInput",
            "releaseNote",
            _RELEASE_NOTE_FIELDS,
            params["release_note_id"],
            self._release_note_range(params),
            credentials,
        )
        return {"release_note": note}

    def _delete_release_note(self, params: dict, credentials: dict) -> dict:
        _require(params, "release_note_id")
        self._mutate_by_id("releaseNoteDelete", params["release_note_id"], credentials)
        return {"deleted_release_note_id": params["release_note_id"]}

    def _list_issue_releases(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id")
        nodes, page_info = self._child_connection(
            "issue",
            params["issue_id"],
            "releases",
            _RELEASE_FIELDS,
            params,
            credentials,
        )
        return {"releases": nodes, "page_info": page_info}

    def _list_issue_release_links(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "issueToReleases", _ISSUE_TO_RELEASE_FIELDS, params, credentials
        )
        return {"issue_release_links": nodes, "page_info": page_info}

    def _get_issue_release_link(self, params: dict, credentials: dict) -> dict:
        _require(params, "link_id")
        link = self._fetch(
            "issueToRelease", _ISSUE_TO_RELEASE_FIELDS, params["link_id"], credentials
        )
        return {"issue_release_link": link}

    def _add_issue_to_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "issue_id", "release_id")
        link = self._create_entity(
            "issueToReleaseCreate",
            "IssueToReleaseCreateInput",
            "issueToRelease",
            _ISSUE_TO_RELEASE_FIELDS,
            {"issueId": params["issue_id"], "releaseId": params["release_id"]},
            credentials,
        )
        return {"issue_release_link": link}

    def _remove_issue_from_release(self, params: dict, credentials: dict) -> dict:
        if params.get("link_id"):
            self._mutate_by_id("issueToReleaseDelete", params["link_id"], credentials)
            return {"deleted_link_id": params["link_id"]}
        _require(params, "issue_id", "release_id")
        self._mutate(
            "issueToReleaseDeleteByIssueAndRelease",
            {"issueId": "String!", "releaseId": "String!"},
            "",
            {"issueId": params["issue_id"], "releaseId": params["release_id"]},
            credentials,
        )
        return {
            "removed_issue_id": params["issue_id"],
            "release_id": params["release_id"],
        }

    # ── Time schedules ───────────────────────────────────────────

    def _time_schedule_input(self, params: dict) -> dict:
        input_obj = _build_input(
            params,
            {
                "name": "name",
                "external_id": "externalId",
                "external_url": "externalUrl",
            },
        )
        if "entries" in params:
            input_obj["entries"] = [
                _build_input(
                    entry,
                    {
                        "starts_at": "startsAt",
                        "ends_at": "endsAt",
                        "user_id": "userId",
                        "user_email": "userEmail",
                    },
                )
                for entry in params["entries"] or []
            ]
        return input_obj

    def _list_time_schedules(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "timeSchedules", _TIME_SCHEDULE_FIELDS, params, credentials
        )
        return {"time_schedules": nodes, "page_info": page_info}

    def _get_time_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "schedule_id")
        schedule = self._fetch(
            "timeSchedule", _TIME_SCHEDULE_FIELDS, params["schedule_id"], credentials
        )
        return {"time_schedule": schedule}

    def _create_time_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        if not isinstance(params.get("entries"), list):
            raise ExecutionError(BAD_REQUEST, "entries is required")
        schedule = self._create_entity(
            "timeScheduleCreate",
            "TimeScheduleCreateInput",
            "timeSchedule",
            _TIME_SCHEDULE_FIELDS,
            self._time_schedule_input(params),
            credentials,
        )
        return {"time_schedule": schedule}

    def _update_time_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "schedule_id")
        schedule = self._update_entity(
            "timeScheduleUpdate",
            "TimeScheduleUpdateInput",
            "timeSchedule",
            _TIME_SCHEDULE_FIELDS,
            params["schedule_id"],
            self._time_schedule_input(params),
            credentials,
        )
        return {"time_schedule": schedule}

    def _upsert_external_time_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "external_id")
        update = self._time_schedule_input(params)
        update.pop("externalId", None)
        result = self._mutate(
            "timeScheduleUpsertExternal",
            {"externalId": "String!", "input": "TimeScheduleUpdateInput!"},
            f"timeSchedule {{ {_TIME_SCHEDULE_FIELDS} }}",
            {"externalId": params["external_id"], "input": update},
            credentials,
        )
        return {"time_schedule": result.get("timeSchedule") or {}}

    def _refresh_time_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "schedule_id")
        result = self._mutate_by_id(
            "timeScheduleRefreshIntegrationSchedule",
            params["schedule_id"],
            credentials,
            f"timeSchedule {{ {_TIME_SCHEDULE_FIELDS} }}",
        )
        return {"time_schedule": result.get("timeSchedule") or {}}

    def _delete_time_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "schedule_id")
        self._mutate_by_id("timeScheduleDelete", params["schedule_id"], credentials)
        return {"deleted_schedule_id": params["schedule_id"]}

    # ── Triage responsibilities ──────────────────────────────────

    def _triage_input(self, params: dict) -> dict:
        input_obj = _build_input(
            params, {"action": "action", "time_schedule_id": "timeScheduleId"}
        )
        if "user_ids" in params:
            input_obj["manualSelection"] = {"userIds": params["user_ids"] or []}
        return input_obj

    def _list_triage_responsibilities(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "triageResponsibilities",
            _TRIAGE_RESPONSIBILITY_FIELDS,
            params,
            credentials,
        )
        return {"triage_responsibilities": nodes, "page_info": page_info}

    def _get_triage_responsibility(self, params: dict, credentials: dict) -> dict:
        _require(params, "responsibility_id")
        responsibility = self._fetch(
            "triageResponsibility",
            _TRIAGE_RESPONSIBILITY_FIELDS,
            params["responsibility_id"],
            credentials,
        )
        return {"triage_responsibility": responsibility}

    def _create_triage_responsibility(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "action")
        responsibility = self._create_entity(
            "triageResponsibilityCreate",
            "TriageResponsibilityCreateInput",
            "triageResponsibility",
            _TRIAGE_RESPONSIBILITY_FIELDS,
            {"teamId": params["team_id"], **self._triage_input(params)},
            credentials,
        )
        return {"triage_responsibility": responsibility}

    def _update_triage_responsibility(self, params: dict, credentials: dict) -> dict:
        _require(params, "responsibility_id")
        responsibility = self._update_entity(
            "triageResponsibilityUpdate",
            "TriageResponsibilityUpdateInput",
            "triageResponsibility",
            _TRIAGE_RESPONSIBILITY_FIELDS,
            params["responsibility_id"],
            self._triage_input(params),
            credentials,
        )
        return {"triage_responsibility": responsibility}

    def _delete_triage_responsibility(self, params: dict, credentials: dict) -> dict:
        _require(params, "responsibility_id")
        self._mutate_by_id(
            "triageResponsibilityDelete", params["responsibility_id"], credentials
        )
        return {"deleted_responsibility_id": params["responsibility_id"]}

    # ── Git automation ───────────────────────────────────────────

    _GIT_AUTOMATION_INPUT_FIELDS = {
        "event": "event",
        "state_id": "stateId",
        "target_branch_id": "targetBranchId",
    }
    _GIT_TARGET_BRANCH_INPUT_FIELDS = {
        "branch_pattern": "branchPattern",
        "is_regex": "isRegex",
    }

    def _list_git_automations(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        nodes, page_info = self._child_connection(
            "team",
            params["team_id"],
            "gitAutomationStates",
            _GIT_AUTOMATION_FIELDS,
            params,
            credentials,
        )
        return {"git_automations": nodes, "page_info": page_info}

    def _create_git_automation(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "event")
        automation = self._create_entity(
            "gitAutomationStateCreate",
            "GitAutomationStateCreateInput",
            "gitAutomationState",
            _GIT_AUTOMATION_FIELDS,
            {
                "teamId": params["team_id"],
                **_build_input(params, self._GIT_AUTOMATION_INPUT_FIELDS),
            },
            credentials,
        )
        return {"git_automation": automation}

    def _update_git_automation(self, params: dict, credentials: dict) -> dict:
        _require(params, "automation_id")
        automation = self._update_entity(
            "gitAutomationStateUpdate",
            "GitAutomationStateUpdateInput",
            "gitAutomationState",
            _GIT_AUTOMATION_FIELDS,
            params["automation_id"],
            _build_input(params, self._GIT_AUTOMATION_INPUT_FIELDS),
            credentials,
        )
        return {"git_automation": automation}

    def _delete_git_automation(self, params: dict, credentials: dict) -> dict:
        _require(params, "automation_id")
        self._mutate_by_id(
            "gitAutomationStateDelete", params["automation_id"], credentials
        )
        return {"deleted_automation_id": params["automation_id"]}

    def _create_git_target_branch(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "branch_pattern")
        branch = self._create_entity(
            "gitAutomationTargetBranchCreate",
            "GitAutomationTargetBranchCreateInput",
            "targetBranch",
            _GIT_TARGET_BRANCH_FIELDS,
            {
                "teamId": params["team_id"],
                **_build_input(params, self._GIT_TARGET_BRANCH_INPUT_FIELDS),
            },
            credentials,
        )
        return {"target_branch": branch}

    def _update_git_target_branch(self, params: dict, credentials: dict) -> dict:
        _require(params, "target_branch_id")
        branch = self._update_entity(
            "gitAutomationTargetBranchUpdate",
            "GitAutomationTargetBranchUpdateInput",
            "targetBranch",
            _GIT_TARGET_BRANCH_FIELDS,
            params["target_branch_id"],
            _build_input(params, self._GIT_TARGET_BRANCH_INPUT_FIELDS),
            credentials,
        )
        return {"target_branch": branch}

    def _delete_git_target_branch(self, params: dict, credentials: dict) -> dict:
        _require(params, "target_branch_id")
        self._mutate_by_id(
            "gitAutomationTargetBranchDelete", params["target_branch_id"], credentials
        )
        return {"deleted_target_branch_id": params["target_branch_id"]}

    # ── Email intake ─────────────────────────────────────────────

    _EMAIL_INTAKE_INPUT_FIELDS = {
        "team_id": "teamId",
        "template_id": "templateId",
        "sender_name": "senderName",
        "forwarding_email_address": "forwardingEmailAddress",
        "replies_enabled": "repliesEnabled",
        "use_user_names_in_replies": "useUserNamesInReplies",
        "reopen_on_reply": "reopenOnReply",
        "customer_requests_enabled": "customerRequestsEnabled",
        "issue_created_auto_reply_enabled": "issueCreatedAutoReplyEnabled",
        "issue_created_auto_reply": "issueCreatedAutoReply",
        "issue_completed_auto_reply_enabled": "issueCompletedAutoReplyEnabled",
        "issue_completed_auto_reply": "issueCompletedAutoReply",
        "issue_canceled_auto_reply_enabled": "issueCanceledAutoReplyEnabled",
        "issue_canceled_auto_reply": "issueCanceledAutoReply",
    }

    def _list_email_intake_addresses(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "emailIntakeAddresses", _EMAIL_INTAKE_FIELDS, params, credentials
        )
        return {"email_intake_addresses": nodes, "page_info": page_info}

    def _get_email_intake_address(self, params: dict, credentials: dict) -> dict:
        _require(params, "intake_address_id")
        address = self._fetch(
            "emailIntakeAddress",
            _EMAIL_INTAKE_FIELDS,
            params["intake_address_id"],
            credentials,
        )
        return {"email_intake_address": address}

    def _create_email_intake_address(self, params: dict, credentials: dict) -> dict:
        if not params.get("team_id") and not params.get("template_id"):
            raise ExecutionError(BAD_REQUEST, "team_id or template_id is required")
        address = self._create_entity(
            "emailIntakeAddressCreate",
            "EmailIntakeAddressCreateInput",
            "emailIntakeAddress",
            _EMAIL_INTAKE_FIELDS,
            _build_input(params, {**self._EMAIL_INTAKE_INPUT_FIELDS, "type": "type"}),
            credentials,
        )
        return {"email_intake_address": address}

    def _update_email_intake_address(self, params: dict, credentials: dict) -> dict:
        _require(params, "intake_address_id")
        address = self._update_entity(
            "emailIntakeAddressUpdate",
            "EmailIntakeAddressUpdateInput",
            "emailIntakeAddress",
            _EMAIL_INTAKE_FIELDS,
            params["intake_address_id"],
            _build_input(
                params, {**self._EMAIL_INTAKE_INPUT_FIELDS, "enabled": "enabled"}
            ),
            credentials,
        )
        return {"email_intake_address": address}

    def _rotate_email_intake_address(self, params: dict, credentials: dict) -> dict:
        _require(params, "intake_address_id")
        result = self._mutate_by_id(
            "emailIntakeAddressRotate",
            params["intake_address_id"],
            credentials,
            f"emailIntakeAddress {{ {_EMAIL_INTAKE_FIELDS} }}",
        )
        return {"email_intake_address": result.get("emailIntakeAddress") or {}}

    def _refresh_email_intake_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "intake_address_id")
        self._mutate_by_id(
            "emailIntakeAddressRefreshSesDomainStatus",
            params["intake_address_id"],
            credentials,
        )
        return {"refreshed_intake_address_id": params["intake_address_id"]}

    def _delete_email_intake_address(self, params: dict, credentials: dict) -> dict:
        _require(params, "intake_address_id")
        self._mutate_by_id(
            "emailIntakeAddressDelete", params["intake_address_id"], credentials
        )
        return {"deleted_intake_address_id": params["intake_address_id"]}

    # ── External links ───────────────────────────────────────────

    def _one_parent(self, params: dict) -> str:
        given = [k for k in _EXTERNAL_LINK_PARENTS if params.get(k)]
        if len(given) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of project_id, initiative_id, release_id is required",
            )
        return given[0]

    def _list_external_links(self, params: dict, credentials: dict) -> dict:
        key = self._one_parent(params)
        parent, field = _EXTERNAL_LINK_PARENTS[key]
        nodes, page_info = self._child_connection(
            parent, params[key], field, _EXTERNAL_LINK_FIELDS, params, credentials
        )
        return {"external_links": nodes, "page_info": page_info}

    def _get_external_link(self, params: dict, credentials: dict) -> dict:
        _require(params, "link_id")
        link = self._fetch(
            "entityExternalLink", _EXTERNAL_LINK_FIELDS, params["link_id"], credentials
        )
        return {"external_link": link}

    def _create_external_link(self, params: dict, credentials: dict) -> dict:
        _require(params, "url", "label")
        self._one_parent(params)
        input_obj = _build_input(
            params,
            {
                "url": "url",
                "label": "label",
                "sort_order": "sortOrder",
                "project_id": "projectId",
                "initiative_id": "initiativeId",
                "release_id": "releaseId",
            },
        )
        link = self._create_entity(
            "entityExternalLinkCreate",
            "EntityExternalLinkCreateInput",
            "entityExternalLink",
            _EXTERNAL_LINK_FIELDS,
            input_obj,
            credentials,
        )
        return {"external_link": link}

    def _update_external_link(self, params: dict, credentials: dict) -> dict:
        _require(params, "link_id")
        link = self._update_entity(
            "entityExternalLinkUpdate",
            "EntityExternalLinkUpdateInput",
            "entityExternalLink",
            _EXTERNAL_LINK_FIELDS,
            params["link_id"],
            _build_input(
                params, {"url": "url", "label": "label", "sort_order": "sortOrder"}
            ),
            credentials,
        )
        return {"external_link": link}

    def _delete_external_link(self, params: dict, credentials: dict) -> dict:
        _require(params, "link_id")
        self._mutate_by_id("entityExternalLinkDelete", params["link_id"], credentials)
        return {"deleted_link_id": params["link_id"]}

    # ── Team memberships and SLAs ────────────────────────────────

    def _list_all_team_memberships(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "teamMemberships", _MEMBERSHIP_FIELDS, params, credentials
        )
        return {"memberships": nodes, "page_info": page_info}

    def _list_sla_configurations(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        data = self._graphql(
            f"query ($teamId: String!) {{ slaConfigurations(teamId: $teamId) "
            f"{{ {_SLA_FIELDS} }} }}",
            credentials,
            variables={"teamId": params["team_id"]},
        )
        return {"sla_configurations": data.get("slaConfigurations") or []}

    # ── Attachment links and workspace attachments ───────────────

    def _attachment_link(self, service: str, params: dict, credentials: dict) -> dict:
        op, fields = _ATTACHMENT_LINKS[service]
        required = [p for p, (_, typ) in fields.items() if typ.endswith("!")]
        _require(params, "issue_id", *required)
        arg_types = {"issueId": "String!", "title": "String"}
        variables: dict = {"issueId": params["issue_id"]}
        if params.get("title"):
            variables["title"] = params["title"]
        for param, (gql, typ) in fields.items():
            arg_types[gql] = typ
            if param in params:
                variables[gql] = params[param]
        result = self._mutate(
            op,
            arg_types,
            f"attachment {{ {_ATTACHMENT_FIELDS} }}",
            variables,
            credentials,
        )
        return {"attachment": result.get("attachment") or {}}

    def _link_github_pr_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("github_pr", params, credentials)

    def _link_github_issue_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("github_issue", params, credentials)

    def _link_gitlab_mr_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("gitlab_mr", params, credentials)

    def _link_jira_issue_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("jira_issue", params, credentials)

    def _link_slack_message_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("slack_message", params, credentials)

    def _link_discord_message_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("discord_message", params, credentials)

    def _link_front_conversation_to_issue(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._attachment_link("front_conversation", params, credentials)

    def _link_intercom_conversation_to_issue(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._attachment_link("intercom_conversation", params, credentials)

    def _link_zendesk_ticket_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("zendesk_ticket", params, credentials)

    def _link_salesforce_case_to_issue(self, params: dict, credentials: dict) -> dict:
        return self._attachment_link("salesforce_case", params, credentials)

    def _sync_attachment_to_slack(self, params: dict, credentials: dict) -> dict:
        _require(params, "attachment_id")
        result = self._mutate_by_id(
            "attachmentSyncToSlack",
            params["attachment_id"],
            credentials,
            f"attachment {{ {_ATTACHMENT_FIELDS} }}",
        )
        return {"attachment": result.get("attachment") or {}}

    def _list_all_attachments(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("title_contains"):
            filt["title"] = {"containsIgnoreCase": params["title_contains"]}
        if params.get("url_contains"):
            filt["url"] = {"contains": params["url_contains"]}
        if params.get("source_type"):
            filt["sourceType"] = {"eq": params["source_type"]}
        if params.get("creator_id"):
            filt["creator"] = {"id": {"eq": params["creator_id"]}}
        nodes, page_info = self._list_connection(
            "attachments",
            _ATTACHMENT_FIELDS,
            params,
            credentials,
            "AttachmentFilter",
            filt,
        )
        return {"attachments": nodes, "page_info": page_info}

    # ── Project relations (extra) ────────────────────────────────

    _PROJECT_RELATION_INPUT_FIELDS = {
        "project_id": "projectId",
        "related_project_id": "relatedProjectId",
        "type": "type",
        "anchor_type": "anchorType",
        "related_anchor_type": "relatedAnchorType",
        "project_milestone_id": "projectMilestoneId",
        "related_project_milestone_id": "relatedProjectMilestoneId",
    }

    def _get_project_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        relation = self._fetch(
            "projectRelation",
            _PROJECT_RELATION_FIELDS,
            params["relation_id"],
            credentials,
        )
        return {"project_relation": relation}

    def _create_project_relation(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "project_id",
            "related_project_id",
            "type",
            "anchor_type",
            "related_anchor_type",
        )
        if params["project_id"] == params["related_project_id"]:
            raise ExecutionError(BAD_REQUEST, "a project cannot relate to itself")
        relation = self._create_entity(
            "projectRelationCreate",
            "ProjectRelationCreateInput",
            "projectRelation",
            _PROJECT_RELATION_FIELDS,
            _build_input(params, self._PROJECT_RELATION_INPUT_FIELDS),
            credentials,
        )
        return {"project_relation": relation}

    def _update_project_relation(self, params: dict, credentials: dict) -> dict:
        _require(params, "relation_id")
        relation = self._update_entity(
            "projectRelationUpdate",
            "ProjectRelationUpdateInput",
            "projectRelation",
            _PROJECT_RELATION_FIELDS,
            params["relation_id"],
            _build_input(params, self._PROJECT_RELATION_INPUT_FIELDS),
            credentials,
        )
        return {"project_relation": relation}

    # ── External users, notification channels, invites ───────────

    def _list_external_users(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "externalUsers", _EXTERNAL_USER_FIELDS, params, credentials
        )
        return {"external_users": nodes, "page_info": page_info}

    def _get_external_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "external_user_id")
        user = self._fetch(
            "externalUser",
            _EXTERNAL_USER_FIELDS,
            params["external_user_id"],
            credentials,
        )
        return {"external_user": user}

    def _set_notification_channel(self, params: dict, credentials: dict) -> dict:
        _require(params, "category", "channel")
        if not isinstance(params.get("subscribe"), bool):
            raise ExecutionError(BAD_REQUEST, "subscribe must be true or false")
        self._mutate(
            "notificationCategoryChannelSubscriptionUpdate",
            {
                "category": "NotificationCategory!",
                "channel": "NotificationChannel!",
                "subscribe": "Boolean!",
            },
            "userSettings { id }",
            {
                "category": params["category"],
                "channel": params["channel"],
                "subscribe": params["subscribe"],
            },
            credentials,
        )
        return {
            "category": params["category"],
            "channel": params["channel"],
            "subscribed": params["subscribe"],
        }

    def _resend_organization_invite_by_email(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "email")
        self._mutate(
            "resendOrganizationInviteByEmail",
            {"email": "String!"},
            "",
            {"email": params["email"]},
            credentials,
        )
        return {"resent_invite_email": params["email"]}

    # ── Workspace admin ──────────────────────────────────────────

    _ORGANIZATION_INPUT_FIELDS = {
        "name": "name",
        "url_key": "urlKey",
        "logo_url": "logoUrl",
        "git_branch_format": "gitBranchFormat",
        "git_linkback_messages_enabled": "gitLinkbackMessagesEnabled",
        "git_public_linkback_messages_enabled": "gitPublicLinkbackMessagesEnabled",
        "fiscal_year_start_month": "fiscalYearStartMonth",
        "roadmap_enabled": "roadmapEnabled",
        "feed_enabled": "feedEnabled",
        "project_update_reminder_frequency_in_weeks": (
            "projectUpdateReminderFrequencyInWeeks"
        ),
        "project_update_reminders_day": "projectUpdateRemindersDay",
        "project_update_reminders_hour": "projectUpdateRemindersHour",
        "oauth_app_review": "oauthAppReview",
        "restrict_agent_invocation_to_members": "restrictAgentInvocationToMembers",
        "ai_discussion_summaries_enabled": "aiDiscussionSummariesEnabled",
        "ai_thread_summaries_enabled": "aiThreadSummariesEnabled",
        "allowed_file_upload_content_types": "allowedFileUploadContentTypes",
        "default_feed_summary_schedule": "defaultFeedSummarySchedule",
        "git_linkback_descriptions_enabled": "gitLinkbackDescriptionsEnabled",
        "hipaa_compliance_enabled": "hipaaComplianceEnabled",
        "pull_request_issue_mode": "pullRequestIssueMode",
        "pull_request_tour_enabled": "pullRequestTourEnabled",
        "reduced_personal_information": "reducedPersonalInformation",
        "slack_project_channel_integration_id": "slackProjectChannelIntegrationId",
        "slack_project_channel_prefix": "slackProjectChannelPrefix",
        "suggested_branch_name_enabled": "suggestedBranchNameEnabled",
    }
    _ORGANIZATION_AUTH_FIELDS = {
        "allowed_auth_services": "allowedAuthServices",
        "disable_auth_service_bypass": "disableAuthServiceBypass",
        "hide_non_primary_organizations": "hideNonPrimaryOrganizations",
    }
    _ORGANIZATION_SECURITY_FIELDS = {
        "admin_management_role": "adminManagementRole",
        "agent_guidance_role": "agentGuidanceRole",
        "api_settings_role": "apiSettingsRole",
        "automation_management_role": "automationManagementRole",
        "import_role": "importRole",
        "integration_creation_role": "integrationCreationRole",
        "invitations_role": "invitationsRole",
        "label_management_role": "labelManagementRole",
        "personal_api_keys_role": "personalApiKeysRole",
        "pinned_view_management_role": "pinnedViewManagementRole",
        "team_creation_role": "teamCreationRole",
        "template_management_role": "templateManagementRole",
        "workspace_initiatives_role": "workspaceInitiativesRole",
    }

    def _update_organization(self, params: dict, credentials: dict) -> dict:
        update = _build_input(params, self._ORGANIZATION_INPUT_FIELDS)
        for name, gql, fields in (
            ("auth_settings", "authSettings", self._ORGANIZATION_AUTH_FIELDS),
            (
                "security_settings",
                "securitySettings",
                self._ORGANIZATION_SECURITY_FIELDS,
            ),
        ):
            nested = _build_input(params.get(name) or {}, fields)
            if nested:
                update[gql] = nested
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field is required"
            )
        result = self._mutate(
            "organizationUpdate",
            {"input": "OrganizationUpdateInput!"},
            "organization { id name urlKey logoUrl gitBranchFormat "
            "fiscalYearStartMonth roadmapEnabled updatedAt }",
            {"input": update},
            credentials,
        )
        return {"organization": result.get("organization") or {}}

    def _export_workspace_csv(self, params: dict, credentials: dict) -> dict:
        variables = _build_input(
            params,
            {
                "include_private_team_ids": "includePrivateTeamIds",
                "include_restricted_team_ids": "includeRestrictedTeamIds",
            },
        )
        self._mutate(
            "createCsvExportReport",
            {
                "includePrivateTeamIds": "[String!]",
                "includeRestrictedTeamIds": "[String!]",
            },
            "",
            variables,
            credentials,
        )
        return {"export_requested": True}

    def _list_sessions(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            f"query {{ authenticationSessions {{ {_SESSION_FIELDS} }} }}", credentials
        )
        return {"sessions": data.get("authenticationSessions") or []}

    def _list_user_sessions(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        data = self._graphql(
            f"query ($id: String!) {{ userSessions(id: $id) {{ {_SESSION_FIELDS} }} }}",
            credentials,
            variables={"id": params["user_id"]},
        )
        return {"sessions": data.get("userSessions") or []}

    def _revoke_user_session(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id", "session_id")
        self._mutate(
            "userRevokeSession",
            {"id": "String!", "sessionId": "String!"},
            "",
            {"id": params["user_id"], "sessionId": params["session_id"]},
            credentials,
        )
        return {
            "user_id": params["user_id"],
            "revoked_session_id": params["session_id"],
        }

    def _revoke_all_user_sessions(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        self._mutate_by_id("userRevokeAllSessions", params["user_id"], credentials)
        return {"user_id": params["user_id"], "revoked_all_sessions": True}

    def _list_quotas(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($first: Int!, $after: String, $filter: OrganizationQuotaFilter) {{
                quotas(first: $first, after: $after, filter: $filter) {{
                    nodes {{ {_QUOTA_FIELDS} }}
                    {_PAGE_INFO}
                }}
            }}
        """
        variables = _page_vars(params, 50)
        if params.get("scope"):
            variables["filter"] = {"scope": {"eq": params["scope"]}}
        nodes, page_info = self._paged(query, credentials, variables, ["quotas"])
        return {"quotas": nodes, "page_info": page_info}

    def _list_usage_alerts(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "usageAlerts", _USAGE_ALERT_FIELDS, params, credentials
        )
        return {"usage_alerts": nodes, "page_info": page_info}

    def _get_usage_alert(self, params: dict, credentials: dict) -> dict:
        _require(params, "alert_id")
        alert = self._fetch(
            "usageAlert", _USAGE_ALERT_FIELDS, params["alert_id"], credentials
        )
        return {"usage_alert": alert}

    # ── Integrations ─────────────────────────────────────────────

    _INTEGRATIONS_SETTINGS_FLAGS = {
        "slack_issue_added_to_triage": "slackIssueAddedToTriage",
        "slack_issue_added_to_view": "slackIssueAddedToView",
        "slack_issue_new_comment": "slackIssueNewComment",
        "slack_issue_sla_breached": "slackIssueSlaBreached",
        "slack_issue_sla_high_risk": "slackIssueSlaHighRisk",
        "slack_issue_status_changed_all": "slackIssueStatusChangedAll",
        "slack_issue_status_changed_done": "slackIssueStatusChangedDone",
        "slack_project_comment_created": "slackProjectCommentCreated",
        "slack_project_update_created": "slackProjectUpdateCreated",
        "slack_project_update_created_to_team": "slackProjectUpdateCreatedToTeam",
        "slack_project_update_created_to_workspace": (
            "slackProjectUpdateCreatedToWorkspace"
        ),
        "slack_initiative_comment_created": "slackInitiativeCommentCreated",
        "slack_initiative_update_created": "slackInitiativeUpdateCreated",
        "microsoft_teams_project_update_created": "microsoftTeamsProjectUpdateCreated",
    }
    _INTEGRATIONS_SETTINGS_TARGETS = {
        "team_id": "teamId",
        "project_id": "projectId",
        "initiative_id": "initiativeId",
        "custom_view_id": "customViewId",
    }

    def _list_integrations(self, params: dict, credentials: dict) -> dict:
        service = params.get("service")
        page_params = dict(params)
        for _ in range(_SERVICE_FILTER_MAX_PAGES):
            nodes, page_info = self._list_connection(
                "integrations", _INTEGRATION_FIELDS, page_params, credentials
            )
            if not service:
                break
            nodes = [n for n in nodes if n.get("service") == service]
            if nodes or not page_info.get("hasNextPage"):
                break
            page_params["after"] = page_info.get("endCursor")
        return {"integrations": nodes, "page_info": page_info}

    def _get_integration(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id")
        integration = self._fetch(
            "integration", _INTEGRATION_FIELDS, params["integration_id"], credentials
        )
        return {"integration": integration}

    def _check_integration_scopes(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id", "scopes")
        query = """
            query ($integrationId: String!, $scopes: [String!]!) {
                integrationHasScopes(integrationId: $integrationId, scopes: $scopes) {
                    hasAllScopes missingScopes
                }
            }
        """
        data = self._graphql(
            query,
            credentials,
            variables={
                "integrationId": params["integration_id"],
                "scopes": params["scopes"],
            },
        )
        payload = data.get("integrationHasScopes") or {}
        return {
            "has_all_scopes": bool(payload.get("hasAllScopes")),
            "missing_scopes": payload.get("missingScopes") or [],
        }

    def _archive_integration(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id")
        self._mutate_by_id("integrationArchive", params["integration_id"], credentials)
        return {"archived_integration_id": params["integration_id"]}

    def _delete_integration(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id")
        arg_types = {"id": "String!"}
        variables: dict = {"id": params["integration_id"]}
        if "skip_installation_deletion" in params:
            arg_types["skipInstallationDeletion"] = "Boolean"
            variables["skipInstallationDeletion"] = bool(
                params["skip_installation_deletion"]
            )
        self._mutate("integrationDelete", arg_types, "", variables, credentials)
        return {"deleted_integration_id": params["integration_id"]}

    def _list_integration_templates(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "integrationTemplates", _INTEGRATION_TEMPLATE_FIELDS, params, credentials
        )
        return {"integration_templates": nodes, "page_info": page_info}

    def _get_integration_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_template_id")
        link = self._fetch(
            "integrationTemplate",
            _INTEGRATION_TEMPLATE_FIELDS,
            params["integration_template_id"],
            credentials,
        )
        return {"integration_template": link}

    def _create_integration_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id", "template_id")
        link = self._create_entity(
            "integrationTemplateCreate",
            "IntegrationTemplateCreateInput",
            "integrationTemplate",
            _INTEGRATION_TEMPLATE_FIELDS,
            _build_input(
                params,
                {
                    "integration_id": "integrationId",
                    "template_id": "templateId",
                    "foreign_entity_id": "foreignEntityId",
                },
            ),
            credentials,
        )
        return {"integration_template": link}

    def _delete_integration_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_template_id")
        self._mutate_by_id(
            "integrationTemplateDelete", params["integration_template_id"], credentials
        )
        return {"deleted_integration_template_id": params["integration_template_id"]}

    def _list_templates_for_integration(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_type")
        data = self._graphql(
            f"query ($type: String!) {{ templatesForIntegration(integrationType: $type) "
            f"{{ {_TEMPLATE_SUMMARY} }} }}",
            credentials,
            variables={"type": params["integration_type"]},
        )
        return {"templates": data.get("templatesForIntegration") or []}

    def _get_integration_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "settings_id")
        settings = self._fetch(
            "integrationsSettings",
            _INTEGRATIONS_SETTINGS_FIELDS,
            params["settings_id"],
            credentials,
        )
        return {"integration_settings": settings}

    def _create_integration_settings(self, params: dict, credentials: dict) -> dict:
        targets = _build_input(params, self._INTEGRATIONS_SETTINGS_TARGETS)
        if len(targets) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of team_id, project_id, initiative_id, custom_view_id "
                "is required",
            )
        input_obj = {
            **targets,
            **_build_input(
                params,
                {
                    **self._INTEGRATIONS_SETTINGS_FLAGS,
                    "context_view_type": "contextViewType",
                },
            ),
        }
        settings = self._create_entity(
            "integrationsSettingsCreate",
            "IntegrationsSettingsCreateInput",
            "integrationsSettings",
            _INTEGRATIONS_SETTINGS_FIELDS,
            input_obj,
            credentials,
        )
        return {"integration_settings": settings}

    def _update_integration_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "settings_id")
        settings = self._update_entity(
            "integrationsSettingsUpdate",
            "IntegrationsSettingsUpdateInput",
            "integrationsSettings",
            _INTEGRATIONS_SETTINGS_FIELDS,
            params["settings_id"],
            _build_input(params, self._INTEGRATIONS_SETTINGS_FLAGS),
            credentials,
        )
        return {"integration_settings": settings}

    # ── Agent skills, sessions and activities ────────────────────

    _AGENT_SKILL_INPUT_FIELDS = {
        "title": "title",
        "body": "body",
        "icon": "icon",
        "color": "color",
        "team_id": "teamId",
    }

    def _list_agent_skills(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("owner_id"):
            filt["ownerId"] = {"eq": params["owner_id"]}
        if params.get("team_id"):
            filt["team"] = {"id": {"eq": params["team_id"]}}
        if "shared" in params:
            filt["shared"] = {"eq": bool(params["shared"])}
        nodes, page_info = self._list_connection(
            "agentSkills",
            _AGENT_SKILL_FIELDS,
            params,
            credentials,
            "AgentSkillFilter",
            filt,
        )
        return {"agent_skills": nodes, "page_info": page_info}

    def _get_agent_skill(self, params: dict, credentials: dict) -> dict:
        _require(params, "skill_id")
        skill = self._fetch(
            "agentSkill", _AGENT_SKILL_FIELDS, params["skill_id"], credentials
        )
        return {"agent_skill": skill}

    def _create_agent_skill(self, params: dict, credentials: dict) -> dict:
        _require(params, "body")
        skill = self._create_entity(
            "agentSkillCreate",
            "AgentSkillCreateInput",
            "agentSkill",
            _AGENT_SKILL_FIELDS,
            _build_input(params, self._AGENT_SKILL_INPUT_FIELDS),
            credentials,
        )
        return {"agent_skill": skill}

    def _update_agent_skill(self, params: dict, credentials: dict) -> dict:
        _require(params, "skill_id")
        skill = self._update_entity(
            "agentSkillUpdate",
            "AgentSkillUpdateInput",
            "agentSkill",
            _AGENT_SKILL_FIELDS,
            params["skill_id"],
            _build_input(params, self._AGENT_SKILL_INPUT_FIELDS),
            credentials,
        )
        return {"agent_skill": skill}

    def _delete_agent_skill(self, params: dict, credentials: dict) -> dict:
        _require(params, "skill_id")
        self._mutate_by_id("agentSkillDelete", params["skill_id"], credentials)
        return {"deleted_skill_id": params["skill_id"]}

    def _list_agent_sessions(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "agentSessions", _AGENT_SESSION_FIELDS, params, credentials
        )
        return {"agent_sessions": nodes, "page_info": page_info}

    def _get_agent_session(self, params: dict, credentials: dict) -> dict:
        _require(params, "session_id")
        session = self._fetch(
            "agentSession",
            f"{_AGENT_SESSION_FIELDS} plan",
            params["session_id"],
            credentials,
        )
        return {"agent_session": session}

    def _list_agent_activities(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("session_id"):
            filt["agentSessionId"] = {"eq": params["session_id"]}
        if params.get("type"):
            filt["type"] = {"eq": params["type"]}
        nodes, page_info = self._list_connection(
            "agentActivities",
            _AGENT_ACTIVITY_FIELDS,
            params,
            credentials,
            "AgentActivityFilter",
            filt,
        )
        return {"agent_activities": nodes, "page_info": page_info}

    def _get_agent_activity(self, params: dict, credentials: dict) -> dict:
        _require(params, "activity_id")
        activity = self._fetch(
            "agentActivity", _AGENT_ACTIVITY_FIELDS, params["activity_id"], credentials
        )
        return {"agent_activity": activity}

    # ── Workspace-wide lists and account extras ──────────────────

    def _list_all_issue_relations(self, params: dict, credentials: dict) -> dict:
        nodes, page_info = self._list_connection(
            "issueRelations", _ISSUE_RELATION_FIELDS, params, credentials
        )
        return {"relations": nodes, "page_info": page_info}

    def _list_all_workflow_states(self, params: dict, credentials: dict) -> dict:
        filt: dict = {}
        if params.get("team_id"):
            filt["team"] = {"id": {"eq": params["team_id"]}}
        if params.get("type"):
            filt["type"] = {"eq": params["type"]}
        nodes, page_info = self._list_connection(
            "workflowStates",
            _STATE_FIELDS,
            params,
            credentials,
            "WorkflowStateFilter",
            filt,
        )
        return {"workflow_states": nodes, "page_info": page_info}

    def _update_inbox_notification(self, params: dict, credentials: dict) -> dict:
        _require(params, "notification_id")
        update = _build_input(
            params, {"read": "read", "snoozed_until_at": "snoozedUntilAt"}
        )
        if params.get("unsnooze"):
            if "snoozedUntilAt" in update:
                raise ExecutionError(
                    BAD_REQUEST, "pass snoozed_until_at or unsnooze, not both"
                )
            update["snoozedUntilAt"] = None
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "read, snoozed_until_at or unsnooze is required"
            )
        result = self._mutate(
            "inboxNotificationUpdate",
            {"id": "String!", "input": "InboxNotificationUpdateInput!"},
            f"notification {{ {_NOTIFICATION_FIELDS} }} "
            "updatedNotifications { id readAt snoozedUntilAt }",
            {"id": params["notification_id"], "input": update},
            credentials,
        )
        return {
            "notification": result.get("notification") or {},
            "updated_notifications": result.get("updatedNotifications") or [],
        }

    def _get_dependency_package_metadata(self, params: dict, credentials: dict) -> dict:
        _require(params, "packages")
        packages = [
            {
                "ecosystem": package.get("ecosystem") or "npm",
                "name": package["name"],
                "version": package["version"],
            }
            for package in params["packages"]
        ]
        query = """
            query ($packages: [DependencyPackageInput!]!) {
                dependencyPackageMetadata(packages: $packages) {
                    name version license publishedAt weeklyDownloads
                }
            }
        """
        data = self._graphql(query, credentials, variables={"packages": packages})
        return {"packages": data.get("dependencyPackageMetadata") or []}

    def _disconnect_external_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "service")
        arg_types = {"service": "String!"}
        variables = {"service": params["service"]}
        if params.get("integration_id"):
            arg_types["workspaceIntegrationId"] = "String"
            variables["workspaceIntegrationId"] = params["integration_id"]
        self._mutate(
            "userExternalUserDisconnect", arg_types, "", variables, credentials
        )
        return {"disconnected_service": params["service"]}

    def _request_integration(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        self._mutate(
            "integrationRequest",
            {"input": "IntegrationRequestInput!"},
            "",
            {"input": _build_input(params, {"name": "name", "email": "email"})},
            credentials,
        )
        return {"requested_integration": params["name"]}

    # ── Integration maintenance ──────────────────────────────────

    def _list_archived_integrations(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            f"query {{ archivedIntegrations {{ {_ARCHIVED_INTEGRATION_FIELDS} }} }}",
            credentials,
        )
        return {"integrations": data.get("archivedIntegrations") or []}

    def _integration_mutation(
        self,
        op: str,
        params: dict,
        credentials: dict,
        id_arg: str = "integrationId",
        extra_types: Optional[dict] = None,
        extra_vars: Optional[dict] = None,
    ) -> dict:
        _require(params, "integration_id")
        arg_types = {id_arg: "String!", **(extra_types or {})}
        variables = {id_arg: params["integration_id"], **(extra_vars or {})}
        result = self._mutate(
            op,
            arg_types,
            f"integration {{ {_INTEGRATION_FIELDS} }}",
            variables,
            credentials,
        )
        return {"integration": result.get("integration") or {}}

    def _refresh_github_import(self, params: dict, credentials: dict) -> dict:
        return self._integration_mutation(
            "integrationGithubImportRefresh", params, credentials, id_arg="id"
        )

    def _remove_github_code_access(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id")
        mutation = """
            mutation ($integrationId: String!) {
                integrationGithubRemoveCodeAccess(integrationId: $integrationId) {
                    action
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"integrationId": params["integration_id"]},
        )
        payload = data.get("integrationGithubRemoveCodeAccess") or {}
        return {
            "integration_id": params["integration_id"],
            "next_action": payload.get("action"),
        }

    def _test_gitlab_connection(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id")
        # errorResponseHeaders is not selected: it can echo GitLab session cookies.
        mutation = """
            mutation ($integrationId: String!) {
                integrationGitlabTestConnection(integrationId: $integrationId) {
                    success error errorRequest errorResponseBody
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"integrationId": params["integration_id"]},
        )
        payload = data.get("integrationGitlabTestConnection") or {}
        return {
            "integration_id": params["integration_id"],
            "connected": bool(payload.get("success")),
            "error": payload.get("error"),
            "error_request": payload.get("errorRequest"),
            "error_response_body": payload.get("errorResponseBody"),
        }

    def _set_gitlab_token_rotation(self, params: dict, credentials: dict) -> dict:
        if "enabled" not in params:
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        return self._integration_mutation(
            "integrationGitlabUpdateRotationSettings",
            params,
            credentials,
            extra_types={"enabled": "Boolean!"},
            extra_vars={"enabled": bool(params["enabled"])},
        )

    def _rotate_gitlab_token(self, params: dict, credentials: dict) -> dict:
        return self._integration_mutation(
            "integrationGitlabRotate", params, credentials
        )

    def _refresh_slack_team_name(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration_id")
        result = self._mutate(
            "integrationSlackOrAsksUpdateSlackTeamName",
            {"integrationId": "String!"},
            "name",
            {"integrationId": params["integration_id"]},
            credentials,
        )
        return {
            "integration_id": params["integration_id"],
            "slack_team_name": result.get("name"),
        }

    def _refresh_google_sheets(self, params: dict, credentials: dict) -> dict:
        extra_types, extra_vars = {}, {}
        if params.get("export_type"):
            extra_types["type"] = "String"
            extra_vars["type"] = params["export_type"]
        return self._integration_mutation(
            "refreshGoogleSheetsData",
            params,
            credentials,
            id_arg="id",
            extra_types=extra_types,
            extra_vars=extra_vars,
        )

    def _disconnect_intercom(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            "mutation { integrationIntercomDelete { success } }", credentials
        )
        if not (data.get("integrationIntercomDelete") or {}).get("success"):
            raise ExecutionError(
                UPSTREAM_ERROR, "integrationIntercomDelete returned success=false"
            )
        return {"disconnected_service": "intercom"}

    def _unlink_user_identity_provider(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        self._mutate_by_id(
            "userUnlinkFromIdentityProvider", params["user_id"], credentials
        )
        return {"unlinked_user_id": params["user_id"]}
