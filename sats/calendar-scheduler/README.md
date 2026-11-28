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

## Use it

Copy the sat into your sat home, then save a token, start it and connect
Claude Code. Run the copy from the repository root:

```sh
mkdir -p ~/.config/constellation/sats
cp -r sats/calendar-scheduler ~/.config/constellation/sats/
sat auth calendar-scheduler
sat up calendar-scheduler
sat connect claude-code calendar-scheduler
```

If you set `CONSTELLATION_HOME`, copy into `$CONSTELLATION_HOME/sats/`
instead. To change the sat, run `sat edit calendar-scheduler`. If you edit
`sat.yaml` by hand, run `sat edit calendar-scheduler` afterwards: `sat up`
refuses to start a sat whose `sat.lock` does not match its `sat.yaml`.

## Credentials

A Calendly personal access token. Create one under Integrations & apps > API &
webhooks. A token acts as the user who created it.

`sat auth calendar-scheduler` prompts for the token without echoing it,
checks it against Calendly through the connector and saves it in the sat
home. It saves nothing if the check fails.
