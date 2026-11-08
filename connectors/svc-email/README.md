# svc-email

Email connectors for the ClawBand integration platform.

## Connectors in this service

| Connector | Provider |
|---|---|
| `connector-gmail/` | Gmail (Google API v1) |
| `connector-outlook/` | Outlook (Microsoft Graph) |

## History

This repo originally housed a Go adapter at `adapter/gmail.go`. It was
superseded by `connector-gmail/` (Python, broader capability surface) and
removed; see git history for the legacy implementation.
