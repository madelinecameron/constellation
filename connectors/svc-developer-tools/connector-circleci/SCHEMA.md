# CircleCI Connector — Target Schema Spec

Target `parameter_schema` for every CircleCI capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`clawband/specs/connectors/circleci.md`](../../clawband/specs/connectors/circleci.md)
- Response scrubbing: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Platform-level changes: [`clawband/specs/connectors/_platform-changes.md`](../../clawband/specs/connectors/_platform-changes.md)
- Provider docs: <https://circleci.com/docs/api/v2/>

## Design decisions (settled)

1. **Auth shape:** `{"personal_api_token": "<token>"}`. Sent as
   `Circle-Token: <token>` — CircleCI uses its own header, not
   `Authorization`. CircleCI SaaS only (v1); self-hosted (CircleCI
   Server) needs an additional `base_url` field deferred to v2.
2. **`project_slug` resolver-binds to `circleci.list_projects`**
   with `x-enum-value-path: $.projects[*].slug` and
   `x-enum-label-path: $.projects[*].name`. Slugs are the canonical
   `<vcs>/<org>/<repo>` form (`gh/acme/api`).
3. **`pipeline_id`, `workflow_id`, `approval_request_id` are runtime.**
   Surfaced by list capabilities; no resolver binding.
4. **`get_pipeline` accepts either id or (slug + number).** Schema uses
   `oneOf`; the adapter raises `BAD_REQUEST` if neither is supplied.
5. **Destructive ops require `confirm: true`.** The platform validates
   the JSON Schema type but does **not** enforce `confirm == true`. The
   adapter performs a strict identity check (`is not True`) to reject
   string `"true"`, `1`, missing, and `false`.
   - `circleci.cancel_workflow`
   - `circleci.cancel_job`
   - `circleci.trigger_pipeline` and `circleci.rerun_workflow` are
     intentionally **not** marked destructive — they consume credits but
     don't destroy state. Operators who want a confirm wall can add it
     via policy.
6. **Pagination is token-based.** CircleCI's API uses a hyphenated
   `page-token` query param. The adapter exposes the friendlier
   `page_token` on inputs and surfaces `next_page_token` on outputs.
7. **`list_followed_projects` returns organizations.** CircleCI's
   `/me/collaborations` returns orgs, so each row's `slug` is the
   `<vcs>/<org>` prefix. It stays the source for `org_slug` and `org_id`.
   `list_projects` (API v1.1 `/projects`) returns full project slugs and
   is the source for `project_slug`. GitHub App projects
   (`circleci/<org-id>/<project-id>`) are not in that list; type their
   slug by hand.

## Response scrubbing

| Capability | Scrub | Why |
|---|---|---|
| `circleci.list_project_env_vars` | drop `value` per item | CircleCI masks env-var values to the last four characters (`xxxxXYZ9`). Those tail chars can still confirm a guess about a credential value (`STRIPE_LIVE_KEY` ending in `1a2b` etc.). The variable *name* is the actionable signal — "does FOO_API_KEY exist?" — not the masked tail. Drop. |

All other capabilities return resource metadata (pipeline state, job
names, test results, artifact URLs). CircleCI does not echo the caller's
`Circle-Token` in any documented response shape; the canonical
Toggl-style `/me` scrub does not apply to `circleci.get_me`.

## Per-capability target schemas

### `circleci.get_me`

```python
{"type": "object", "properties": {}}
```

### `circleci.list_followed_projects`

```python
{"type": "object", "properties": {}}
```

Source for `org_slug` and `org_id`.

### `circleci.get_project` / `circleci.list_project_env_vars`

```python
{
    "type": "object",
    "properties": {"project_slug": _project_slug_prop()},
    "required": ["project_slug"],
}
```

### `circleci.list_pipelines`

```python
{
    "type": "object",
    "properties": {
        "project_slug": _project_slug_prop(),
        "branch": {"type": "string"},
        "page_token": {"type": "string"},
    },
    "required": ["project_slug"],
}
```

### `circleci.get_pipeline`

