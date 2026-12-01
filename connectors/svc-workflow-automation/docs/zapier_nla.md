# Zapier NLA Connector Spec

**Provider ID:** `zapier_nla`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`

> **Status:** Upstream shut down. Do not enable this connector. As of 2026-10-28 every Zapier NLA endpoint returns `301` to `https://mcp.zapier.com/`, the successor Zapier MCP server. The provider entry has been removed from `providers.go`. The microservice remains in `svc-workflow-automation/connector-zapier-nla/` and every capability now fails with a non-retryable `UPSTREAM_ERROR`.

## Summary

Zapier's Natural Language Actions API as a Constellation connector. The user pre-exposes specific Zapier actions (Gmail "send email", Slack "post message", etc.) at https://nla.zapier.com/dev/actions/ and the connector lists those exposed actions, executes them with a natural-language `instructions` string (Zapier's own LLM fills the per-action params), and previews / inspects execution logs. Effectively this is a meta-connector — a single Zapier integration unlocks every Zapier-supported app the user opts in. The trade-off is loss of fine-grained per-call control: scopes, schemas, and rate limits live entirely on Zapier's side.

> **Auth-flow note:** Although Zapier NLA does support an OAuth flow for multi-user platforms, this connector ships as `FlowAPIKey` per the current `providers.go` entry and the adapter's `X-API-Key` header. The OAuth path is captured under Open Questions.

## Provider config

```go
"zapier_nla": {
    ID:          "zapier_nla",
    DisplayName: "Zapier NLA",
    Description: "Run Zapier Natural Language Actions exposed by your account",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:   "api_key",
            DocURL: "https://nla.zapier.com/credentials/",
        },
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign in at https://nla.zapier.com/.
2. Visit https://nla.zapier.com/dev/actions/ and **expose** the specific actions the agent should be allowed to invoke (per-app, per-action; each exposed action becomes one `action_id`). This is the actual permissioning surface — anything not exposed is unreachable by the API key.
3. Grab the key from https://nla.zapier.com/credentials/.
4. Paste the key into the Connect modal.

The adapter sends the key as `X-API-Key: <key>` against `https://nla.zapier.com/api/v1`. No format validation regex is currently set in `providers.go` — Zapier NLA keys are opaque strings without a stable prefix.

## Capabilities

API base: `https://nla.zapier.com/api/v1`. Auth: `X-API-Key: <key>`.

| Capability | HTTP | Required scope | Notes |
|---|---|---|---|
| `zapier_nla.list_actions` | `GET /exposed/` | (none) | Lists the actions the user has explicitly exposed. Returns `{actions: [{id, description, params}], next_cursor}`. The `params` blob is informational — agents call actions via natural language, not by filling params directly. |
| `zapier_nla.execute_action` | `POST /exposed/{action_id}/execute/` | (none) | "Guess" mode — Zapier's LLM fills the action's parameters from the `instructions` string. Returns `{action_id, status, result, action_used, input_params, review_url}`. |
| `zapier_nla.preview_action` | `POST /exposed/{action_id}/execute/` body `{preview_only: true}` | (none) | Same endpoint with `preview_only: true`. Returns what *would* run without executing. Use for human-in-the-loop confirm flows. |
| `zapier_nla.get_execution_log` | `GET /execution-log/{execution_log_id}/` | (none) | Fetch a previously run execution's record. |

`action_id` on execute / preview is a plain string with no `x-enum-from` binding to `zapier_nla.list_actions`. That will not change, because the connector is frozen (see Status).

## Scope options (OAuth only)

N/A — `FlowAPIKey`. The connector exposes empty `scope_options` for every capability because Zapier NLA's permissioning model is "what's exposed at nla.zapier.com/dev/actions/" — there is no per-capability scope to negotiate. The risk surface is determined entirely by which actions the user pre-exposed in the Zapier dashboard, plus whether the operator allows `execute_action` vs locking the agent to `preview_action` only.

