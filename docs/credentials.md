# Credentials

A sat that declares `credentials` in `sat.yaml` needs one credentials file.
`sat auth <name>` makes it: it prompts for API-key fields or runs the OAuth
flow, checks the result against the connector and saves it in the sat's
credential store. `sat up` writes it into the sat's container, in memory
only, each time it starts the sat.

## Where they are kept

By default they are kept in the sat home at `<home>/credentials/<name>.json`.
The directory is mode 0700 and the files 0600.

With `sat auth <name> --vault <path>`, they are kept in HashiCorp Vault
instead, as a JSON string in one field of a KV v2 entry. The field is the
sat's name in `lower_snake_case` plus `_credentials`, e.g.
`github_issues_credentials` for `github-issues`. `sat auth` patches only that
field and leaves the entry's other fields alone, creating the entry if it
does not exist. It then writes `<home>/credentials/<name>.ref`, which holds
the reference:

```
vault://<path>#<field>
```

and deletes any `<name>.json`. Every later command (`sat up`, `sat ls`,
`sat inspect`, `sat rm`) reads the `.ref` file and uses Vault for that sat.
Running `sat auth` again without `--vault` keeps the credentials where they
are, in the same Vault field. To move the sat back to a file, run
`sat auth <name> --file`, which writes `<name>.json` and deletes the `.ref`.
Whenever `sat auth` saves a sat's credentials somewhere new (to a file from
Vault, to Vault from a file, or to another Vault entry), it then deletes the
old copy. If that fails, for example because Vault is unreachable, the new
credentials stay saved and `sat auth` prints where the old copy is and the
command that deletes it.
`sat` calls the `vault` CLI, which reads `VAULT_ADDR`, `VAULT_TOKEN` and the
rest of its configuration from the environment.

## Tokens or OAuth

`sat init` gives a sat an `api_key` credential, a token you paste, when the
provider's connector accepts a personal token as `access_token` (GitHub,
GitLab, Slack, Notion, Asana, Todoist), and `oauth2` for other providers whose
tools name OAuth scopes. `sat auth` opens the page that creates the token,
prefilled for GitHub and GitLab.

## OAuth clients

An `oauth2` sat signs in through an OAuth app (client) registered with the
provider. `sat auth` asks for its client ID and secret the first time, after
printing where to create the app and the redirect URI to register,
`http://127.0.0.1:8976/callback`. It saves them in
`<home>/oauth-clients/<provider>.json` (directory 0700, file 0600):

```
{
  "client_id": "Ov23li0123456789abcd",
  "client_secret": "..."
}
```

Every later `sat auth` for a sat on that provider uses the saved client.
`--client-id` and `--client-secret`, or `$SAT_OAUTH_CLIENT_ID` and
`$SAT_OAUTH_CLIENT_SECRET`, override it, and a client that signs in
successfully replaces it. Each sat's credentials file also keeps the client
its token was issued to, for refreshing.

For an OAuth sat on a server without a browser, run `sat auth` on a machine
that has one and copy `<name>.json` over, or write the file by hand as
described below.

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

The sat keeps refreshed tokens in memory and never writes the file. After a
restart, the sat refreshes again from the refresh token in the file.

## Examples

An API key, as `sat auth github-issues` saves it:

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

A Google OAuth token for `gmail-triage`:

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

## Owner and mode in the container

Inside the container the file is `/run/secrets/sat-credentials` (or
`SAT_CREDENTIALS_FILE`). `/run/secrets` is a tmpfs owned by UID 10001 with
mode 0700, so the file lives only in memory: it is never written to the
host's disk and is gone when the container stops, crashes or the host
reboots. Docker cannot copy into a tmpfs, so `sat up` starts the container
first and then streams the file over standard input to
`docker exec --user 10001:10001 <container> sat-runtime write-credentials`,
which checks that it parses and writes it with mode 0400. No `sudo` or
`chown` is needed on the host. The runtime waits up to 60 seconds for the
file before it gives up.

Because the credentials are gone once the container stops, a sat that has
credentials is not restarted by Docker on its own (its restart policy is
`no`). After a reboot or a crash, run `sat up` again. The runtime starts as
root, reads the file as UID 10001 and runs the connector as UID 10002 with
group 10002 and no supplementary groups. A sat started as root refuses to
start if UID 10002 can open the file, so the connector never sees the
refresh token or client secret.

A sat started as any other user runs the connector as that user and logs a
warning that the connector can read the file.
