"""Microsoft Graph helpers — auth, paginated reads, delta queries.

Used by Wave 1 connectors:
  - Outlook mail (svc-email/connector-outlook)
  - Outlook calendar (svc-calendar/connector-outlook-calendar)
  - OneDrive (svc-cloud-storage/connector-onedrive)
  - Outlook contacts (svc-contacts/connector-outlook-contacts)
  - Microsoft Teams (svc-messaging/connector-teams)

Provides:
  - Token endpoints (auth-code + client-credentials flows)
  - GraphClient: HTTPClient pre-wired with bearer auth, immutable-ID header,
    optional ``outlook.timezone`` Prefer header, ``@odata.nextLink`` pagination,
    ``@odata.deltaLink`` delta sync
  - Common scope constants
"""

import time
from typing import Iterator, Optional

import requests

from .errors import ExecutionError, INVALID_TOKEN, UPSTREAM_ERROR
from .http import HTTPClient
from .oauth import OAuth2Client, OAuth2Token, from_credentials

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
GRAPH_BETA = "https://graph.microsoft.com/beta"

# Tenant aliases. Use a real tenant ID for single-tenant apps.
TENANT_COMMON = "common"  # personal + work/school
TENANT_ORGANIZATIONS = "organizations"  # work/school only
TENANT_CONSUMERS = "consumers"  # personal only

# Most-used scopes. Pass these in OAuth flows or to client_credentials_token.
SCOPE_MAIL_READ = "https://graph.microsoft.com/Mail.Read"
SCOPE_MAIL_READWRITE = "https://graph.microsoft.com/Mail.ReadWrite"
SCOPE_MAIL_SEND = "https://graph.microsoft.com/Mail.Send"
SCOPE_CALENDARS_READ = "https://graph.microsoft.com/Calendars.Read"
SCOPE_CALENDARS_READWRITE = "https://graph.microsoft.com/Calendars.ReadWrite"
SCOPE_FILES_READ = "https://graph.microsoft.com/Files.Read"
SCOPE_FILES_READWRITE = "https://graph.microsoft.com/Files.ReadWrite"
SCOPE_CONTACTS_READ = "https://graph.microsoft.com/Contacts.Read"
SCOPE_CONTACTS_READWRITE = "https://graph.microsoft.com/Contacts.ReadWrite"
SCOPE_TEAMS_READ_BASIC = "https://graph.microsoft.com/Team.ReadBasic.All"
SCOPE_CHANNEL_MESSAGE_SEND = "https://graph.microsoft.com/ChannelMessage.Send"
SCOPE_CHAT_READ = "https://graph.microsoft.com/Chat.Read"
SCOPE_USER_READ = "https://graph.microsoft.com/User.Read"
SCOPE_OFFLINE_ACCESS = "offline_access"
SCOPE_DEFAULT = "https://graph.microsoft.com/.default"  # client-credentials


def token_endpoint(tenant: str = TENANT_COMMON) -> str:
    """v2 token endpoint for the Microsoft identity platform."""
    return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"


def authorize_endpoint(tenant: str = TENANT_COMMON) -> str:
    """v2 authorize endpoint (used by frontends building auth-code URLs)."""
    return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"


def client_credentials_token(
    tenant: str,
    client_id: str,
    client_secret: str,
    scope: str = SCOPE_DEFAULT,
    timeout: float = 30.0,
) -> OAuth2Token:
    """Acquire an app-only token via the client_credentials grant.

    For daemon scenarios (no signed-in user). Most consumer-style connectors
    should use the auth-code flow + refresh_token instead — see
    :func:`build_oauth_client`.
    """
    try:
        resp = requests.post(
            token_endpoint(tenant),
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
                "scope": scope,
            },
            timeout=timeout,
        )
    except requests.RequestException as e:
        raise ExecutionError(
            UPSTREAM_ERROR, f"token endpoint network error: {e}", retryable=True
        ) from e

    if resp.status_code != 200:
        raise ExecutionError(
            INVALID_TOKEN,
            f"client_credentials failed ({resp.status_code}): {resp.text[:200]}",
        )
    body = resp.json()
    return OAuth2Token(
        access_token=body["access_token"],
        expires_at=time.time() + float(body.get("expires_in", 3600)),
        token_type=body.get("token_type") or "Bearer",
        scope=body.get("scope") or scope,
    )


def build_oauth_client(
    credentials: dict,
    tenant: str = TENANT_COMMON,
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None,
) -> OAuth2Client:
    """Build an OAuth2Client from the credentials dict an adapter receives.

    ``credentials`` must include ``access_token`` and may include
    ``refresh_token``, ``expires_at``/``expires_in``, ``token_type``, ``scope``.
    Pass ``client_id``/``client_secret`` if you want refresh-on-expiry to work.
    """
    return OAuth2Client(
        token=from_credentials(credentials),
        token_endpoint=token_endpoint(tenant),
        client_id=client_id,
        client_secret=client_secret,
    )


