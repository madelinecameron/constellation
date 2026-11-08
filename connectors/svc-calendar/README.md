# svc-calendar

Calendar connectors for the ClawBand integration platform.

## Connectors in this service

| Connector | Provider |
|---|---|
| `connector-google-calendar/` | Google Calendar (v3) |
| `connector-outlook-calendar/` | Outlook Calendar (Microsoft Graph) |

## History

This repo originally housed a Go adapter at `adapter/google.go`. It was
superseded by `connector-google-calendar/` (Python, broader capability
surface) and removed; see git history for the legacy implementation.
