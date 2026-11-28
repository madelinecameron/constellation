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

## Use it

Copy the sat into your sat home, then authorize it, start it and connect
Claude Code. Run the copy from the repository root:

```sh
mkdir -p ~/.config/constellation/sats
cp -r sats/gmail-triage ~/.config/constellation/sats/
sat auth gmail-triage     # see Credentials below
sat up gmail-triage
sat connect claude-code gmail-triage
```

If you set `CONSTELLATION_HOME`, copy into `$CONSTELLATION_HOME/sats/`
instead. To change the sat, run `sat edit gmail-triage`. If you edit
`sat.yaml` by hand, run `sat edit gmail-triage` afterwards: `sat up` refuses
to start a sat whose `sat.lock` does not match its `sat.yaml`.

## Credentials

A Google OAuth token with the `gmail.readonly` and `gmail.modify` scopes.
Create an OAuth client of type "Desktop app" in Google Cloud, then run:

```sh
export SAT_OAUTH_CLIENT_ID=<client id>
export SAT_OAUTH_CLIENT_SECRET=<client secret>
sat auth gmail-triage
```

`sat auth` opens the Google consent page for exactly the two scopes in
`sat.yaml` (it also prints the URL), receives the redirect on a random
localhost port and saves the token, refresh token and client in the sat
home. The sat refreshes expired tokens with them, so no client settings are
needed at run time.