`oneOf` over `{pipeline_id}` and `{project_slug, pipeline_number}`.
Adapter raises `BAD_REQUEST` if neither group is supplied.

### `circleci.list_pipeline_workflows` / `circleci.get_workflow` / `circleci.list_workflow_jobs`

Keyed on `pipeline_id` or `workflow_id` (runtime).

### `circleci.get_job` / `circleci.list_job_artifacts` / `circleci.get_job_tests`

```python
{
    "type": "object",
    "properties": {
        "project_slug": _project_slug_prop(),
        "job_number": {"type": "integer"},
    },
    "required": ["project_slug", "job_number"],
}
```

### `circleci.trigger_pipeline`

Accepts `branch` xor `tag` (adapter enforces mutual exclusion) plus an
optional `parameters` map (string/number/boolean values).

### `circleci.cancel_workflow` / `circleci.cancel_job`

Carry required `confirm` boolean (`enum: [true, false]`). Adapter
rejects anything that isn't literally `True`.

### `circleci.rerun_workflow`

Accepts `from_failed`, `jobs`, `sparse_tree`, `enable_ssh` — all
optional. Schema mirrors the upstream POST body shape.

### `circleci.approve_job`

Required: `workflow_id`, `approval_request_id` (both UUIDs).
`approval_request_id` comes from `list_workflow_jobs` on a held job.

## Validation checklist

- [x] `project_slug` carries `x-enum-from: circleci.list_projects`
      wherever it appears.
- [x] Runtime-only ids (`pipeline_id`, `workflow_id`, `job_number`,
      `approval_request_id`, `event_id`) carry no `x-enum-from`.
- [x] `circleci.cancel_workflow` and `circleci.cancel_job` require
      `confirm: true`; adapter enforces strict `is True`.
- [x] `circleci.list_project_env_vars` drops `value` from each item.
- [x] Pagination translates `page_token` ↔ `page-token`.
- [x] `pytest -x` clean.

## Known follow-ups

1. **Self-hosted CircleCI Server** — add a third `APIKeyField` for
   `base_url` and have the adapter use it instead of
   `https://circleci.com/api/v2`. Deferred to v2 per spec.
2. **GitHub App project picker** — `list_projects` comes from API v1.1,
   which does not list GitHub App projects. CircleCI v2 has no project
   list endpoint.
3. **OIDC token issuance**: CircleCI issues OIDC tokens only inside running
   jobs; the API manages custom claims (covered) but cannot mint tokens.

## Platform gaps relevant to this connector

- **SSRF defense — not landed.** Doesn't apply here: CircleCI is SaaS
  with a fixed hostname. Self-hosted (CircleCI Server) v2 work will need
  to reimplement the n8n-style defense until shared HTTP client lands
  it. See `_platform-changes.md` §4.
- **`confirm` enforcement is per-adapter.** The platform validates
  schema type but not the boolean value. See `_platform-changes.md` §3.

## Capability catalog

Every capability uses the personal API token; none needs a scope.
`D` marks capabilities flagged `destructive`.

### Users and organizations

| Capability | Endpoint | D |
|---|---|---|
| `circleci.get_user` | `GET /user/{id}` | |
| `circleci.get_organization` | `GET /organization/{org}` | |
| `circleci.create_organization` | `POST /organization` | D |
| `circleci.delete_organization` | `DELETE /organization/{org}` | D |
| `circleci.list_url_orb_allow_list` | `GET /organization/{org}/url-orb-allow-list` | |
| `circleci.create_url_orb_allow_list_entry` | `POST /organization/{org}/url-orb-allow-list` | D |
| `circleci.delete_url_orb_allow_list_entry` | `DELETE /organization/{org}/url-orb-allow-list/{id}` | D |

`org_slug` accepts `gh/acme` style slugs or an org UUID.

### Projects

