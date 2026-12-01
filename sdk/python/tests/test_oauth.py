import threading
import time
from unittest.mock import MagicMock, patch

import pytest
import requests

from constellation_connector import (
    ExecutionError,
    INVALID_TOKEN,
    OAuth2Client,
    OAuth2Token,
    UPSTREAM_ERROR,
    from_credentials,
)


class TestOAuth2Token:
    def test_not_expired_when_no_expiry(self):
        t = OAuth2Token(access_token="x")
        assert t.is_expired() is False

    def test_expired_within_leeway(self):
        t = OAuth2Token(access_token="x", expires_at=time.time() + 10)
        assert t.is_expired(leeway=30) is True

    def test_not_expired_beyond_leeway(self):
        t = OAuth2Token(access_token="x", expires_at=time.time() + 120)
        assert t.is_expired(leeway=30) is False

    def test_auth_header(self):
        t = OAuth2Token(access_token="abc", token_type="Bearer")
        assert t.auth_header() == {"Authorization": "Bearer abc"}

    def test_auth_header_custom_type(self):
        t = OAuth2Token(access_token="xyz", token_type="MAC")
        assert t.auth_header() == {"Authorization": "MAC xyz"}


class TestFromCredentials:
    def test_minimal(self):
        t = from_credentials({"access_token": "abc"})
        assert t.access_token == "abc"
        assert t.refresh_token is None
        assert t.token_type == "Bearer"

    def test_expires_in_converted_to_expires_at(self):
        before = time.time()
        t = from_credentials({"access_token": "x", "expires_in": 60})
        assert t.expires_at >= before + 59

    def test_expires_at_preserved(self):
        t = from_credentials({"access_token": "x", "expires_at": 12345.0})
        assert t.expires_at == 12345.0


class TestOAuth2Client:
    def test_returns_token_when_not_expired(self):
        token = OAuth2Token(access_token="fresh", expires_at=time.time() + 600)
        client = OAuth2Client(token=token)
        assert client.get_valid_token() is token

    def test_calls_refresh_fn_when_expired(self):
        old = OAuth2Token(access_token="old", expires_at=time.time() - 10)
        new = OAuth2Token(access_token="new", expires_at=time.time() + 600)
        refresh_fn = MagicMock(return_value=new)
        client = OAuth2Client(token=old, refresh_fn=refresh_fn)
        result = client.get_valid_token()
        assert result is new
        refresh_fn.assert_called_once_with(old)

    def test_on_refresh_callback(self):
        old = OAuth2Token(access_token="old", expires_at=time.time() - 10)
        new = OAuth2Token(access_token="new", expires_at=time.time() + 600)
        observed = []
        client = OAuth2Client(
            token=old,
            refresh_fn=lambda _t: new,
            on_refresh=observed.append,
        )
        client.get_valid_token()
        assert observed == [new]

    def test_auth_header_uses_valid_token(self):
        token = OAuth2Token(access_token="abc", expires_at=time.time() + 600)
        client = OAuth2Client(token=token)
        assert client.auth_header() == {"Authorization": "Bearer abc"}

    def test_concurrent_get_only_refreshes_once(self):
        old = OAuth2Token(access_token="old", expires_at=time.time() - 10)
        new = OAuth2Token(access_token="new", expires_at=time.time() + 600)
        call_count = {"n": 0}

        def slow_refresh(_t):
            call_count["n"] += 1
            time.sleep(0.05)
            return new

        client = OAuth2Client(token=old, refresh_fn=slow_refresh)
        threads = [threading.Thread(target=client.get_valid_token) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert call_count["n"] == 1


class TestRefreshViaEndpoint:
    @patch("constellation_connector.oauth.requests.post")
    def test_standard_refresh(self, mock_post):
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {
                "access_token": "new",
                "expires_in": 3600,
                "token_type": "Bearer",
            },
        )
        old = OAuth2Token(
            access_token="old", refresh_token="r", expires_at=time.time() - 10
        )
        client = OAuth2Client(
            token=old,
            token_endpoint="https://example.com/token",
            client_id="cid",
            client_secret="sec",
        )
        new = client.get_valid_token()
        assert new.access_token == "new"
        sent = mock_post.call_args.kwargs["data"]
        assert sent["grant_type"] == "refresh_token"
        assert sent["refresh_token"] == "r"
        assert sent["client_id"] == "cid"

    @patch("constellation_connector.oauth.requests.post")
    def test_keeps_refresh_token_when_endpoint_omits_it(self, mock_post):
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {"access_token": "new", "expires_in": 3600},
        )
        old = OAuth2Token(
            access_token="old", refresh_token="keepme", expires_at=time.time() - 10
        )
        client = OAuth2Client(token=old, token_endpoint="https://example.com/token")
        new = client.get_valid_token()
        assert new.refresh_token == "keepme"

    @patch("constellation_connector.oauth.requests.post")
    def test_400_raises_invalid_token(self, mock_post):
        mock_post.return_value = MagicMock(status_code=400, text="bad refresh")
        old = OAuth2Token(
            access_token="old", refresh_token="r", expires_at=time.time() - 10
        )
        client = OAuth2Client(token=old, token_endpoint="https://example.com/token")
        with pytest.raises(ExecutionError) as exc:
            client.get_valid_token()
        assert exc.value.code == INVALID_TOKEN

    @patch("constellation_connector.oauth.requests.post")
    def test_500_raises_upstream_retryable(self, mock_post):
        mock_post.return_value = MagicMock(status_code=503, text="down")
        old = OAuth2Token(
            access_token="old", refresh_token="r", expires_at=time.time() - 10
        )
        client = OAuth2Client(token=old, token_endpoint="https://example.com/token")
        with pytest.raises(ExecutionError) as exc:
            client.get_valid_token()
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    @patch("constellation_connector.oauth.requests.post")
    def test_network_error_is_upstream_retryable(self, mock_post):
        mock_post.side_effect = requests.ConnectionError("no route")
        old = OAuth2Token(
            access_token="old", refresh_token="r", expires_at=time.time() - 10
        )
        client = OAuth2Client(token=old, token_endpoint="https://example.com/token")
        with pytest.raises(ExecutionError) as exc:
            client.get_valid_token()
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_no_refresh_token_raises_invalid(self):
        old = OAuth2Token(access_token="old", expires_at=time.time() - 10)
        client = OAuth2Client(token=old, token_endpoint="https://example.com/token")
        with pytest.raises(ExecutionError) as exc:
            client.get_valid_token()
        assert exc.value.code == INVALID_TOKEN

    def test_no_endpoint_raises_invalid(self):
        old = OAuth2Token(
            access_token="old", refresh_token="r", expires_at=time.time() - 10
        )
        client = OAuth2Client(token=old)
        with pytest.raises(ExecutionError) as exc:
            client.get_valid_token()
        assert exc.value.code == INVALID_TOKEN
