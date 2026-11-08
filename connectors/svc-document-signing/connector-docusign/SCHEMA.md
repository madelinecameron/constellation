# DocuSign Connector — Target Schema Spec

Target `parameter_schema` for every DocuSign eSignature capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/docusign.md`](../docs/agent-permissioning/docusign.md)
- Provider docs:
  - <https://developers.docusign.com/docs/esign-rest-api/reference/>
  - <https://developers.docusign.com/platform/auth/>

## Design decisions (settled)

1. **`account_id` is a required parameter on every capability.** DocuSign's REST
   surface is account-scoped (URL path segment `/accounts/{account_id}/...`).
   A user may belong to multiple accounts; the connector cannot assume one. This
   is the connector-wide permissioning root — allowlist `account_id` to pin.
2. **`template_id` resolver-binds to `docusign.list_templates`** with
   `x-enum-depends-on: [account_id]` and `x-enum-from-args: {account_id: $param:account_id}`.
   Per-account enum.
3. **`envelope_id` is runtime opaque.** No resolver binding — envelopes are
   created/discovered at runtime.
4. **Per-user `base_uri` lives on the credential record, not parameters.** It is
   retrieved from DocuSign's userinfo endpoint at OAuth time and stored alongside
   the access token. The connector falls back to the demo environment
   (`https://demo.docusign.net`) when absent.
5. **`create_envelope.status`** is enum-constrained to `["created", "sent"]`.
   `status="sent"` is functionally equivalent to authorizing an outbound signing
   request and is gated separately in operator docs.
6. **`create_envelope.template_roles` / `recipients` / `documents`** stay
   free-form arrays/objects. Their shape is well-documented by DocuSign but
   varies per template/use case; schema cannot encode the union meaningfully.
7. **`download_document.document_id`** defaults to `"combined"` (the standard
   DocuSign sentinel for the full envelope PDF + certificate of completion).

## Shared property builders

```python
def _account_id_prop():
    return {
        "type": "string",
        "description": (
            "DocuSign API account ID (a.k.a. api_account_id). Connector-wide "
            "permissioning root — pin via allowlist."
        ),
    }


def _envelope_id_prop():
    return {
        "type": "string",
        "description": (
            "DocuSign envelope ID. Runtime opaque — provided by the agent "
            "from a prior list_envelopes / create_envelope call."
        ),
    }


def _template_id_prop():
    return {
        "type": "string",
        "description": "DocuSign template ID",
        "x-enum-from": "docusign.list_templates",
        "x-enum-from-args": {"account_id": "$param:account_id"},
        "x-enum-value-path": "$.templates[*].template_id",
        "x-enum-label-path": "$.templates[*].name",
        "x-enum-depends-on": ["account_id"],
    }
```

## Per-capability target schemas

### `docusign.list_envelopes`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "status": {
            "type": "string",
            "enum": [
                "created",
                "sent",
                "delivered",
                "signed",
                "completed",
                "declined",
                "voided",
                "any",
            ],
        },
        "from_date": {"type": "string"},
        "to_date": {"type": "string"},
        "folder_ids": {"type": "string"},
        "count": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "start_position": {"type": "integer", "minimum": 0},
    },
    "required": ["account_id"],
}
```

---

### `docusign.get_envelope`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "envelope_id": _envelope_id_prop(),
    },
    "required": ["account_id", "envelope_id"],
}
```

---

### `docusign.create_envelope`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "template_id": _template_id_prop(),
        "template_roles": {"type": "array", "items": {"type": "object"}},
        "documents": {"type": "array", "items": {"type": "object"}},
        "recipients": {"type": "object"},
        "email_subject": {"type": "string", "default": "Please sign"},
        "email_blurb": {"type": "string"},
        "status": {
            "type": "string",
            "enum": ["created", "sent"],
            "default": "created",
        },
    },
    "required": ["account_id"],
}
```

---

### `docusign.send_envelope`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "envelope_id": _envelope_id_prop(),
    },
    "required": ["account_id", "envelope_id"],
}
```

---