| Capability | Endpoint | D |
|---|---|---|
| `circleci.create_project` | `POST /organization/{org}/project` | D |
| `circleci.delete_project` | `DELETE /project/{slug}` | D |
| `circleci.get_project_settings` | `GET /project/{slug}/settings` | |
| `circleci.update_project_settings` | `PATCH /project/{slug}/settings` | D |
| `circleci.get_project_env_var` | `GET /project/{slug}/envvar/{name}` (drops `value`) | |
| `circleci.list_checkout_keys` | `GET /project/{slug}/checkout-key` | |
| `circleci.get_checkout_key` | `GET /project/{slug}/checkout-key/{fingerprint}` | |
| `circleci.create_checkout_key` | `POST /project/{slug}/checkout-key` | D |
| `circleci.delete_checkout_key` | `DELETE /project/{slug}/checkout-key/{fingerprint}` | D |

Checkout key responses carry only the public key; CircleCI never returns the
private half.

### Pipelines, jobs, schedules and webhooks

| Capability | Endpoint | D |
|---|---|---|
| `circleci.list_org_pipelines` | `GET /pipeline` | |
| `circleci.list_my_pipelines` | `GET /project/{slug}/pipeline/mine` | |
| `circleci.get_pipeline_config` | `GET /pipeline/{id}/config` | |
| `circleci.get_pipeline_values` | `GET /pipeline/{id}/values` | |
| `circleci.run_pipeline` | `POST /project/{slug}/pipeline/run` | D |
| `circleci.get_job_by_id` | `GET /jobs/{id}` | |
| `circleci.cancel_job_by_id` | `POST /jobs/{id}/cancel` | D |
| `circleci.update_schedule` | `PATCH /schedule/{id}` | D |
| `circleci.get_webhook` | `GET /webhook/{id}` (drops signing secret) | |
| `circleci.update_webhook` | `PUT /webhook/{id}` (drops signing secret) | D |

`run_pipeline` is CircleCI's recommended trigger and the only one that works
for GitHub App and GitLab projects. `config` and `checkout` each take a
`branch` or a `tag`, not both. `list_webhooks` and `create_webhook` also take
an optional `is_enabled`. `create_webhook` requires `signing_secret`, as
CircleCI does. `cancel_workflow`, `cancel_job` and `approve_job` are flagged
destructive.

`list_schedules` needs a project and `list_webhooks` needs a project UUID, so
the schedule and webhook get, update and delete capabilities take an optional
`project_slug` or `project_id`. It only feeds the id picker; the request uses
the id alone.

### Contexts

| Capability | Endpoint | D |
|---|---|---|
| `circleci.list_contexts` | `GET /context` | |
| `circleci.get_context` | `GET /context/{id}` | |
| `circleci.create_context` | `POST /context` | D |
| `circleci.delete_context` | `DELETE /context/{id}` | D |
| `circleci.list_context_env_vars` | `GET /context/{id}/environment-variable` | |
| `circleci.set_context_env_var` | `PUT /context/{id}/environment-variable/{name}` (drops `value`) | D |
| `circleci.delete_context_env_var` | `DELETE /context/{id}/environment-variable/{name}` | D |
| `circleci.list_context_restrictions` | `GET /context/{id}/restrictions` | |
| `circleci.create_context_restriction` | `POST /context/{id}/restrictions` | D |
| `circleci.delete_context_restriction` | `DELETE /context/{id}/restrictions/{rid}` | D |

`list_contexts` and `create_context` take exactly one of `owner_id` or
`owner_slug`. CircleCI never returns context env var values; the adapter also
drops `value` from the `set_context_env_var` response in case that changes.

### Insights

| Capability | Endpoint |
|---|---|
| `circleci.get_project_insights_summary` | `GET /insights/pages/{slug}/summary` |
| `circleci.get_job_timeseries` | `GET /insights/time-series/{slug}/workflows/{name}/jobs` |
| `circleci.get_org_insights_summary` | `GET /insights/{org}/summary` (slug only, not the org UUID) |
| `circleci.list_insights_branches` | `GET /insights/{slug}/branches` |
| `circleci.list_flaky_tests` | `GET /insights/{slug}/flaky-tests` |
| `circleci.list_workflow_metrics` | `GET /insights/{slug}/workflows` |
| `circleci.list_workflow_runs` | `GET /insights/{slug}/workflows/{name}` |
| `circleci.list_workflow_job_metrics` | `GET /insights/{slug}/workflows/{name}/jobs` |
| `circleci.get_workflow_summary` | `GET /insights/{slug}/workflows/{name}/summary` |
| `circleci.get_workflow_test_metrics` | `GET /insights/{slug}/workflows/{name}/test-metrics` |

