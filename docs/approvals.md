# Approvals

A capability declared with `requireApproval: true` runs only after the human
at the MCP client approves the call:

```yaml
capabilities:
  - name: github.create_issue
    effect: write
    requireApproval: true
```

## How it works

The runtime checks the call as it checks any other: arguments against the
input schema, the Cedar policy, then the rate limit. A call that fails any
of them is refused and the human is never asked. A call that passes takes
its rate-limit token and is held, and the runtime
sends the client an MCP [elicitation] request: a form that names the tool,
its effect and every argument, with one checkbox, "Run this call".

| The client | The call |
| --- | --- |
| accepts with the box checked | continues to the connector |
| declines, cancels, or accepts without the box checked | fails with `APPROVAL_DECLINED` |
| does not answer within `SAT_APPROVAL_TIMEOUT` (default `5m`) | fails with `APPROVAL_TIMEOUT` |
| answers with an error, or with an answer that does not fit the form (such as `"approve": "true"`) | fails with `APPROVAL_FAILED` |
| does not support form elicitation | fails with `APPROVAL_REQUIRED`; nothing is asked |
| already has `SAT_MAX_PENDING_APPROVALS` (default 4) calls waiting in this session | fails with `TOO_MANY_PENDING_APPROVALS`; nothing is asked |
| cancels the tool call, or closes its session, while it waits | fails with `CANCELED` |

When it stops waiting, the runtime tells the client to withdraw the question.
That notice is best-effort, so a client may keep showing it; an answer given
after the call failed is ignored.

The runtime forwards exactly the arguments it showed. It decodes the
arguments once, checks them, shows them and sends the connector their
re-encoding, all from the same decoded value, so nothing the client sends
after the question can change what runs. A call that is not approved, for
whatever reason, never reaches the connector and gets its rate-limit token
back; a call that is approved already holds one, so it is not then refused
with `RATE_LIMITED`.

### What the human sees

Each argument is one line, `name: value`, with the value as JSON. Strings
are quoted, and control characters and invisible Unicode (such as
right-to-left overrides and zero-width spaces) are escaped as `\uXXXX`, so a
value cannot add lines of its own or hide text. Clients may render the
message as Markdown or HTML, so `<`, `>` and `&` are escaped as `\uXXXX` too,
and the Markdown marks `` ` `` `*` `_` `~` `[` `]` `|` get a backslash: a
value cannot open an HTML comment that hides the arguments after it, or
show link text in place of where the link goes. A client showing plain
text shows those backslashes.

The message is at most 4 KB. Values share that room: short values are shown
whole, and what they leave goes to the long ones. A value that does not fit
shows its start and its end with `… (N bytes not shown) …` between them, so
neither end can be pushed out of sight. If there are so many arguments that
each would get less than about 100 bytes, the last ones (by name) are left
out and the message says how many. Whenever anything is shortened or left
out, the message says so; the call still sends every argument in full. A
human who needs to see a long value in full should decline.

### What is logged

The call's log line gains `approval` (`accept`, `decline`, `cancel`,
`accept_unconfirmed`, `timeout`, `canceled`, `session_closed`, `error`,
`unsupported` or `too_many_pending`) and
`approval_ms`, the time spent waiting. `decision` is `allow` for an approved
call, or `approval_declined`, `approval_timeout`, `approval_failed` or
`approval_required`. Like every call log line it lists argument names, never
values; the approval message is not logged.

## Sessions

Elicitation is a request from the server to the client, which needs an MCP
session to carry the answer back, so `/mcp` keeps sessions: a client sends
`initialize`, gets an `Mcp-Session-Id` header and sends it with every later
request. MCP clients do this on their own. Every request, including the
client's answer, still needs the bearer token and is held to
`SAT_MAX_REQUEST_BYTES`.

At most `SAT_MAX_SESSIONS` (default 64) sessions are open at once; a client
trying to open one more gets HTTP 503 with `Retry-After`. A session with no
request for 30 minutes is closed, and its client must initialize again. A
call waiting for approval keeps its session open. A client that closes its
session (HTTP `DELETE`) stops its calls waiting for approval; they fail with
`CANCELED`.

Sessions are not bound to a client. Anyone with the bearer token who knows a
session's ID can send requests in it, answer its questions or `DELETE` it.
IDs are 128 random bits and never logged, so in practice that takes a
client giving its ID away, but the token, not the session, is what separates
one caller from another. Anyone with the token can also open sessions until
`SAT_MAX_SESSIONS` is reached and keep others out until those sessions are
closed or have been idle for 30 minutes. With `SAT_ALLOW_UNAUTHENTICATED=1` there is no token, so anyone
who can reach the port can do all of this, including filling every session
slot.

Clients speaking the sessionless MCP protocol `2026-07-28` are told the
server does not support it and fall back to `2025-11-25`, which the Go SDK
client does on its own.

## What approval does not protect against

Elicitation is **not a security boundary** against the agent. The runtime
cannot tell whether a human answered: the MCP client answers, and a client
the agent controls, or one configured to accept elicitations automatically,
approves every call. Approval guards against unintended actions when a human
runs the client and reads the question, for example an agent that misread
its task or followed instructions planted in data it read.

Limits that hold whatever the client does belong in the manifest: pins,
leaving the capability out, `limits.ratePerMinute`, and credentials scoped to
what the sat should do. For calls that need a human decision the agent cannot
forge, give the sat to agents only through a client a human operates, or do
not declare the capability.

[elicitation]: https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation
