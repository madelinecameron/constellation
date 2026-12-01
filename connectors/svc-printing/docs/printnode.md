# PrintNode Connector Spec

**Provider ID:** `printnode`
**Category:** `CategoryOther`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Cloud-print to physical printers via PrintNode. Operators run the PrintNode desktop client on a workstation; the connector lists those workstations (computers), enumerates attached printers and scales, submits print jobs (PDF or raw printer-language, by URL or base64), checks job status, and cancels in-progress jobs. Partner accounts can additionally enumerate child sub-accounts and act on their behalf via `X-Child-Account-By-Id` / `X-Child-Account-By-Email` headers.

## Provider config

```go
"printnode": {
    ID:          "printnode",
    DisplayName: "PrintNode",
    Description: "Print remotely via PrintNode-connected computers and printers",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", DocURL: "https://app.printnode.com/account/api-keys"},
    },
},
```

## Auth setup (operator notes)

No platform setup required. Each operator:

1. Sign in at https://app.printnode.com and generate an API key under Account → API Keys.
2. Install the PrintNode desktop client on each workstation that hosts a printer; sign in with the same account.
3. Paste the API key into the Connect modal.

Auth is HTTP Basic — `Authorization: Basic <base64(api_key:)>` — API key as username, empty password. The shared `HTTPClient.auth=(key, "")` wires it.

## Capabilities

Base URL: `https://api.printnode.com`. Every capability accepts optional `child_account_id` / `child_account_email` params; the adapter promotes them to `X-Child-Account-By-Id` / `X-Child-Account-By-Email` headers, letting a parent account act on a sub-account's printers.

Only `list_computers`, `list_printers`, `get_printer`, `list_print_jobs`, `get_print_job`, `create_print_job`, `cancel_print_job`, `list_scales` and `get_account` declare those params. Every other capability takes the child account from the credential only (`child_account_id` / `child_account_email` / `child_account_creator_ref`) and ignores child account params, so a connector that picks a child per call cannot use them on that child.

### `printnode.list_computers`
- **HTTP:** `GET /computers`
- **Schema:** `{limit, dir, after}`. Source for `computer_id` resolver.

### `printnode.get_computer`
- **HTTP:** `GET /computers/{computer_id}`

### `printnode.delete_computer` (destructive)
- **HTTP:** `DELETE /computers/{computer_id}`. Removes the computer and its printers; returns the deleted IDs.

### `printnode.list_printers`
- **HTTP:** `GET /printers` (or `/computers/{computer_id}/printers`)
- **Schema:** `{computer_id, child_account_*}` — source for `printer_id` resolver.

### `printnode.get_printer`
- **HTTP:** `GET /printers/{printer_id}`

### `printnode.list_print_jobs`
- **HTTP:** `GET /printjobs` (or `/printers/{printer_id}/printjobs`)
- **Schema:** `{printer_id, limit (1-500, default 100), dir: enum[asc, desc], after}` — pagination via `after` (job id cursor).

### `printnode.list_print_job_states`
- **HTTP:** `GET /printjobs/states` (or `/printjobs/{job_id}/states`)
- **Schema:** `{job_id, limit, dir, after}`. Returns one array of state objects per job. Stable states: `new`, `sent_to_client`, `done`, `error`, `expired`.

### `printnode.get_print_job`
- **HTTP:** `GET /printjobs/{job_id}`

### `printnode.create_print_job`
- **HTTP:** `POST /printjobs`
- **Schema:** `{printer_id*, title*, content_type*: enum[pdf_uri, pdf_base64, raw_uri, raw_base64], content*, source default 'constellation', qty, expire_after (seconds), options, idempotency_key, content_authentication: {type: enum[BasicAuth, DigestAuth], user, password}}`
- **Idempotency:** every call sends `X-Idempotency-Key`. The caller's `idempotency_key` is used when given, otherwise a UUID is generated so HTTP retries cannot print twice. PrintNode answers a reused key (within 24 hours) with 409. That also happens when `HTTPClient` retries after a 5xx or timeout and the first attempt was in fact accepted. The adapter returns a 409 as success with `already_submitted: true` and `job_id: null`: the job is already queued, so do not resubmit it; find it with `list_print_jobs`. The key used is returned as `idempotency_key`.
- **`content_authentication`** is sent as the job's `authentication` object and dropped from the echoed `request`.
- **Note:** Every job is metered and billed against the account. `content_type` selects PDF vs printer-raw language; `_uri` fetches the body, `_base64` carries it inline.

### `printnode.cancel_print_job`
- **HTTP:** `DELETE /printjobs/{job_id}`

### `printnode.cancel_printer_jobs` (destructive)
- **HTTP:** `DELETE /printers/{printer_id}/printjobs`. Cancels every job on that printer not yet delivered to the client; returns the cancelled IDs.

### `printnode.list_scales`
- **HTTP:** `GET /scales` (or `/computer/{computer_id}/scales`)
- **Schema:** `{computer_id, device_name}`. `device_name` (needs `computer_id`) calls `/computer/{computer_id}/scales/{device_name}`.
- USB scale readings from PrintNode-client workstations.

### `printnode.get_scale`
- **HTTP:** `GET /computer/{computer_id}/scale/{device_name}/{device_number}`
- Latest reading for one scale. 404 (`NOT_FOUND`) when the scale sent nothing in the last 45 seconds. `device_name` is URL-encoded.

### `printnode.list_webhooks`
- **HTTP:** `GET /webhooks`. Source for `webhook_id` resolver. The `secret` field is scrubbed.

