import time
from unittest.mock import MagicMock, patch

import pytest

from constellation_connector import (
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    OAuth2Client,
    OAuth2Token,
)
from constellation_connector.microsoft_graph import (
    GRAPH_BASE,
    GraphClient,
    SCOPE_DEFAULT,
    authorize_endpoint,
    build_oauth_client,
    client_credentials_token,
    graph_client_from_credentials,
    token_endpoint,
)
from constellation_connector.testing import FakeResponse, fake_session


def _graph_client(session, token_value="abc", **kw):
    token = OAuth2Token(access_token=token_value, expires_at=time.time() + 600)
    oauth = OAuth2Client(token=token)
    http = HTTPClient(
        base_url=GRAPH_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return GraphClient(oauth=oauth, http=http, **kw)


class TestEndpoints:
    def test_token_endpoint_default(self):
        assert (
            token_endpoint()
            == "https://login.microsoftonline.com/common/oauth2/v2.0/token"
        )

    def test_token_endpoint_specific_tenant(self):
        assert "tenant-123" in token_endpoint("tenant-123")

    def test_authorize_endpoint(self):
        assert "authorize" in authorize_endpoint()


class TestClientCredentialsToken:
    @patch("constellation_connector.microsoft_graph.requests.post")
    def test_success(self, mock_post):
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {
                "access_token": "t",
                "expires_in": 3600,
                "token_type": "Bearer",
            },
        )
        token = client_credentials_token("tenant-1", "cid", "csec")
        assert token.access_token == "t"
        assert token.expires_at > time.time()
        sent = mock_post.call_args.kwargs["data"]
        assert sent["grant_type"] == "client_credentials"
        assert sent["scope"] == SCOPE_DEFAULT

    @patch("constellation_connector.microsoft_graph.requests.post")
    def test_failure_raises_invalid_token(self, mock_post):
        mock_post.return_value = MagicMock(status_code=401, text="bad creds")
        with pytest.raises(ExecutionError) as exc:
            client_credentials_token("tenant-1", "cid", "csec")
        assert exc.value.code == INVALID_TOKEN


class TestBuildOAuthClient:
    def test_uses_credentials(self):
        client = build_oauth_client(
            {"access_token": "abc", "refresh_token": "r", "expires_in": 3600},
            client_id="cid",
            client_secret="sec",
        )
        assert client.token.access_token == "abc"
        assert client.token.refresh_token == "r"
        assert client.client_id == "cid"


class TestGraphClient:
    def test_get_attaches_bearer(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        c = _graph_client(session)
        result = c.get("/me")
        assert result == {"id": "u1"}
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer abc"

    def test_immutable_id_prefer_header(self):
        session = fake_session([FakeResponse(200, json_body={})])
        c = _graph_client(session)
        c.get("/me")
        headers = session.request.call_args.kwargs["headers"]
        assert 'IdType="ImmutableId"' in headers["Prefer"]

    def test_disable_immutable_ids(self):
        session = fake_session([FakeResponse(200, json_body={})])
        c = _graph_client(session, immutable_ids=False)
        c.get("/me")
        headers = session.request.call_args.kwargs["headers"]
        assert "Prefer" not in headers

    def test_timezone_added_to_prefer(self):
        session = fake_session([FakeResponse(200, json_body={})])
        c = _graph_client(session, timezone="UTC")
        c.get("/me/events")
        headers = session.request.call_args.kwargs["headers"]
        assert 'outlook.timezone="UTC"' in headers["Prefer"]
        assert 'IdType="ImmutableId"' in headers["Prefer"]

    def test_extra_prefer_header_merged(self):
        session = fake_session([FakeResponse(200, json_body={})])
        c = _graph_client(session)
        c.get("/me", headers={"Prefer": 'outlook.body-content-type="text"'})
        headers = session.request.call_args.kwargs["headers"]
        assert 'IdType="ImmutableId"' in headers["Prefer"]
        assert 'outlook.body-content-type="text"' in headers["Prefer"]


class TestPagination:
    def test_iter_pages_follows_next_link(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": 1}, {"id": 2}],
                        "@odata.nextLink": "https://graph.microsoft.com/v1.0/me/messages?$skiptoken=abc",
                    },
                ),
                FakeResponse(200, json_body={"value": [{"id": 3}]}),
            ]
        )
        c = _graph_client(session)
        pages = list(c.iter_pages("/me/messages"))
        assert len(pages) == 2

    def test_iter_items_flattens(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": 1}, {"id": 2}],
                        "@odata.nextLink": "https://graph.microsoft.com/v1.0/x?p=2",
                    },
                ),
                FakeResponse(200, json_body={"value": [{"id": 3}]}),
            ]
        )
        c = _graph_client(session)
        ids = [item["id"] for item in c.iter_items("/me/messages")]
        assert ids == [1, 2, 3]

    def test_iter_pages_single_page(self):
        session = fake_session([FakeResponse(200, json_body={"value": [{"id": 1}]})])
        c = _graph_client(session)
        pages = list(c.iter_pages("/me"))
        assert len(pages) == 1


class TestDelta:
    def test_first_call_returns_items_and_delta_link(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "m1"}, {"id": "m2"}],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/messages/delta?$deltatoken=t1",
                    },
                ),
            ]
        )
        c = _graph_client(session)
        items, next_delta = c.delta("/me/messages/delta")
        assert len(items) == 2
        assert "deltatoken=t1" in next_delta

    def test_paginated_delta(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "m1"}],
                        "@odata.nextLink": "https://graph.microsoft.com/v1.0/me/messages/delta?$skiptoken=s1",
                    },
                ),
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "m2"}],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/messages/delta?$deltatoken=t2",
                    },
                ),
            ]
        )
        c = _graph_client(session)
        items, next_delta = c.delta("/me/messages/delta")
        assert [i["id"] for i in items] == ["m1", "m2"]
        assert "deltatoken=t2" in next_delta

    def test_subsequent_call_with_delta_link(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "m3"}],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/messages/delta?$deltatoken=t3",
                    },
                ),
            ]
        )
        c = _graph_client(session)
        items, next_delta = c.delta(
            "https://graph.microsoft.com/v1.0/me/messages/delta?$deltatoken=t2"
        )
        assert [i["id"] for i in items] == ["m3"]


class TestGraphClientFromCredentials:
    def test_returns_graph_client(self):
        c = graph_client_from_credentials({"access_token": "x"})
        assert isinstance(c, GraphClient)
        assert c.oauth.token.access_token == "x"
