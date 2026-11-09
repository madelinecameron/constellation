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
| `gmail.modify_labels` | write | `remove_labels` may only contain `INBOX` |

Removing `INBOX` archives a message. `add_labels` is not pinned, so any label
can be added, including the system labels `TRASH` and `SPAM`.

## What it can't do

- Send, draft or forward mail.
- Delete messages or threads, or call the trash tools.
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
