from constellation_connector import OAuth2Client
from constellation_connector.google import (
    AUTHORIZE_ENDPOINT,
    SCOPE_DRIVE_READONLY,
    SCOPE_OPENID,
    TOKEN_ENDPOINT,
    USERINFO_ENDPOINT,
    build_oauth_client,
)


def test_endpoints_constants():
    assert TOKEN_ENDPOINT == "https://oauth2.googleapis.com/token"
    assert AUTHORIZE_ENDPOINT.endswith("/auth")
    assert USERINFO_ENDPOINT.endswith("/userinfo")


def test_scope_constants():
    assert SCOPE_OPENID == "openid"
    assert "drive.readonly" in SCOPE_DRIVE_READONLY


def test_build_oauth_client_uses_credentials():
    client = build_oauth_client(
        {"access_token": "abc", "refresh_token": "r", "expires_in": 3600},
        client_id="cid",
        client_secret="sec",
    )
    assert isinstance(client, OAuth2Client)
    assert client.token.access_token == "abc"
    assert client.token.refresh_token == "r"
    assert client.token_endpoint == TOKEN_ENDPOINT
    assert client.client_id == "cid"
    assert client.client_secret == "sec"


def test_build_oauth_client_without_client_creds():
    # Refresh won't work, but construction should still succeed.
    client = build_oauth_client({"access_token": "abc"})
    assert client.token.access_token == "abc"
    assert client.client_id is None
