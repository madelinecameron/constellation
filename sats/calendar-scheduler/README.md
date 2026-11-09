# calendar-scheduler

Looks up a Calendly user's event types and booked meetings and hands out
single-use booking links, using
[`connector-calendly`](../../connectors/svc-scheduling/connector-calendly).

Calendly authenticates with a personal access token, so the sat needs no OAuth
client or refresh flow. The other calendar connectors either need OAuth
(Google Calendar, Outlook Calendar) or an Apple ID app-specific password that
opens every iCloud calendar over CalDAV on per-account hosts.

## What it can do

| Tool | Effect | Pins |
| --- | --- | --- |
| `calendly.get_current_user` | read | |
| `calendly.list_event_types` | read | `user` required, `organization` forbidden |
| `calendly.get_event_type` | read | |
| `calendly.list_scheduled_events` | read | `user` required, `organization` and `group` forbidden |
| `calendly.get_scheduled_event` | read | |
| `calendly.list_event_invitees` | read | |
| `calendly.create_single_use_scheduling_link` | write | `owner` must be an `https://api.calendly.com/event_types/...` URI; `max_event_count` only 1 |

Start with `calendly.get_current_user` to get the user URI the list tools need.

The `user` pin only requires a user URI, not the token owner's. A token from
an organization owner or admin can list any member's event types and meetings
by passing that member's URI, and the `get_` tools and
`calendly.list_event_invitees` accept any event the token can see. For an
admin token, pin `user` to the token owner's URI with `eq`.

To limit which event types the sat can hand out links for, replace the `owner`
pin with an `in` list of event type URIs.

## What it can't do

- Cancel meetings. `calendly.cancel_event` emails every invitee.
- Create, list or delete webhook subscriptions.
- List organization members, or list event types and meetings for a whole
  organization or group in one call.

## Credentials

A Calendly personal access token. Create one under Integrations & apps > API &
webhooks. A token acts as the user who created it.

After `make image-calendar-scheduler`, run from the repository root:

```sh
mkdir -p deploy/compose/secrets
sat auth sats/calendar-scheduler --image constellation/sat-calendar-scheduler:dev \
  --out deploy/compose/secrets/calendar-scheduler.json
```

`sat auth` prompts for the token without echoing it, checks it against Calendly
through the connector in the image, and writes the credentials file with mode
0600. It writes nothing if the check fails.

## Lock

`sat.lock` pins `sat.yaml` and the input schema of each capability, and
`make image-calendar-scheduler` copies it into the image. After changing `sat.yaml`, run
from the repository root:

```sh
sat lock sats/calendar-scheduler --image constellation/sat-calendar-scheduler:dev
make image-calendar-scheduler
```

The sat refuses to start if its lock does not match `sat.yaml` or the
connector.
