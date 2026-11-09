# gmail-triage

Reads a Gmail mailbox and labels messages, using
[`connector-gmail`](../../connectors/svc-email/connector-gmail).

## What it can do

| Tool | Effect | Pins |
| --- | --- | --- |
| `gmail.list_messages` | read | |
| `gmail.get_message` | read | |
| `gmail.read_subjects` | read | |
| `gmail.read_body` | read | |
| `gmail.list_threads` | read | |
| `gmail.get_thread` | read | |
| `gmail.list_labels` | read | |
| `gmail.get_label` | read | |
| `gmail.get_profile` | read | |
| `gmail.modify_labels` | write | `add_labels` may not contain `TRASH` or `SPAM`; `remove_labels` may only contain `INBOX` |

Removing `INBOX` archives a message. Any label other than `TRASH` and `SPAM`
can be added.

## What it can't do

- Send, draft or forward mail.
- Move messages or threads to the trash or to spam, or delete them.
- Remove any label other than `INBOX`.
- Create, edit or delete labels, filters or settings.

## Credentials

A Google OAuth token with the `gmail.readonly` and `gmail.modify` scopes.
Create an OAuth client of type "Desktop app" in Google Cloud, then run from the
repository root:

```sh
export SAT_OAUTH_CLIENT_ID=<client id>
export SAT_OAUTH_CLIENT_SECRET=<client secret>
mkdir -p deploy/compose/secrets
sat auth sats/gmail-triage --out deploy/compose/secrets/gmail-triage.json
```

`sat auth` opens the Google consent page for exactly the two scopes in
`sat.yaml` (it also prints the URL), receives the redirect on a random
localhost port and writes the token, refresh token and client to the
credentials file with mode 0600. The sat refreshes expired tokens from that
file, so no client settings are needed at run time.

## Lock

`sat.lock` pins `sat.yaml` and the input schema of each capability, and
`make image-gmail-triage` copies it into the image. After changing `sat.yaml`, run
from the repository root:

```sh
sat lock sats/gmail-triage --image constellation/sat-gmail-triage:dev
make image-gmail-triage
```

The sat refuses to start if its lock does not match `sat.yaml` or the
connector.
