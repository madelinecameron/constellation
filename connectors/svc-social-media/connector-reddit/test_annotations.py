"""Tests for the Reddit effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_subreddit_role_is_case_insensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["subreddit"]
    assert SCOPE_ROLES[0]["case_insensitive"] is True


def test_every_subreddit_param_is_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if props.get("subreddit", {}).get("type") == "string":
            assert props["subreddit"].get("x-scope") == "subreddit", cap["capability_id"]


def test_shared_subreddit_fragment_is_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._SUBREDDIT_PARAM


def test_read_subreddit_scopes_subreddit():
    assert _scopes("reddit.read_subreddit") == {"subreddit": "subreddit"}
    assert BY_ID["reddit.read_subreddit"]["effect"] == "read"


def test_moderation_target_user_is_not_a_scope():
    for cap_id in ("reddit.ban_user", "reddit.remove_moderator", "reddit.invite_moderator"):
        assert _scopes(cap_id) == {"subreddit": "subreddit"}, cap_id


def test_comma_separated_subreddit_list_is_not_scoped():
    assert _scopes("reddit.info") == {}


def test_own_profile_is_unscoped():
    for cap_id in ("reddit.get_me", "reddit.get_prefs", "reddit.check_username_available"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    for cap_id in ("reddit.search", "reddit.search_subreddits", "reddit.search_users"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id
    assert _scopes("reddit.search") == {"subreddit": "subreddit"}


def test_messages_and_posts_are_write():
    for cap_id in ("reddit.submit_post", "reddit.comment", "reddit.send_message", "reddit.ban_user"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletions_and_overwrites_are_destructive():
    for cap_id in (
        "reddit.delete",
        "reddit.edit",
        "reddit.remove",
        "reddit.remove_moderator",
        "reddit.clear_flair_templates",
        "reddit.update_stylesheet",
        "reddit.update_multi",
        "reddit.close_live_thread",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