class GraphClient:
    """HTTPClient pre-wired for Microsoft Graph.

    Adds:
      - Bearer auth from an OAuth2Client (auto-refreshes)
      - ``Prefer: IdType="ImmutableId"`` header by default — Graph's mutable IDs
        rotate on move/copy and break sync state, so always opt into immutable
      - Optional ``Prefer: outlook.timezone="..."`` header
      - ``iter_pages`` / ``iter_items`` for ``@odata.nextLink`` pagination
      - ``delta`` for change-tracking endpoints
    """

    def __init__(
        self,
        oauth: OAuth2Client,
        base_url: str = GRAPH_BASE,
        timezone: Optional[str] = None,
        immutable_ids: bool = True,
        http: Optional[HTTPClient] = None,
    ):
        self.oauth = oauth
        self.http = http or HTTPClient(base_url=base_url)
        self.timezone = timezone
        self.immutable_ids = immutable_ids

    def _headers(self, extra: Optional[dict] = None) -> dict:
        headers = self.oauth.auth_header()
        prefer_parts: list[str] = []
        if self.immutable_ids:
            prefer_parts.append('IdType="ImmutableId"')
        if self.timezone:
            prefer_parts.append(f'outlook.timezone="{self.timezone}"')
        if prefer_parts:
            headers["Prefer"] = ", ".join(prefer_parts)
        if extra:
            for k, v in extra.items():
                if k.lower() == "prefer" and "Prefer" in headers:
                    headers["Prefer"] = f"{headers['Prefer']}, {v}"
                else:
                    headers[k] = v
        return headers

    # --- Single-call methods -------------------------------------------------

    def get(
        self, path: str, params: Optional[dict] = None, headers: Optional[dict] = None
    ) -> dict:
        resp = self.http.get(path, params=params, headers=self._headers(headers))
        return resp.json() if resp.content else {}

    def post(
        self, path: str, json: Optional[dict] = None, headers: Optional[dict] = None
    ) -> dict:
        resp = self.http.post(path, json=json, headers=self._headers(headers))
        return resp.json() if resp.content else {}

    def patch(self, path: str, json: dict, headers: Optional[dict] = None) -> dict:
        resp = self.http.patch(path, json=json, headers=self._headers(headers))
        return resp.json() if resp.content else {}

    def delete(self, path: str, headers: Optional[dict] = None) -> None:
        self.http.delete(path, headers=self._headers(headers))

    # --- Pagination ---------------------------------------------------------

    def iter_pages(
        self,
        path_or_url: str,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> Iterator[dict]:
        """Yield each page of an OData collection, following ``@odata.nextLink``.

        First call uses ``params``; subsequent calls follow the absolute
        ``@odata.nextLink`` URL (which already encodes the necessary state).
        """
        page = self.get(path_or_url, params=params, headers=headers)
        yield page
        while page.get("@odata.nextLink"):
            page = self.get(page["@odata.nextLink"], headers=headers)
            yield page

    def iter_items(
        self,
        path: str,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> Iterator[dict]:
        """Yield every item in ``page['value']`` across all pages."""
        for page in self.iter_pages(path, params=params, headers=headers):
            for item in page.get("value", []):
                yield item

    # --- Delta query --------------------------------------------------------

    def delta(
        self,
        path_or_delta_link: str,
        headers: Optional[dict] = None,
    ) -> tuple[list[dict], str]:
        """Fetch all delta pages starting from ``path_or_delta_link``.

        Pass an endpoint path on the first call (e.g. ``/me/messages/delta``).
        On subsequent calls, pass the ``next_delta_link`` you got back. Returns
        ``(items, next_delta_link)``; persist ``next_delta_link`` for next sync.
        """
        items: list[dict] = []
        next_delta = ""
        page = self.get(path_or_delta_link, headers=headers)
        while True:
            items.extend(page.get("value", []))
            if "@odata.deltaLink" in page:
                next_delta = page["@odata.deltaLink"]
                break
            next_link = page.get("@odata.nextLink")
            if not next_link:
                break
            page = self.get(next_link, headers=headers)
        return items, next_delta

    # --- Misc ---------------------------------------------------------------

    def me(self) -> dict:
        """Return the signed-in user (sanity check / discovery)."""
        return self.get("/me")


def graph_client_from_credentials(
    credentials: dict,
    tenant: str = TENANT_COMMON,
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None,
    base_url: str = GRAPH_BASE,
    timezone: Optional[str] = None,
    immutable_ids: bool = True,
) -> GraphClient:
    """One-liner used at the top of ``adapter.execute``.

    Wraps :func:`build_oauth_client` and constructs a GraphClient ready to use.
    """
    oauth = build_oauth_client(
        credentials, tenant=tenant, client_id=client_id, client_secret=client_secret
    )
    return GraphClient(
        oauth=oauth, base_url=base_url, timezone=timezone, immutable_ids=immutable_ids
    )