### `printnode.create_webhook` (destructive)
- **HTTP:** `POST /webhook`
- **Schema:** `{url*, secret*, messages*: array of enum[*, computer state, print job state]}`. `*` cannot be combined with other values. PrintNode allows 5 webhooks per account. Returns the webhook list, secrets scrubbed.

### `printnode.update_webhook` (destructive)
- **HTTP:** `PATCH /webhook/{webhook_id}`
- **Schema:** `{webhook_id*, url, secret, messages}`. At least one change is required.

### `printnode.delete_webhook` (destructive)
- **HTTP:** `DELETE /webhook/{webhook_id}`

### `printnode.get_latest_client_download`
- **HTTP:** `GET /download/client/{os}`, `os` enum `osx` / `windows`.

### `printnode.list_client_downloads`
- **HTTP:** `GET /download/clients` (or `/download/clients/{download_id}`). Source for `download_id` resolver.

### `printnode.set_client_download_enabled` (destructive)
- **HTTP:** `PATCH /download/clients/{download_id}` with `{"enabled": bool}`. Returns the affected IDs.

### `printnode.get_account`
- **HTTP:** `GET /whoami` — credits, plan, identity. `ApiKeys` is scrubbed from the response.

### `printnode.list_child_accounts`
- **HTTP:** `GET /accounts` — source for `child_account_id` resolver.

Account management below needs an Integrator account. `ApiKeys` is scrubbed from every account response.

### `printnode.list_controllable_accounts`
- **HTTP:** `GET /account/controllable`. PrintNode does not document the response shape; the adapter returns it as a list under `accounts`, `ApiKeys` scrubbed.

### `printnode.create_child_account` (destructive)
- **HTTP:** `POST /account`
- **Schema:** `{email*, password* (8+ bytes), creator_ref, firstname, lastname, tags}`. `firstname` / `lastname` are deprecated by PrintNode and default to `-`. The connector does not request API keys for the new account.

### `printnode.update_child_account` (destructive, child credential)
- **HTTP:** `PATCH /account`
- **Schema:** `{email, password, creator_ref, firstname, lastname}`; at least one.

### `printnode.delete_child_account` (destructive, child credential)
- **HTTP:** `DELETE /account`

### `printnode.get_child_account_state` (child credential)
- **HTTP:** `GET /account/state` — `"active"` or `"suspended"`.

### `printnode.set_child_account_state` (destructive, child credential)
- **HTTP:** `PUT /account/state` with body `"active"` or `"suspended"`.

### `printnode.delete_api_key` (destructive, child credential)
- **HTTP:** `DELETE /account/apikey/{description}`. PrintNode only exposes child account API keys here; a parent account's own keys are managed in the web app.

"Child credential" capabilities act on the child account set in the credential (`child_account_id` / `child_account_email` / `child_account_creator_ref`) and refuse to run without one, so they can never act on the parent account itself.

### `printnode.get_account_tag` / `printnode.set_account_tag` (destructive) / `printnode.delete_account_tag` (destructive)
- **HTTP:** `GET` / `POST` / `DELETE /account/tag/{name}`. Name: 1-64 of `A-Z a-z 0-9 . - _`. Value: at most 1024 bytes, sent as a JSON string.

## Scope options

API-key shape, no OAuth scopes. Permissioning lever is capability-level deny — `create_print_job` and `cancel_print_job` are the metered/destructive ones operators typically restrict.

## Verify method

**Probe:** `printnode.get_account` (`GET https://api.printnode.com/whoami`). One request, no fallback. Returns account identity, credit balance, and plan.

**Credentials exercised:** the stored API key via HTTP Basic Auth with the key as the username and an empty password (NOT a Bearer scheme — PrintNode uses Basic).

**Status mapping:**
- 200 → `verified=true` (response carries the credit balance — cache it for the platform UI to surface "x prints remaining" warnings).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (account suspended).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **HTTP Basic auth with empty password.** The API key is the username. Easy to misconfigure as Bearer; the shared `HTTPClient.auth` tuple takes care of it.
- **Job metering is per call.** Every `create_print_job` decrements account credits. Surface this in the Connect modal help-text alongside `app.printnode.com/account/billing`.
- **`content_type` choice matters.** `pdf_uri` is the safest agent path: PrintNode fetches the PDF and rasterizes server-side. `raw_*` is for thermal/label printers and requires the agent to emit ZPL/ESC-POS/etc. — high foot-gun for general agents.
- **`printer_id` is integer-coerced** when numeric (PrintNode wants `printerId: int`); the adapter coerces.
- **Child-account headers.** Precedence is `X-Child-Account-By-Id`, then `X-Child-Account-By-Email`, then `X-Child-Account-By-CreatorRef`. The creator-ref form is credential-only (`child_account_creator_ref`); it is never read from params. Per-call (param) or per-credential (operator binds a connector to one child). Useful for MSPs reselling print.
- **List endpoints return bare arrays**, not `{results: [...]}`. The adapter normalizes.
- **Paging.** `list_computers`, `list_printers`, `list_print_jobs` and `list_print_job_states` take `limit` (1-500, default 100), `dir` (`asc`/`desc`, default `desc`) and `after` (ID cursor).
- **`/computer/{id}/scales`** is singular (`/computer`, not `/computers`) — PrintNode's API inconsistency; the adapter handles it.
- **Job status lives on the job object.** Status values: `queued`, `in_progress`, `printing`, `done`, `error`, `expired`, `canceled`. Use `list_print_job_states` for history, or a webhook on `print job state` for push delivery.

