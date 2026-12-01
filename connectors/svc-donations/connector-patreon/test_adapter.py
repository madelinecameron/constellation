"""Tests for the Patreon adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, PatreonAdapter


def _adapter_with(session) -> PatreonAdapter:
    adapter = PatreonAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK", "refresh_token": "REF", "expires_in": 3600}
    base.update(overrides)
    return base


# ---- Dispatch & error mapping ----------------------------------------------


class TestDispatch:
    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("patreon.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_bearer_header_sent(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"id": "1", "attributes": {}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "patreon.get_identity", {"include_memberships": False}, _credentials()
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Authorization"] == "Bearer TOK"


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"detail": "bad"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("patreon.list_my_campaigns", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"errors": [{"detail": "missing"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "patreon.get_campaign", {"campaign_id": "999"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("patreon.list_my_campaigns", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


# ---- Identity --------------------------------------------------------------


class TestIdentity:
    def test_flattens_attributes_and_memberships(self):
        body = {
            "data": {
                "id": "u1",
                "type": "user",
                "attributes": {
                    "email": "ada@example.com",
                    "full_name": "Ada",
                    "image_url": "http://img/a",
                    "is_email_verified": True,
                    "url": "https://patreon.com/ada",
                },
                "relationships": {
                    "memberships": {"data": [{"type": "member", "id": "m1"}]}
                },
            },
            "included": [
                {
                    "type": "member",
                    "id": "m1",
                    "attributes": {"patron_status": "active_patron"},
                    "relationships": {
                        "campaign": {"data": {"type": "campaign", "id": "c1"}},
                        "currently_entitled_tiers": {
                            "data": [{"type": "tier", "id": "t1"}]
                        },
                    },
                },
                {
                    "type": "campaign",
                    "id": "c1",
                    "attributes": {"creation_name": "Ada Zine"},
                },
                {"type": "tier", "id": "t1", "attributes": {"title": "Bronze"}},
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("patreon.get_identity", {}, _credentials())
        assert result["id"] == "u1"
        assert result["email"] == "ada@example.com"
        assert result["memberships"][0]["campaign_id"] == "c1"
        assert result["memberships"][0]["tier_ids"] == ["t1"]
        assert result["memberships"][0]["currently_entitled_tier_titles"] == ["Bronze"]

    def test_sparse_fieldsets_sent(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"id": "u1", "attributes": {}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("patreon.get_identity", {}, _credentials())
        kwargs = session.request.call_args.kwargs
        query = kwargs["params"]
        keys = [k for k, _ in query]
        assert "fields[user]" in keys
        assert "fields[member]" in keys
        assert "fields[campaign]" in keys
        assert "fields[tier]" in keys
        assert "include" in keys

    def test_include_memberships_false_omits_includes(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"id": "u1", "attributes": {}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "patreon.get_identity", {"include_memberships": False}, _credentials()
        )
        kwargs = session.request.call_args.kwargs
        keys = [k for k, _ in kwargs["params"]]
        assert "include" not in keys


# ---- list_my_pledges -------------------------------------------------------


class TestPledges:
    def test_returns_campaign_and_tier_data(self):
        body = {
            "data": {
                "id": "u1",
                "type": "user",
                "attributes": {},
                "relationships": {
                    "memberships": {"data": [{"type": "member", "id": "m1"}]}
                },
            },
            "included": [
                {
                    "type": "member",
                    "id": "m1",
                    "attributes": {
                        "patron_status": "active_patron",
                        "currently_entitled_amount_cents": 500,
                        "pledge_relationship_start": "2024-01-01T00:00:00Z",
                    },
                    "relationships": {
                        "campaign": {"data": {"type": "campaign", "id": "c1"}},
                        "currently_entitled_tiers": {
                            "data": [{"type": "tier", "id": "t1"}]
                        },
                    },
                },
                {
                    "type": "campaign",
                    "id": "c1",
                    "attributes": {
                        "creation_name": "Cool Zine",
                        "url": "https://p.com/c1",
                    },
                },
                {
                    "type": "tier",
                    "id": "t1",
                    "attributes": {"title": "Gold", "amount_cents": 500},
                },
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("patreon.list_my_pledges", {}, _credentials())
        assert result["memberships"][0]["campaign_name"] == "Cool Zine"
        assert result["memberships"][0]["tier_title"] == "Gold"
        assert result["memberships"][0]["amount_cents"] == 500


# ---- Campaigns -------------------------------------------------------------


class TestCampaigns:
    def test_list_my_campaigns_flattens_tiers_and_goals(self):
        body = {
            "data": [
                {
                    "id": "c1",
                    "type": "campaign",
                    "attributes": {"creation_name": "Zine", "patron_count": 10},
                    "relationships": {
                        "tiers": {"data": [{"type": "tier", "id": "t1"}]},
                        "goals": {"data": [{"type": "goal", "id": "g1"}]},
                    },
                }
            ],
            "included": [
                {
                    "type": "tier",
                    "id": "t1",
                    "attributes": {"title": "Bronze", "amount_cents": 100},
                },
                {
                    "type": "goal",
                    "id": "g1",
                    "attributes": {"title": "100 patrons", "amount_cents": 0},
                },
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("patreon.list_my_campaigns", {}, _credentials())
        c = result["campaigns"][0]
        assert c["id"] == "c1"
        assert c["creation_name"] == "Zine"
        assert c["tiers"][0]["title"] == "Bronze"
        assert c["goals"][0]["title"] == "100 patrons"

    def test_get_campaign_includes_benefits_and_creator(self):
        body = {
            "data": {
                "id": "c1",
                "type": "campaign",
                "attributes": {"creation_name": "Zine"},
                "relationships": {
                    "tiers": {"data": []},
                    "goals": {"data": []},
                    "benefits": {"data": [{"type": "benefit", "id": "b1"}]},
                    "creator": {"data": {"type": "user", "id": "u1"}},
                },
            },
            "included": [
                {"type": "benefit", "id": "b1", "attributes": {"title": "Discord"}},
                {"type": "user", "id": "u1", "attributes": {"full_name": "Ada"}},
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.get_campaign", {"campaign_id": "c1"}, _credentials()
        )
        assert result["benefits"][0]["title"] == "Discord"
        assert result["creator"]["full_name"] == "Ada"

    def test_get_campaign_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("patreon.get_campaign", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- Members ---------------------------------------------------------------


class TestMembers:
    def test_list_members_returns_cursor(self):
        body = {
            "data": [
                {
                    "id": "m1",
                    "type": "member",
                    "attributes": {
                        "full_name": "Bea",
                        "email": "bea@example.com",
                        "patron_status": "active_patron",
                        "currently_entitled_amount_cents": 500,
                    },
                    "relationships": {
                        "currently_entitled_tiers": {
                            "data": [{"type": "tier", "id": "t1"}]
                        },
                        "user": {"data": {"type": "user", "id": "u9"}},
                    },
                }
            ],
            "included": [
                {"type": "tier", "id": "t1", "attributes": {"title": "Gold"}},
                {"type": "user", "id": "u9", "attributes": {"full_name": "Bea"}},
            ],
            "meta": {"pagination": {"cursors": {"next": "CUR123"}}},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.list_members", {"campaign_id": "c1"}, _credentials()
        )
        assert result["cursor"] == "CUR123"
        member = result["members"][0]
        assert member["email"] == "bea@example.com"
        assert member["currently_entitled_tier_titles"] == ["Gold"]
        assert member["currently_entitled_tier_ids"] == ["t1"]

    def test_list_members_passes_cursor_and_filter(self):
        session = fake_session([FakeResponse(200, json_body={"data": [], "meta": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "patreon.list_members",
            {"campaign_id": "c1", "cursor": "ABC", "patron_status": "former_patron"},
            _credentials(),
        )
        kwargs = session.request.call_args.kwargs
        query = dict(kwargs["params"])
        assert query["page[cursor]"] == "ABC"
        assert query["filter[patron_status]"] == "former_patron"

    def test_get_member_includes_address_and_history(self):
        body = {
            "data": {
                "id": "m1",
                "type": "member",
                "attributes": {"full_name": "Bea"},
                "relationships": {
                    "currently_entitled_tiers": {"data": []},
                    "address": {"data": {"type": "address", "id": "a1"}},
                    "pledge_history": {"data": [{"type": "pledge-event", "id": "p1"}]},
                },
            },
            "included": [
                {
                    "type": "address",
                    "id": "a1",
                    "attributes": {"line_1": "1 Main St", "city": "Springfield"},
                },
                {
                    "type": "pledge-event",
                    "id": "p1",
                    "attributes": {"amount_cents": 500, "type": "pledge_start"},
                },
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.get_member", {"member_id": "m1"}, _credentials()
        )
        assert result["address"]["line_1"] == "1 Main St"
        assert result["pledge_history"][0]["amount_cents"] == 500


# ---- Posts -----------------------------------------------------------------


class TestPosts:
    def test_list_posts(self):
        body = {
            "data": [
                {
                    "id": "p1",
                    "type": "post",
                    "attributes": {
                        "title": "Hello",
                        "content": "<p>Hi</p>",
                        "published_at": "2024-01-01T00:00:00Z",
                        "is_public": False,
                        "is_paid": True,
                        "post_type": "text",
                        "url": "https://p.com/p1",
                    },
                    "relationships": {
                        "tiers": {"data": [{"type": "tier", "id": "t1"}]}
                    },
                }
            ],
            "meta": {"pagination": {"cursors": {"next": None}}},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.list_posts", {"campaign_id": "c1"}, _credentials()
        )
        post = result["posts"][0]
        assert post["title"] == "Hello"
        assert post["tier_ids"] == ["t1"]
        assert post["content_html"] == "<p>Hi</p>"

    def test_get_post(self):
        body = {
            "data": {
                "id": "p1",
                "type": "post",
                "attributes": {
                    "title": "Hello",
                    "content": "<p>Body</p>",
                    "embed_data": {"provider": "YouTube"},
                    "is_public": True,
                },
                "relationships": {"tiers": {"data": []}},
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("patreon.get_post", {"post_id": "p1"}, _credentials())
        assert result["embed"]["provider"] == "YouTube"
        assert result["is_public"] is True


# ---- Webhooks --------------------------------------------------------------


class TestWebhooks:
    def test_list_webhooks_scrubs_secret(self):
        body = {
            "data": [
                {
                    "id": "w1",
                    "type": "webhook",
                    "attributes": {
                        "triggers": ["members:create"],
                        "uri": "https://hook.example/x",
                        "paused": False,
                        "secret": "SUPERSECRET",
                        "num_consecutive_times_failed": 0,
                    },
                    "relationships": {
                        "campaign": {"data": {"type": "campaign", "id": "c1"}}
                    },
                }
            ]
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("patreon.list_webhooks", {}, _credentials())
        w = result["webhooks"][0]
        assert w["uri"] == "https://hook.example/x"
        assert w["campaign_id"] == "c1"
        assert "secret" not in w, "list_webhooks must scrub the per-hook signing secret"

    def test_create_webhook_returns_secret(self):
        body = {
            "data": {
                "id": "w1",
                "type": "webhook",
                "attributes": {
                    "triggers": ["members:create"],
                    "uri": "https://hook.example/x",
                    "secret": "FRESH_SECRET",
                },
            }
        }
        session = fake_session([FakeResponse(201, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.create_webhook",
            {
                "campaign_id": "c1",
                "uri": "https://hook.example/x",
                "triggers": ["members:create"],
            },
            _credentials(),
        )
        # create_webhook intentionally returns the secret — it's the only
        # surface where the downstream verifier can capture it.
        assert result["secret"] == "FRESH_SECRET"
        assert result["id"] == "w1"

    def test_create_webhook_requires_triggers(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "patreon.create_webhook",
                {"campaign_id": "c1", "uri": "https://x", "triggers": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_webhook_with_confirm(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.delete_webhook",
            {"webhook_id": "w1"},
            _credentials(),
        )
        assert result == {"ok": True, "webhook_id": "w1"}


class TestPathSegments:
    @pytest.mark.parametrize(
        "cap_id,id_param,params",
        [
            ("patreon.get_campaign", "campaign_id", {}),
            ("patreon.get_post", "post_id", {}),
            ("patreon.get_live", "live_id", {}),
            ("patreon.update_live_state", "live_id", {"state": "live"}),
            ("patreon.update_webhook", "webhook_id", {"paused": True}),
            ("patreon.delete_webhook", "webhook_id", {}),
        ],
    )
    @pytest.mark.parametrize("bad", ["..", "a/b", "1?x=2", "1#frag"])
    def test_rejects_unsafe_ids(self, cap_id, id_param, params, bad):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap_id, {**params, id_param: bad}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_escapes_id(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"id": "1"}})])
        adapter = _adapter_with(session)
        adapter.execute("patreon.get_post", {"post_id": "a b"}, _credentials())
        assert session.request.call_args.args[1] == f"{API_BASE}/posts/a%20b"

    def test_escapes_path_but_echoes_raw_id(self):
        session = fake_session([FakeResponse(204), FakeResponse(204)])
        adapter = _adapter_with(session)
        deleted = adapter.execute(
            "patreon.delete_webhook", {"webhook_id": "a b"}, _credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/webhooks/a%20b"
        assert deleted["webhook_id"] == "a b"
        live = adapter.execute(
            "patreon.update_live_state",
            {"live_id": "a b", "state": "live"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/lives/a%20b"
        assert call.kwargs["json"]["data"]["id"] == "a b"
        assert live["id"] == "a b"


class TestUpdateWebhook:
    def test_patches_attributes_and_omits_secret(self):
        body = {
            "data": {
                "id": "w1",
                "type": "webhook",
                "attributes": {
                    "triggers": ["members:create"],
                    "uri": "https://hook.example/new",
                    "paused": False,
                    "secret": "LEAKED",
                    "num_consecutive_times_failed": 0,
                },
                "relationships": {
                    "campaign": {"data": {"type": "campaign", "id": "c1"}}
                },
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.update_webhook",
            {
                "webhook_id": "w1",
                "triggers": ["members:create"],
                "uri": "https://hook.example/new",
                "paused": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API_BASE}/webhooks/w1"
        sent = call.kwargs["json"]["data"]
        assert sent["type"] == "webhook"
        assert sent["id"] == "w1"
        assert sent["attributes"] == {
            "triggers": ["members:create"],
            "uri": "https://hook.example/new",
            "paused": False,
        }
        assert result["campaign_id"] == "c1"
        assert result["uri"] == "https://hook.example/new"
        assert "secret" not in result

    def test_only_sends_given_fields(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"id": "w1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.update_webhook",
            {"webhook_id": "w1", "paused": True},
            _credentials(),
        )
        sent = session.request.call_args.kwargs["json"]["data"]["attributes"]
        assert sent == {"paused": True}
        assert result["paused"] is True

    def test_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "patreon.update_webhook", {"webhook_id": "w1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_empty_triggers(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "patreon.update_webhook",
                {"webhook_id": "w1", "triggers": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- Lives -----------------------------------------------------------------


class TestLiveAccessRules:
    def test_folds_rules_and_tiers(self):
        body = {
            "data": {
                "id": "c1",
                "type": "campaign",
                "relationships": {
                    "live_access_rules": {
                        "data": [
                            {"type": "access-rule", "id": "r1"},
                            {"type": "access-rule", "id": "r2"},
                        ]
                    }
                },
            },
            "included": [
                {
                    "type": "access-rule",
                    "id": "r1",
                    "attributes": {"access_rule_type": "tier"},
                    "relationships": {"tier": {"data": {"type": "tier", "id": "t1"}}},
                },
                {
                    "type": "access-rule",
                    "id": "r2",
                    "attributes": {"access_rule_type": "public"},
                    "relationships": {"tier": {"data": None}},
                },
                {
                    "type": "tier",
                    "id": "t1",
                    "attributes": {"title": "Gold", "amount_cents": 500},
                },
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.list_live_access_rules", {"campaign_id": "c1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/campaigns/c1"
        query = dict(call.kwargs["params"])
        assert query["include"] == "live_access_rules,live_access_rules.tier"
        assert query["fields[access-rule]"] == "access_rule_type"
        assert result["access_rules"] == [
            {
                "id": "r1",
                "access_rule_type": "tier",
                "tier_id": "t1",
                "tier_title": "Gold",
                "tier_amount_cents": 500,
            },
            {
                "id": "r2",
                "access_rule_type": "public",
                "tier_id": None,
                "tier_title": None,
                "tier_amount_cents": None,
            },
        ]


class TestLives:
    def _live_body(self, **attrs):
        return {
            "data": {
                "id": "1235",
                "type": "live",
                "attributes": {
                    "title": "Q&A",
                    "description": "Monthly",
                    "state": "pre_live",
                    "scheduled_for": "2026-11-01T18:00:00Z",
                    "rtmp_url": "rtmp://live.patreon.com/app",
                    "stream_key": "sk_live_ABCDEFGH",
                    **attrs,
                },
            }
        }

    def test_create_live_scheduled(self):
        session = fake_session([FakeResponse(201, json_body=self._live_body())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.create_live",
            {
                "title": "Q&A",
                "description": "Monthly",
                "scheduled_for": "2026-11-01T18:00:00Z",
                "live_access_rule_ids": ["1234", "abc"],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/lives"
        assert call.kwargs["json"] == {
            "data": {
                "type": "live",
                "attributes": {
                    "title": "Q&A",
                    "state": "pre_live",
                    "live_access_rule_ids": [1234, "abc"],
                    "description": "Monthly",
                    "scheduled_for": "2026-11-01T18:00:00Z",
                },
            }
        }
        assert result["id"] == "1235"
        assert result["rtmp_url"] == "rtmp://live.patreon.com/app"
        assert result["stream_key"] == "sk_live_ABCDEFGH"

    def test_create_live_pre_live_needs_schedule(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "patreon.create_live",
                {"title": "Q&A", "live_access_rule_ids": ["1"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_live_now_skips_schedule(self):
        session = fake_session(
            [FakeResponse(201, json_body=self._live_body(state="live"))]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "patreon.create_live",
            {"title": "Q&A", "state": "live", "live_access_rule_ids": ["1"]},
            _credentials(),
        )
        attrs = session.request.call_args.kwargs["json"]["data"]["attributes"]
        assert attrs["state"] == "live"
        assert "scheduled_for" not in attrs

    def test_create_live_requires_access_rule(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "patreon.create_live",
                {"title": "Q&A", "state": "live", "live_access_rule_ids": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_live_masks_stream_key(self):
        body = self._live_body()
        body["data"]["relationships"] = {
            "campaign": {"data": {"type": "campaign", "id": "c1"}},
            "live_access_rules": {
                "data": [
                    {"type": "access-rule", "id": "1234"},
                    {"type": "access-rule", "id": "1235"},
                ]
            },
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.get_live", {"live_id": "1235"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/lives/1235"
        query = dict(call.kwargs["params"])
        assert query["include"] == "campaign,live_access_rules"
        assert query["fields[live]"] == (
            "title,description,state,scheduled_for,rtmp_url,stream_key"
        )
        assert result["state"] == "pre_live"
        assert result["campaign_id"] == "c1"
        assert result["live_access_rule_ids"] == ["1234", "1235"]
        assert result["stream_key"] == "***EFGH"

    def test_update_live_state(self):
        session = fake_session(
            [FakeResponse(200, json_body=self._live_body(state="live_ended"))]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.update_live_state",
            {"live_id": "1235", "state": "live_ended"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{API_BASE}/lives/1235"
        assert call.kwargs["json"] == {
            "data": {
                "type": "live",
                "id": "1235",
                "attributes": {"state": "live_ended"},
            }
        }
        assert result["state"] == "live_ended"
        assert "stream_key" not in result

    def test_update_live_state_empty_response(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.update_live_state",
            {"live_id": "1235", "state": "live"},
            _credentials(),
        )
        assert result["id"] == "1235"
        assert result["state"] == "live"

    def test_update_live_state_rejects_pre_live(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "patreon.update_live_state",
                {"live_id": "1235", "state": "pre_live"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCapabilityDeclarations:
    def test_every_capability_dispatches_and_has_scope_option(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)
        in_options = {c for opt in _SCOPE_OPTIONS for c in opt["capabilities"]}
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            assert cap_id in in_options, cap_id
            assert set(cap["required_scopes"]) <= {o["scope"] for o in _SCOPE_OPTIONS}
            try:
                adapter.execute(cap_id, {}, _credentials())
            except ExecutionError as e:
                assert "unknown capability" not in str(e), cap_id
            except Exception:
                pass


class TestBenefits:
    def test_list_benefits_folds_tiers(self):
        body = {
            "data": {
                "id": "c1",
                "type": "campaign",
                "relationships": {
                    "benefits": {"data": [{"type": "benefit", "id": "b1"}]}
                },
            },
            "included": [
                {
                    "type": "benefit",
                    "id": "b1",
                    "attributes": {
                        "title": "Sticker pack",
                        "benefit_type": "custom",
                        "not_delivered_deliverables_count": 3,
                    },
                    "relationships": {
                        "tiers": {"data": [{"type": "tier", "id": "t1"}]}
                    },
                }
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.list_benefits", {"campaign_id": "c1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/campaigns/c1"
        query = dict(call.kwargs["params"])
        assert query["include"] == "benefits,benefits.tiers"
        assert "not_delivered_deliverables_count" in query["fields[benefit]"]
        assert result["benefits"] == [
            {
                "id": "b1",
                "title": "Sticker pack",
                "benefit_type": "custom",
                "not_delivered_deliverables_count": 3,
                "tier_ids": ["t1"],
            }
        ]


class TestMemberPledgeHistory:
    def test_list_members_with_pledge_history(self):
        body = {
            "data": [
                {
                    "id": "m1",
                    "type": "member",
                    "attributes": {"full_name": "Bea"},
                    "relationships": {
                        "pledge_history": {
                            "data": [{"type": "pledge-event", "id": "e1"}]
                        }
                    },
                }
            ],
            "included": [
                {
                    "type": "pledge-event",
                    "id": "e1",
                    "attributes": {"type": "subscription", "amount_cents": 500},
                }
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "patreon.list_members",
            {"campaign_id": "c1", "include_pledge_history": True, "page_size": 1000},
            _credentials(),
        )
        query = dict(session.request.call_args.kwargs["params"])
        assert query["include"] == "currently_entitled_tiers,user,pledge_history"
        assert query["page[count]"] == "500"
        assert "fields[pledge-event]" in query
        assert result["members"][0]["pledge_history"] == [
            {"id": "e1", "type": "subscription", "amount_cents": 500}
        ]

    def test_list_members_default_omits_history(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("patreon.list_members", {"campaign_id": "c1"}, _credentials())
        query = dict(session.request.call_args.kwargs["params"])
        assert query["include"] == "currently_entitled_tiers,user"
        assert query["page[count]"] == "100"
        assert "fields[pledge-event]" not in query

    def test_member_fieldset_has_current_attributes(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("patreon.list_members", {"campaign_id": "c1"}, _credentials())
        fields = dict(session.request.call_args.kwargs["params"])["fields[member]"]
        for name in (
            "campaign_lifetime_support_cents",
            "next_charge_date",
            "pledge_cadence",
        ):
            assert name in fields.split(",")


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_fetches_identity_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"id": "1", "attributes": {}}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "patreon.get_identity"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[:2] == ("GET", f"{API_BASE}/identity")
        assert "include" not in dict(call.kwargs["params"])

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"detail": "bad"}]})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "patreon.get_identity" in by_id
        assert not by_id["patreon.get_identity"].get("destructive")