All read-only. `branch` and `all_branches` are mutually exclusive; the adapter
rejects both together. `workflow_name` resolves from `list_workflow_metrics`.

### OIDC custom claims

| Capability | Endpoint | D |
|---|---|---|
| `circleci.get_org_oidc_claims` | `GET /org/{org_id}/oidc-custom-claims` | |
| `circleci.update_org_oidc_claims` | `PATCH /org/{org_id}/oidc-custom-claims` | D |
| `circleci.delete_org_oidc_claims` | `DELETE /org/{org_id}/oidc-custom-claims` | D |
| `circleci.get_project_oidc_claims` | `GET /org/{org_id}/project/{project_id}/oidc-custom-claims` | |
| `circleci.update_project_oidc_claims` | `PATCH /org/{org_id}/project/{project_id}/oidc-custom-claims` | D |
| `circleci.delete_project_oidc_claims` | `DELETE /org/{org_id}/project/{project_id}/oidc-custom-claims` | D |

These change the claims on tokens jobs receive; they never issue a token.

### Config policies

| Capability | Endpoint | D |
|---|---|---|
| `circleci.list_policy_decisions` | `GET /owner/{id}/context/config/decision` | |
| `circleci.get_policy_decision` | `GET /owner/{id}/context/config/decision/{decision_id}` | |
| `circleci.get_policy_decision_bundle` | `GET .../decision/{decision_id}/policy-bundle` | |
| `circleci.make_policy_decision` | `POST /owner/{id}/context/config/decision` | |
| `circleci.get_policy_decision_settings` | `GET .../decision/settings` | |
| `circleci.update_policy_decision_settings` | `PATCH .../decision/settings` | D |
| `circleci.get_policy_bundle` | `GET /owner/{id}/context/config/policy-bundle` | |
| `circleci.create_policy_bundle` | `POST /owner/{id}/context/config/policy-bundle` | D |
| `circleci.get_policy_document` | `GET .../policy-bundle/{name}` | |

`make_policy_decision` only evaluates a config, so it is not destructive.
`create_policy_bundle` replaces the whole bundle; pass `dry: true` to preview.
Policy endpoints need a Scale plan; other plans get a 403.

### Groups, usage exports and OpenTelemetry exporters

| Capability | Endpoint | D |
|---|---|---|
| `circleci.list_groups` | `GET /organizations/{org_id}/groups` | |
| `circleci.get_group` | `GET /organizations/{org_id}/groups/{id}` | |
| `circleci.create_group` | `POST /organizations/{org_id}/groups` | D |
| `circleci.delete_group` | `DELETE /organizations/{org_id}/groups/{id}` | D |
| `circleci.create_usage_export` | `POST /organizations/{org_id}/usage_export_job` | D |
| `circleci.get_usage_export` | `GET /organizations/{org_id}/usage_export_job/{id}` | |
| `circleci.list_otel_exporters` | `GET /otel/exporters` (drops `headers`) | |
| `circleci.create_otel_exporter` | `POST /otel/exporters` (drops `headers`) | D |
| `circleci.delete_otel_exporter` | `DELETE /otel/exporters/{id}` | D |

`get_usage_export` returns signed download URLs for the CSV files; the
connector does not fetch the files. OTel exporter `headers` usually hold the
telemetry backend's API key, so they are dropped from every response.

### Pipeline definitions and triggers

