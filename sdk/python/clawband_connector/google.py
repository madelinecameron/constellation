"""Google APIs helpers — auth + scope constants for Workspace connectors.

Used by Drive, Contacts (People API), Docs, Sheets, Slides, Gmail (alternate),
Calendar (alternate). The pattern is the standard OAuth 2.0 auth-code flow:
the frontend obtains access_token + refresh_token, the adapter receives them
in the credentials dict, and ``build_oauth_client`` wraps them in an
:class:`OAuth2Client` that auto-refreshes against Google's token endpoint.

Unlike Microsoft Graph, each Google API has its own base URL
(``www.googleapis.com/drive/v3``, ``people.googleapis.com/v1``, ``docs.googleapis.com/v1``).
Each connector configures its own ``HTTPClient`` and just borrows the
:class:`OAuth2Client` from here for bearer auth.
"""

from typing import Optional

from .oauth import OAuth2Client, from_credentials

# Token endpoint (v2) — used for refresh_token grant.
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
AUTHORIZE_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo"

# Common scopes. Connectors typically combine 1–2 of these with openid/email
# in the auth-code flow run by the frontend.
SCOPE_OPENID = "openid"
SCOPE_EMAIL = "email"
SCOPE_PROFILE = "profile"

# Drive
SCOPE_DRIVE_READONLY = "https://www.googleapis.com/auth/drive.readonly"
SCOPE_DRIVE = "https://www.googleapis.com/auth/drive"
SCOPE_DRIVE_FILE = "https://www.googleapis.com/auth/drive.file"
SCOPE_DRIVE_METADATA = "https://www.googleapis.com/auth/drive.metadata"

# People (Contacts)
SCOPE_CONTACTS_READONLY = "https://www.googleapis.com/auth/contacts.readonly"
SCOPE_CONTACTS = "https://www.googleapis.com/auth/contacts"

# Docs / Sheets / Slides
SCOPE_DOCUMENTS_READONLY = "https://www.googleapis.com/auth/documents.readonly"
SCOPE_DOCUMENTS = "https://www.googleapis.com/auth/documents"
SCOPE_SPREADSHEETS_READONLY = "https://www.googleapis.com/auth/spreadsheets.readonly"
SCOPE_SPREADSHEETS = "https://www.googleapis.com/auth/spreadsheets"
SCOPE_PRESENTATIONS_READONLY = "https://www.googleapis.com/auth/presentations.readonly"
SCOPE_PRESENTATIONS = "https://www.googleapis.com/auth/presentations"

# Gmail / Calendar (re-exported here for convenience even though those
# connectors already exist; future shared use).
SCOPE_GMAIL_READONLY = "https://www.googleapis.com/auth/gmail.readonly"
SCOPE_CALENDAR_READONLY = "https://www.googleapis.com/auth/calendar.readonly"


def build_oauth_client(
    credentials: dict,
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None,
) -> OAuth2Client:
    """Wrap the credentials dict in an OAuth2Client with Google's token endpoint.

    Pass ``client_id`` / ``client_secret`` for refresh-on-expiry to work
    (Google requires both on every refresh_token grant).
    """
    return OAuth2Client(
        token=from_credentials(credentials),
        token_endpoint=TOKEN_ENDPOINT,
        client_id=client_id,
        client_secret=client_secret,
    )
