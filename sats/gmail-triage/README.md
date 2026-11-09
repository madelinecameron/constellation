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

A Google OAuth token with the `gmail.readonly` and `gmail.modify` scopes:

```json
{"access_token": "ya29...", "refresh_token": "1//...", "expires_in": "3599"}
```

The connector refreshes an expired token only when `GOOGLE_CLIENT_ID` and
`GOOGLE_CLIENT_SECRET` are set in its environment. Without them, supply a fresh
`access_token` before the old one expires.

## Lock

`sat.lock` is not checked in. Generate it with `sat lock` after building the
image; `make image-gmail-triage` copies it into the image when it exists.
