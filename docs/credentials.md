# Credentials file

A sat that declares `credentials` in `sat.yaml` reads them from one JSON file,
mounted at `/run/secrets/sat-credentials` (or `SAT_CREDENTIALS_FILE`).

The normal way to make this file is `sat auth <sat-dir>`, which prompts for
API-key fields or runs the OAuth flow, checks the result against the connector
and writes it with `--to file`, `docker` or `k8s`. For an OAuth sat on a
server without a browser, run `sat auth` on a machine that has one and copy
the file over, or write the file by hand as described here.

## Format

The file is one JSON object. Unknown keys, duplicate keys, keys that differ
only in case and anything after the object are rejected.

| Key | Required | Meaning |
| --- | --- | --- |
| `version` | yes | `1` |
| `provider` | yes | Credential provider. With `kind`, it must match one of the `credentials` entries in `sat.yaml`. |
| `kind` | yes | `api_key` or `oauth2` |
| `credentials` | `api_key` | String fields passed to the connector as they are. An `api_key` file needs at least one; `sat auth` writes `access_token` unless given `--field`. An `oauth2` file may add fields here too, except that `refresh_token` and `client_secret` never reach the connector. |
| `oauth` | `oauth2` | The OAuth token, below. Not allowed for `api_key`. |

`oauth` holds:

| Key | Required | Meaning |
| --- | --- | --- |
| `access_token` | yes | Access token sent to the API |
| `refresh_token` | no | Without it the sat cannot refresh the token |
| `token_type` | no | Usually `Bearer` |
| `expiry` | no | RFC 3339 time. The sat refreshes the token a minute before it. Without it, the token is refreshed only when the API rejects it. |
| `scopes` | no | Scopes the token was granted |
| `client_id`, `client_secret` | for refresh | The OAuth client the token was issued to |
| `vars` | no | Values for the provider's URL placeholders, e.g. `{"tenant": "contoso"}` for `microsoft` or `{"instance": "mastodon.social"}` for `mastodon` |

For `oauth2`, `provider` must be one the sat knows how to refresh with, such
as `google`, `microsoft` or `slack`; see `internal/oauth/provider.go`.

The sat keeps refreshed tokens in memory and never writes the file, so it can
be mounted read-only. After a restart, the sat refreshes again from the
refresh token in the file.

## Examples

An API key, as `sat auth sats/github-issues` writes it:

```json
{
  "version": 1,
  "provider": "github",
  "kind": "api_key",
  "credentials": {
    "access_token": "github_pat_FAKE0000000000000000000000"
  }
}
```

A Google OAuth token for `sats/gmail-triage`:

```json
{
  "version": 1,
  "provider": "google",
  "kind": "oauth2",
  "oauth": {
    "access_token": "ya29.FAKE-access-token",
    "refresh_token": "1//FAKE-refresh-token",
    "token_type": "Bearer",
    "expiry": "2026-01-01T00:00:00Z",
    "scopes": [
      "https://www.googleapis.com/auth/gmail.readonly",
      "https://www.googleapis.com/auth/gmail.modify"
    ],
    "client_id": "000000000000-fake.apps.googleusercontent.com",
    "client_secret": "FAKE-client-secret"
  }
}
```

## Owner and mode

The sat images start as root, read the file as UID 10001 and run the
connector as UID 10002 with group 10002 and no supplementary groups. A sat
started as root refuses to start if UID 10002 can open the file, so the
connector never sees the refresh token or client secret. Make the file
readable by UID 10001 only:

```sh
sudo chown 10001 sat-credentials.json
sudo chmod 0400 sat-credentials.json
```

Docker Compose secrets keep the host file's owner and mode. A sat started as
any other user runs the connector as that user and logs a warning that the
connector can read the file.