Recommended operator pattern: deny `zapier_nla.execute_action` by default; allow `preview_action` + `list_actions` + `get_execution_log` for inspection; promote `execute_action` per-action via the agent permissioning layer once the operator has audited which `action_id`s the user exposed.

## Verify method

**Probe:** `zapier_nla.list_actions` (`GET https://nla.zapier.com/api/v1/exposed/`) with no params, run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the stored API key in the `X-API-Key` header (NOT `Authorization: Bearer`, Zapier NLA uses a custom header scheme).

**Status mapping:**
- 3xx (the live behaviour since 2026-10-28: `301` to `https://mcp.zapier.com/`) gives `UPSTREAM_ERROR` with the message "Zapier NLA API shut down (upstream 301 to https://mcp.zapier.com/); use Zapier MCP instead". The adapter sends requests with `allow_redirects=False`, so the API key is never forwarded to `mcp.zapier.com`.
- 200 gives `verified=true`.
- 401 / 403 give `INVALID_TOKEN`.
- 429 gives `RATE_LIMITED`.
- 5xx gives `UPSTREAM_ERROR`.

Against the live service verify always fails with the 3xx error above.

## Provider notes

- **The upstream API is shut down.** Zapier deprecated NLA in favour of the Zapier MCP server (https://mcp.zapier.com/). As of 2026-10-28 every path on `nla.zapier.com` and on the AI Actions successor host `actions.zapier.com` (including `/api/v1/exposed/`, `/api/v1/check/` and `/api/v1/openapi.json`) returns `301` to `https://mcp.zapier.com/`, so all four capabilities fail against the live service. The adapter does not follow redirects: each call makes one request, gets the `301`, and returns a non-retryable `UPSTREAM_ERROR` naming the redirect target. Following the redirect would re-send `X-API-Key` to `mcp.zapier.com`, turn `POST /execute/` into a `GET`, and end on an HTML login page. No further capabilities are added here; Zapier MCP uses a different protocol and belongs in a separate connector.
- **Pre-exposure is the permissioning model.** Unlike most connectors where the API key grants broad access and the operator narrows it, here the user must *pre-narrow* on Zapier's side. The connector's `list_actions` reflects whatever the user exposed; the operator's permissioning layer further narrows that list.
- **"Guess" vs "manual" execution.** The adapter only supports guess mode (LLM-fills-params). The NLA API also supported `params` overrides for manual mode. That was never added and will not be, since the API is shut down.
- **`preview_only` is a true preview.** Zapier returns the resolved `input_params` and a `review_url` without performing the underlying action. Good cheap dry-run.
- **No rate-limit documentation.** Zapier NLA has no public rate limits; in practice the per-action upstream app's limits dominate (Gmail's send quota, Slack's chat.postMessage tier, etc.). Adapter should treat 429 from `/execute/` as `ErrRateLimited` and surface `Retry-After` when present.
- **`next_cursor` is best-effort.** The `/exposed/` endpoint is documented as unpaginated (bounded by the user's manual selections), but the adapter passes `page_size`/`cursor` through and surfaces `next_cursor` if the response contains it. Don't rely on it.
- **Execution logs.** Zapier retains execution logs for 30 days; `get_execution_log` will 404 after that. Surface as `ErrNotFound`.
- **Per-action upstream credentials.** Each exposed action carries its own pre-bound credential (the user's Gmail account, Slack workspace, etc.) — none of which the connector sees. This is what makes NLA a "meta-connector": one Constellation integration, N upstream services.
- **Cost model.** Zapier counts each successful execution as one "task" against the user's Zapier plan quota (the free Zapier plan caps at 100 tasks/month). Surface as a setup-time warning; the connector cannot see remaining quota.

## Open questions

- **MCP migration.** Zapier MCP (https://mcp.zapier.com/) needs its own `zapier_mcp` connector. It uses a different protocol and auth, so it does not belong here. This connector is frozen at its four capabilities.
- **Closed.** Manual-mode `params`, the `action_id` resolver binding, a `zapier_nla.list_execution_logs` capability and the OAuth path will not ship. They all need the NLA API, which is shut down.