### `docusign.void_envelope`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "envelope_id": _envelope_id_prop(),
        "voided_reason": {"type": "string"},
    },
    "required": ["account_id", "envelope_id", "voided_reason"],
}
```

---

### `docusign.list_recipients`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "envelope_id": _envelope_id_prop(),
        "include_tabs": {"type": "boolean", "default": False},
    },
    "required": ["account_id", "envelope_id"],
}
```

---

### `docusign.list_templates`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "search_text": {"type": "string"},
        "folder_ids": {"type": "string"},
        "count": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "start_position": {"type": "integer", "minimum": 0},
    },
    "required": ["account_id"],
}
```

---

### `docusign.get_template`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "template_id": _template_id_prop(),
    },
    "required": ["account_id", "template_id"],
}
```

---

### `docusign.download_document`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "envelope_id": _envelope_id_prop(),
        "document_id": {"type": "string", "default": "combined"},
    },
    "required": ["account_id", "envelope_id"],
}
```

---

### `docusign.get_envelope_status`

```python
{
    "type": "object",
    "properties": {
        "account_id": _account_id_prop(),
        "envelope_id": _envelope_id_prop(),
    },
    "required": ["account_id", "envelope_id"],
}
```

## Authentication notes

- **OAuth 2.0 Authorization Code Grant** (default): 8-hour access tokens, refresh
  tokens provided. The backend handles refresh and re-injects the new token on
  retry when the adapter returns `INVALID_TOKEN`.
- **JWT Grant** (system-to-system): supported by passing a pre-fetched access
  token to the connector. The adapter is auth-mechanism agnostic — it only sees
  `{access_token, base_uri}` in credentials.
- **`base_uri`** is per-user and must be discovered via the DocuSign userinfo
  endpoint (`/oauth/userinfo`) at OAuth time. It is stored on the credential
  record by the backend and forwarded to the adapter in `credentials.base_uri`.
  Falls back to `https://demo.docusign.net` when absent (demo / sandbox use).
- DocuSign demo environment (`account-d.docusign.com` for OAuth,
  `demo.docusign.net` for API) is recommended for smoke tests.

## Extended capabilities

Beyond the ten target schemas above, the connector declares capabilities for
envelope sub-resources, template authoring, the account directory, bulk send,
workflow scheduling, user and account administration, Connect, notary and
diagnostics.
The full list, with HTTP routes and parameters, is in
[`../docs/docusign.md`](../docs/docusign.md#capabilities). They follow the same rules:

- `account_id` is required on every account-scoped capability. The notary,
  request log and service information capabilities call `/current_user`,
  `/diagnostics` or `/service_information` and take no `account_id`. They sit
  outside the `account_id` permissioning root: request logs cover calls made
  against every account the user belongs to, so an `account_id` allowlist does
  not limit them. Grant them separately from envelope access.
- ID parameters bind to their list capability with `x-enum-from`, for example
  `document_id` to `docusign.list_documents`, `user_id` to `docusign.list_users`
  and `bulk_send_list_id` to `docusign.list_bulk_send_lists`.
- Tab, recipient, custom field and document payloads stay free-form objects in
  DocuSign's camelCase shape, like `create_envelope.documents`.
- Every capability that creates, changes, deletes or sends is `destructive: True`.
  Embedded view URLs that open an editing or sending UI (sender, correct, edit,
  console, template edit and identity manual review views) are destructive,
  because whoever holds the URL can send, correct or void envelopes in the
  browser. Recipient preview and shared views, and `test_bulk_send_list`, are not.
- `get_user` and `get_user_profile` drop `password`, `activationAccessCode` and
  `forgottenPasswordInfo` from the response.
- `create_users` drops `apiPassword`; eNote settings drop `apiKey` and
  `password`; Connect configurations drop `password`, `salesforceAuthcode`
  and the OAuth `clientSecret`; Connect HMAC key values are dropped; request
  logs and Connect debug logs have `Authorization`, `X-DocuSign-Authentication`
  and `X-DocuSign-Signature-*` header values redacted, and secret JSON or XML
  fields in logged bodies (passwords, client secrets, API and HMAC keys,
  tokens, view URLs) masked.