| Capability | Endpoint | D |
|---|---|---|
| `circleci.list_pipeline_definitions` | `GET /projects/{project_id}/pipeline-definitions` | |
| `circleci.get_pipeline_definition` | `GET .../pipeline-definitions/{id}` | |
| `circleci.create_pipeline_definition` | `POST /projects/{project_id}/pipeline-definitions` | D |
| `circleci.update_pipeline_definition` | `PATCH .../pipeline-definitions/{id}` | D |
| `circleci.delete_pipeline_definition` | `DELETE .../pipeline-definitions/{id}` | D |
| `circleci.list_triggers` | `GET .../pipeline-definitions/{id}/triggers` | |
| `circleci.get_trigger` | `GET /projects/{project_id}/triggers/{id}` | |
| `circleci.create_trigger` | `POST .../pipeline-definitions/{id}/triggers` | D |
| `circleci.update_trigger` | `PATCH /projects/{project_id}/triggers/{id}` | D |
| `circleci.delete_trigger` | `DELETE /projects/{project_id}/triggers/{id}` | D |

Custom webhook trigger URLs embed the trigger secret, so the adapter drops
`event_source.webhook.url` from every trigger response.

### Deploys and rollbacks

| Capability | Endpoint | D |
|---|---|---|
| `circleci.list_deploy_environments` | `GET /deploy/environments` | |
| `circleci.get_deploy_environment` | `GET /deploy/environments/{id}` | |
| `circleci.list_deploy_components` | `GET /deploy/components` | |
| `circleci.get_deploy_component` | `GET /deploy/components/{id}` | |
| `circleci.list_deploy_component_versions` | `GET /deploy/components/{id}/versions` | |
| `circleci.rollback_project` | `POST /projects/{project_id}/rollback` | D |

The deploy list endpoints require a page size; the adapter sends 50 unless
`page_size` is given. CircleCI has no idempotency key for rollbacks.

### API v1.1 (no v2 equivalent)

These call `https://circleci.com/api/v1.1` with the same token, on the same
host as the v2 base URL. v1.1 slugs use `gh` or `bb`; GitHub App projects are
not supported there. If a presigned step log URL has expired,
`get_job_step_output` returns a retryable `UPSTREAM_ERROR`, not
`INVALID_TOKEN`.

| Capability | Endpoint | D |
|---|---|---|
| `circleci.list_projects` | `GET /projects` | |
| `circleci.follow_project` | `POST /project/{slug}/follow` | D |
| `circleci.list_recent_jobs` | `GET /recent-builds` | |
| `circleci.list_project_jobs` | `GET /project/{slug}` or `GET /project/{slug}/tree/{branch}` | |
| `circleci.get_job_steps` | `GET /project/{slug}/{job_number}` | |
| `circleci.get_job_step_output` | `GET /project/{slug}/{job_number}`, then the step's `output_url` | |
| `circleci.list_latest_artifacts` | `GET /project/{slug}/latest/artifacts` | |
| `circleci.create_ssh_key` | `POST /project/{slug}/ssh-key` | D |
| `circleci.delete_ssh_key` | `DELETE /project/{slug}/ssh-key` | D |

Job lists always send `shallow=true` and return a fixed summary per job.
`get_job_steps` and `get_job_step_output` drop each action's `output_url`: it
is a presigned link that reads the log without a token. `get_job_step_output`
fetches that link itself, without the `Circle-Token` header, only over https,
and returns the last `max_chars` characters (default 50000). `create_ssh_key`
never echoes the private key.

### Not covered

| Endpoint | Why |
|---|---|
| `POST /pipeline/continue` | Needs the continuation key that exists only inside a running setup job. |
| API v1.1 endpoints with a v2 equivalent (`/me`, env vars, checkout keys, artifacts, tests, cancel) | v2 covers them. |
| API v1.1 job triggers and retries (`POST /project/{slug}`, `/build`, `/tree/{branch}`, `/{n}/retry`, `/{n}/ssh`) | Deprecated, removed 1 February 2027. Use `trigger_pipeline` and `rerun_workflow`. |
| `POST /api/v1.1/project/{slug}/{n}/ssh-users` | Only applies to SSH reruns, which are deprecated; the request body is undocumented. |
| `POST /user/heroku-key` | Legacy Heroku deploy integration outside the versioned API. |
| Artifact file contents | Binary downloads from the artifact URL; the JSON contract returns the URL only. |
