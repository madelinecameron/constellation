# ngrok Connector Spec

**Provider ID:** `ngrok`
**Category:** `CategoryDevTools`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** 5 / 4 / 4 = 13 (network, ranked.md L77)
**Status:** Spec draft — 2026-05-29

## Summary

Manage ngrok account-level resources: list and inspect running tunnels and endpoints, manage reserved domains and TCP addresses, mint and revoke API keys and auth-tokens (tunnel credentials), inspect agents, and configure edges/endpoint configs. All capabilities target the ngrok API at `https://api.ngrok.com/`. Auth is an API key (`Authorization: Bearer <api_key>`) plus a mandatory `Ngrok-Version: 2` header.

## Provider config

```go
"ngrok": {
    ID:          "ngrok",
    DisplayName: "ngrok",
    Description: "Manage ngrok tunnels, reserved domains, TCP addresses, API keys, and edges",
    Category:    CategoryDevTools,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "api_key",
            Label:    "API key",
            HelpText: "Generate at dashboard.ngrok.com → API → Your authtoken / API keys → 'New API Key'. This is NOT the same as the authtoken used by the ngrok agent (which is for client auth, not the management API).",
            DocURL:   "https://dashboard.ngrok.com/api",
            Secret:   true,
        },
    },
},
```

## Auth setup (operator notes)

1. Sign in at dashboard.ngrok.com → **API** → **New API Key**, name the key, save it.
2. Paste into the Constellation Connect form. The token is sent as `Authorization: Bearer <api_key>` with a required `Ngrok-Version: 2` header on every request.
3. **Important distinction:** ngrok has two kinds of credentials. (a) **API key** — used here, for management. (b) **Authtoken** (also called "tunnel credential") — used by the `ngrok` agent process to register tunnels. The connector lets you manage authtokens via the API, but the API itself is authenticated with an API key.

## Capabilities

### `ngrok.list_tunnels`
- **Description:** Active tunnels (running ngrok agents currently connected).
- **HTTP:** `GET https://api.ngrok.com/tunnels?limit={limit}&before_id={before_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
      "before_id": {"type": "string", "description": "Pagination cursor (ID before which to fetch)."}
    }
  }
  ```
- **Returns:** `{ "tunnels": [{"id": "tn_...", "public_url": "https://....ngrok-free.app", "proto": "https|tls|tcp", "region": "...", "started_at": "...", "metadata": "...", "tunnel_session": {...}, "endpoint": {"id": "ep_..."}}], "next_page_uri": "..." }`.

### `ngrok.get_tunnel`
- **Description:** Detail of a single tunnel.
- **HTTP:** `GET https://api.ngrok.com/tunnels/{tunnel_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["tunnel_id"],
    "properties": {
      "tunnel_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_tunnels",
        "x-enum-value-path": "$.tunnels[*].id",
        "x-enum-label-path": "$.tunnels[*].public_url"
      }
    }
  }
  ```
- **Returns:** Single tunnel object.

### `ngrok.stop_tunnel`
- **Description:** Not supported. The ngrok v2 API has no operation that stops a single tunnel (`/tunnels/{id}` is GET only).
- **HTTP:** none. The adapter returns `BAD_REQUEST` without calling ngrok. The capability id is kept so existing grants still resolve.
- **Instead:** use `ngrok.stop_agent` to drop every tunnel of an agent session, or `ngrok.delete_endpoint` for a cloud endpoint.

### `ngrok.list_endpoints`
- **Description:** List endpoints (the configured-but-not-necessarily-running terminations — modern replacement for "tunnels").
- **HTTP:** `GET https://api.ngrok.com/endpoints?limit={limit}&before_id={before_id}`
- **Parameter schema:** Same as `list_tunnels`.
- **Returns:** `{ "endpoints": [{"id": "ep_...", "type": "ephemeral|edge|cloud", "url": "https://...", "proto": "...", "domain": {...}, "tcp_addr": {...}, "created_at": "...", "updated_at": "...", "metadata": "..."}], "next_page_uri": "..." }`.

### `ngrok.get_endpoint`
- **Description:** Fetch one endpoint.
- **HTTP:** `GET https://api.ngrok.com/endpoints/{endpoint_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["endpoint_id"],
    "properties": {
      "endpoint_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_endpoints",
        "x-enum-value-path": "$.endpoints[*].id",
        "x-enum-label-path": "$.endpoints[*].url"
      }
    }
  }
  ```
- **Returns:** Single endpoint object.

### `ngrok.list_reserved_domains`
- **Description:** List reserved (custom) domains.
- **HTTP:** `GET https://api.ngrok.com/reserved_domains?limit={limit}`
- **Parameter schema:** Same pagination as `list_tunnels`.
- **Returns:** `{ "reserved_domains": [{"id": "rd_...", "domain": "api.example.com", "region": "...", "cname_target": "...", "https_endpoint_configuration": {...}, "http_endpoint_configuration": {...}, "certificate_management_policy": {...}, "certificate": {...}}], "next_page_uri": "..." }`.

### `ngrok.create_reserved_domain`
- **Description:** Reserve a domain. Destructive.
- **HTTP:** `POST https://api.ngrok.com/reserved_domains` body `{"domain": "...", "region": "...", "description": "...", "metadata": "..."}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain"],
    "properties": {
      "domain": {"type": "string", "format": "hostname"},
      "region": {"type": "string", "enum": ["us", "us-cal-1", "eu", "ap", "au", "sa", "jp", "in"]},
      "description": {"type": "string"},
      "metadata": {"type": "string"}
    }
  }
  ```
- **Returns:** Created reserved domain object.

### `ngrok.delete_reserved_domain`
- **Description:** Release a reserved domain.
- **HTTP:** `DELETE https://api.ngrok.com/reserved_domains/{domain_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain_id"],
    "properties": {
      "domain_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_reserved_domains",
        "x-enum-value-path": "$.reserved_domains[*].id",
        "x-enum-label-path": "$.reserved_domains[*].domain"
      }
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `ngrok.list_reserved_addrs`
- **Description:** List reserved TCP addresses.
- **HTTP:** `GET https://api.ngrok.com/reserved_addrs?limit={limit}`
- **Parameter schema:** Same pagination.
- **Returns:** `{ "reserved_addrs": [{"id": "ra_...", "addr": "1.tcp.ngrok.io:12345", "region": "...", "description": "...", "metadata": "..."}], "next_page_uri": "..." }`.

### `ngrok.create_reserved_addr`
- **Description:** Reserve a TCP address. Destructive.
- **HTTP:** `POST https://api.ngrok.com/reserved_addrs` body `{"region": "...", "description": "...", "metadata": "..."}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "region": {"type": "string", "enum": ["us", "us-cal-1", "eu", "ap", "au", "sa", "jp", "in"]},
      "description": {"type": "string"},
      "metadata": {"type": "string"}
    }
  }
  ```
- **Returns:** Created reserved address object.

### `ngrok.delete_reserved_addr`
- **Description:** Release a reserved TCP address.
- **HTTP:** `DELETE https://api.ngrok.com/reserved_addrs/{addr_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["addr_id"],
    "properties": {
      "addr_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_reserved_addrs",
        "x-enum-value-path": "$.reserved_addrs[*].id",
        "x-enum-label-path": "$.reserved_addrs[*].addr"
      }
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `ngrok.list_api_keys`
- **Description:** List API keys in the account.
- **HTTP:** `GET https://api.ngrok.com/api_keys?limit={limit}`
- **Parameter schema:** Same pagination.
- **Returns:** `{ "keys": [{"id": "ak_...", "description": "...", "owner_id": "...", "created_at": "..."}], "next_page_uri": "..." }`.

### `ngrok.create_api_key`
- **Description:** Mint a new API key. Destructive.
- **HTTP:** `POST https://api.ngrok.com/api_keys` body `{"description": "...", "metadata": "..."}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["description"],
    "properties": {
      "description": {"type": "string"},
      "metadata": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ "id": "ak_...", "token": "...", "description": "..." }`. **`token` is shown once.**

### `ngrok.delete_api_key`
- **Description:** Revoke an API key.
- **HTTP:** `DELETE https://api.ngrok.com/api_keys/{key_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["key_id"],
    "properties": {
      "key_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_api_keys",
        "x-enum-value-path": "$.keys[*].id",
        "x-enum-label-path": "$.keys[*].description"
      }
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `ngrok.list_authtokens`
- **Description:** List ngrok agent authtokens ("tunnel credentials").
- **HTTP:** `GET https://api.ngrok.com/credentials?limit={limit}`
- **Parameter schema:** Same pagination.
- **Returns:** `{ "credentials": [{"id": "cr_...", "description": "...", "acl": [...], "owner_id": "...", "created_at": "..."}], "next_page_uri": "..." }`.

### `ngrok.create_authtoken`
- **Description:** Mint an authtoken for the ngrok agent. Destructive.
- **HTTP:** `POST https://api.ngrok.com/credentials` body `{"description": "...", "acl": ["bind:*.ngrok.io", ...], "metadata": "..."}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["description"],
    "properties": {
      "description": {"type": "string"},
      "metadata": {"type": "string"},
      "acl": {"type": "array", "items": {"type": "string", "description": "Bind rules e.g. bind:foo.example.com"}}
    }
  }
  ```
- **Returns:** `{ "id": "cr_...", "token": "...", "description": "..." }`. **`token` is shown once.**

### `ngrok.delete_authtoken`
- **Description:** Revoke an authtoken.
- **HTTP:** `DELETE https://api.ngrok.com/credentials/{cred_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["cred_id"],
    "properties": {
      "cred_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_authtokens",
        "x-enum-value-path": "$.credentials[*].id",
        "x-enum-label-path": "$.credentials[*].description"
      }
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `ngrok.list_agents`
- **Description:** List recent or currently-connected ngrok agent sessions.
- **HTTP:** `GET https://api.ngrok.com/tunnel_sessions?limit={limit}`
- **Parameter schema:** Same pagination.
- **Returns:** `{ "tunnel_sessions": [{"id": "ts_...", "agent_version": "...", "credential": {...}, "ip": "...", "os": "...", "region": "...", "started_at": "..."}], "next_page_uri": "..." }`.

### `ngrok.restart_agent`
- **Description:** Ask an agent to restart (graceful reconnect). Destructive.
- **HTTP:** `POST https://api.ngrok.com/tunnel_sessions/{session_id}/restart`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["session_id"],
    "properties": {
      "session_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_agents",
        "x-enum-value-path": "$.tunnel_sessions[*].id",
        "x-enum-label-path": "$.tunnel_sessions[*].id"
      }
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `ngrok.stop_agent`
- **Description:** Stop an agent session. Destructive.
- **HTTP:** `POST https://api.ngrok.com/tunnel_sessions/{session_id}/stop`
- **Parameter schema:** Same as `restart_agent`.
- **Returns:** `{ "ok": true }`.

### `ngrok.list_edges`
- **Description:** List ngrok edges (HTTPS, TCP, TLS aggregates).
- **HTTP:** `GET https://api.ngrok.com/edges/https?limit={limit}` (and `/edges/tcp`, `/edges/tls`). Adapter parameterizes by `edge_type`.
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "edge_type": {"type": "string", "enum": ["https", "tcp", "tls"], "default": "https"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50}
    }
  }
  ```
- **Returns:** `{ "edges": [{"id": "...", "description": "...", "hostports": [...], "mutual_tls": {...}, "tls_termination": {...}, "routes": [...]}], "next_page_uri": "..." }`.

### `ngrok.get_edge`
- **Description:** Fetch one edge.
- **HTTP:** `GET https://api.ngrok.com/edges/{edge_type}/{edge_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["edge_type", "edge_id"],
    "properties": {
      "edge_type": {"type": "string", "enum": ["https", "tcp", "tls"]},
      "edge_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_edges",
        "x-enum-from-args": {"edge_type": "$param:edge_type"},
        "x-enum-value-path": "$.edges[*].id",
        "x-enum-label-path": "$.edges[*].description",
        "x-enum-depends-on": ["edge_type"]
      }
    }
  }
  ```
- **Returns:** Single edge object.

### `ngrok.list_ip_policies`
- **Description:** List IP allow/deny policies.
- **HTTP:** `GET https://api.ngrok.com/ip_policies?limit={limit}`
- **Parameter schema:** Same pagination.
- **Returns:** `{ "ip_policies": [{"id": "ipp_...", "description": "...", "action": "allow|deny", "metadata": "...", "created_at": "..."}], "next_page_uri": "..." }`.

### `ngrok.list_ip_policy_rules`
- **Description:** List rules within an IP policy.
- **HTTP:** `GET https://api.ngrok.com/ip_policy_rules?limit={limit}`
- **Parameter schema:** Same pagination + `ip_policy_id` filter.
  ```json
  {
    "type": "object",
    "properties": {
      "ip_policy_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_ip_policies",
        "x-enum-value-path": "$.ip_policies[*].id",
        "x-enum-label-path": "$.ip_policies[*].description"
      },
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50}
    }
  }
  ```
- **Returns:** `{ "ip_policy_rules": [{"id": "ipr_...", "cidr": "1.2.3.0/24", "action": "allow|deny", "ip_policy": {"id": "ipp_..."}, "created_at": "..."}] }`.

### `ngrok.add_ip_policy_rule`
- **Description:** Add a CIDR rule to an IP policy. Destructive.
- **HTTP:** `POST https://api.ngrok.com/ip_policy_rules` body `{"cidr": "...", "ip_policy_id": "ipp_...", "action": "allow|deny", "description": "..."}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["ip_policy_id", "cidr", "action"],
    "properties": {
      "ip_policy_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_ip_policies",
        "x-enum-value-path": "$.ip_policies[*].id",
        "x-enum-label-path": "$.ip_policies[*].description"
      },
      "cidr": {"type": "string"},
      "action": {"type": "string", "enum": ["allow", "deny"]},
      "description": {"type": "string"}
    }
  }
  ```
- **Returns:** Created rule object.

### `ngrok.delete_ip_policy_rule`
- **Description:** Remove a CIDR rule. Destructive.
- **HTTP:** `DELETE https://api.ngrok.com/ip_policy_rules/{rule_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["rule_id"],
    "properties": {
      "rule_id": {
        "type": "string",
        "x-enum-from": "ngrok.list_ip_policy_rules",
        "x-enum-value-path": "$.ip_policy_rules[*].id",
        "x-enum-label-path": "$.ip_policy_rules[*].cidr"
      }
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

## Full API coverage

These capabilities cover the rest of the ngrok v2 API. All paths are on
`https://api.ngrok.com`. List capabilities take `limit` and `before_id` and
return the upstream list key plus `next_page_uri`; most also take `filter`, a
CEL expression ngrok applies server side. Write capabilities send only the
fields the caller set. Every capability that is not a `list_` or `get_` read
is flagged `destructive`, including the original creates above. The
platform's `destructive` gate is the only confirmation step; no capability
takes a `confirm` parameter.

The existing list capabilities `list_endpoints`, `list_reserved_domains`,
`list_reserved_addrs`, `list_api_keys`, `list_authtokens`, `list_agents`,
`list_ip_policies` and `list_ip_policy_rules` gained an optional `filter`.
`create_api_key` and `create_authtoken` gained `owner_id`;
`create_reserved_domain` gained `certificate_id`,
`certificate_management_policy` and `resolves_to`; `add_ip_policy_rule`
gained `metadata`.

| Capability | HTTP | Required | Destructive | Description |
|---|---|---|---|---|
| `ngrok.get_api_key` | `GET /api_keys/{key_id}` | `key_id` | no | Fetch one API key's metadata. The secret token is never returned. |
| `ngrok.update_api_key` | `PATCH /api_keys/{key_id}` | `key_id` | yes | Update an API key's description or metadata. |
| `ngrok.get_authtoken` | `GET /credentials/{cred_id}` | `cred_id` | no | Fetch one authtoken's metadata. The secret token is never returned. |
| `ngrok.update_authtoken` | `PATCH /credentials/{cred_id}` | `cred_id` | yes | Update an authtoken's description, metadata or bind ACL. |
| `ngrok.get_agent` | `GET /tunnel_sessions/{session_id}` | `session_id` | no | Fetch one agent session: version, IP, OS, region and credential. |
| `ngrok.update_agent` | `POST /tunnel_sessions/{session_id}/update` | `session_id` | yes | Tell an agent to update itself to the latest minor version. Restart it afterwards. |
| `ngrok.create_endpoint` | `POST /endpoints` | `url`, `traffic_policy` | yes | Create a cloud endpoint with a traffic policy. |
| `ngrok.update_endpoint` | `PATCH /endpoints/{endpoint_id}` | `endpoint_id` | yes | Update a cloud endpoint's URL, traffic policy, bindings or labels. |
| `ngrok.delete_endpoint` | `DELETE /endpoints/{endpoint_id}` | `endpoint_id` | yes | Delete a cloud endpoint. Traffic to its URL stops. |
| `ngrok.get_reserved_domain` | `GET /reserved_domains/{domain_id}` | `domain_id` | no | Fetch one reserved domain, including its CNAME target and certificate. |
| `ngrok.update_reserved_domain` | `PATCH /reserved_domains/{domain_id}` | `domain_id` | yes | Update a reserved domain's labels, certificate, certificate policy or resolution. |
| `ngrok.delete_reserved_domain_certificate` | `DELETE /reserved_domains/{domain_id}/certificate` | `domain_id` | yes | Detach the uploaded TLS certificate from a reserved domain. |
| `ngrok.delete_reserved_domain_certificate_management_policy` | `DELETE /reserved_domains/{domain_id}/certificate_management_policy` | `domain_id` | yes | Turn off automatic certificate management for a reserved domain. |
| `ngrok.get_reserved_addr` | `GET /reserved_addrs/{addr_id}` | `addr_id` | no | Fetch one reserved TCP address, including its host:port and region. |
| `ngrok.update_reserved_addr` | `PATCH /reserved_addrs/{addr_id}` | `addr_id` | yes | Update a reserved TCP address's description or metadata. |
| `ngrok.create_ip_policy` | `POST /ip_policies` | - | yes | Create an empty IP policy. Add CIDR rules with add_ip_policy_rule. |
| `ngrok.get_ip_policy` | `GET /ip_policies/{ip_policy_id}` | `ip_policy_id` | no | Fetch one IP policy's description and metadata. Rules come from list_ip_policy_rules. |
| `ngrok.update_ip_policy` | `PATCH /ip_policies/{ip_policy_id}` | `ip_policy_id` | yes | Update an IP policy's description or metadata. |
| `ngrok.delete_ip_policy` | `DELETE /ip_policies/{ip_policy_id}` | `ip_policy_id` | yes | Delete an IP policy and its rules. Fails while an IP restriction uses it. |
| `ngrok.get_ip_policy_rule` | `GET /ip_policy_rules/{rule_id}` | `rule_id` | no | Fetch one IP policy rule: its CIDR, allow or deny action and parent policy. |
| `ngrok.update_ip_policy_rule` | `PATCH /ip_policy_rules/{rule_id}` | `rule_id` | yes | Update an IP policy rule's CIDR, description or metadata. |
| `ngrok.list_ip_restrictions` | `GET /ip_restrictions` | - | no | List IP restrictions that apply IP policies to the dashboard, API, agents or endpoints. |
| `ngrok.create_ip_restriction` | `POST /ip_restrictions` | `type`, `ip_policy_ids` | yes | Restrict dashboard, API, agent or endpoint access to the given IP policies. |
| `ngrok.get_ip_restriction` | `GET /ip_restrictions/{ip_restriction_id}` | `ip_restriction_id` | no | Fetch one IP restriction: its type, enforcement and the IP policies it applies. |
| `ngrok.update_ip_restriction` | `PATCH /ip_restrictions/{ip_restriction_id}` | `ip_restriction_id` | yes | Update an IP restriction's policies, enforcement or labels. |
| `ngrok.delete_ip_restriction` | `DELETE /ip_restrictions/{ip_restriction_id}` | `ip_restriction_id` | yes | Delete an IP restriction. Its IP policies stop applying to that traffic type. |
| `ngrok.list_agent_ingresses` | `GET /agent_ingresses` | - | no | List agent ingresses (custom domains your agents connect through). |
| `ngrok.create_agent_ingress` | `POST /agent_ingresses` | `domain` | yes | Create an agent ingress on a domain you own. |
| `ngrok.get_agent_ingress` | `GET /agent_ingresses/{ingress_id}` | `ingress_id` | no | Fetch one agent ingress, including the NS targets to delegate. |
| `ngrok.update_agent_ingress` | `PATCH /agent_ingresses/{ingress_id}` | `ingress_id` | yes | Update an agent ingress's labels or certificate policy. |
| `ngrok.delete_agent_ingress` | `DELETE /agent_ingresses/{ingress_id}` | `ingress_id` | yes | Delete an agent ingress. Agents using that domain can no longer connect. |
| `ngrok.list_tls_certificates` | `GET /tls_certificates` | - | no | List uploaded TLS certificates with subject names and validity dates. |
| `ngrok.create_tls_certificate` | `POST /tls_certificates` | `certificate_pem`, `private_key_pem` | yes | Upload a TLS certificate and private key. The private key is never returned. |
| `ngrok.get_tls_certificate` | `GET /tls_certificates/{tls_certificate_id}` | `tls_certificate_id` | no | Fetch one TLS certificate: PEM chain, subject names, issuer and validity dates. |
| `ngrok.update_tls_certificate` | `PATCH /tls_certificates/{tls_certificate_id}` | `tls_certificate_id` | yes | Update a TLS certificate's description or metadata. |
| `ngrok.delete_tls_certificate` | `DELETE /tls_certificates/{tls_certificate_id}` | `tls_certificate_id` | yes | Delete an uploaded TLS certificate and the private key stored with it. |
| `ngrok.list_certificate_authorities` | `GET /certificate_authorities` | - | no | List certificate authorities uploaded for mutual TLS. |
| `ngrok.create_certificate_authority` | `POST /certificate_authorities` | `ca_pem` | yes | Upload a CA certificate used to verify client certificates. |
| `ngrok.get_certificate_authority` | `GET /certificate_authorities/{ca_id}` | `ca_id` | no | Fetch one certificate authority: CA PEM, subject name, key usages and validity. |
| `ngrok.update_certificate_authority` | `PATCH /certificate_authorities/{ca_id}` | `ca_id` | yes | Update a certificate authority's description or metadata. |
| `ngrok.delete_certificate_authority` | `DELETE /certificate_authorities/{ca_id}` | `ca_id` | yes | Delete an uploaded CA certificate used to verify mutual TLS clients. |
| `ngrok.list_ssh_certificate_authorities` | `GET /ssh_certificate_authorities` | - | no | List SSH certificate authorities with their public keys and key types. |
| `ngrok.create_ssh_certificate_authority` | `POST /ssh_certificate_authorities` | - | yes | Generate a new SSH certificate authority. ngrok keeps the private key. |
| `ngrok.get_ssh_certificate_authority` | `GET /ssh_certificate_authorities/{ssh_ca_id}` | `ssh_ca_id` | no | Fetch one SSH certificate authority, including its public key. |
| `ngrok.update_ssh_certificate_authority` | `PATCH /ssh_certificate_authorities/{ssh_ca_id}` | `ssh_ca_id` | yes | Update an SSH certificate authority's description or metadata. |
| `ngrok.delete_ssh_certificate_authority` | `DELETE /ssh_certificate_authorities/{ssh_ca_id}` | `ssh_ca_id` | yes | Delete an SSH certificate authority and the private key ngrok holds for it. |
| `ngrok.list_ssh_credentials` | `GET /ssh_credentials` | - | no | List SSH public keys that can start agents over SSH. |
| `ngrok.create_ssh_credential` | `POST /ssh_credentials` | `public_key` | yes | Register an SSH public key that can start tunnels over SSH. |
| `ngrok.get_ssh_credential` | `GET /ssh_credentials/{ssh_credential_id}` | `ssh_credential_id` | no | Fetch one SSH credential: its public key, bind ACL and owner. |
| `ngrok.update_ssh_credential` | `PATCH /ssh_credentials/{ssh_credential_id}` | `ssh_credential_id` | yes | Update an SSH credential's description, metadata or bind ACL. |
| `ngrok.delete_ssh_credential` | `DELETE /ssh_credentials/{ssh_credential_id}` | `ssh_credential_id` | yes | Delete an SSH credential. That key can no longer start tunnels over SSH. |
| `ngrok.list_ssh_host_certificates` | `GET /ssh_host_certificates` | - | no | List SSH host certificates with their principals, signing CA and validity window. |
| `ngrok.create_ssh_host_certificate` | `POST /ssh_host_certificates` | `ssh_certificate_authority_id`, `public_key` | yes | Sign an SSH host key with one of your SSH certificate authorities. |
| `ngrok.get_ssh_host_certificate` | `GET /ssh_host_certificates/{ssh_host_certificate_id}` | `ssh_host_certificate_id` | no | Fetch one SSH host certificate, including the signed certificate text. |
| `ngrok.update_ssh_host_certificate` | `PATCH /ssh_host_certificates/{ssh_host_certificate_id}` | `ssh_host_certificate_id` | yes | Update an SSH host certificate's description or metadata. |
| `ngrok.delete_ssh_host_certificate` | `DELETE /ssh_host_certificates/{ssh_host_certificate_id}` | `ssh_host_certificate_id` | yes | Remove a signed SSH host certificate from the account. |
| `ngrok.list_ssh_user_certificates` | `GET /ssh_user_certificates` | - | no | List SSH user certificates with their principals, signing CA and validity window. |
| `ngrok.create_ssh_user_certificate` | `POST /ssh_user_certificates` | `ssh_certificate_authority_id`, `public_key` | yes | Sign an SSH user key with one of your SSH certificate authorities. |
| `ngrok.get_ssh_user_certificate` | `GET /ssh_user_certificates/{ssh_user_certificate_id}` | `ssh_user_certificate_id` | no | Fetch one SSH user certificate, including the signed certificate text. |
| `ngrok.update_ssh_user_certificate` | `PATCH /ssh_user_certificates/{ssh_user_certificate_id}` | `ssh_user_certificate_id` | yes | Update an SSH user certificate's description or metadata. |
| `ngrok.delete_ssh_user_certificate` | `DELETE /ssh_user_certificates/{ssh_user_certificate_id}` | `ssh_user_certificate_id` | yes | Remove a signed SSH user certificate from the account. |
| `ngrok.list_event_destinations` | `GET /event_destinations` | - | no | List event destinations. Target credentials are removed from the response. |
| `ngrok.create_event_destination` | `POST /event_destinations` | `target` | yes | Create an event destination such as Kinesis, CloudWatch, Datadog or Azure. |
| `ngrok.get_event_destination` | `GET /event_destinations/{event_destination_id}` | `event_destination_id` | no | Fetch one event destination. Target credentials are removed. |
| `ngrok.update_event_destination` | `PATCH /event_destinations/{event_destination_id}` | `event_destination_id` | yes | Update an event destination's target, format or labels. |
| `ngrok.delete_event_destination` | `DELETE /event_destinations/{event_destination_id}` | `event_destination_id` | yes | Delete an event destination. Fails while a subscription uses it. |
| `ngrok.list_event_subscriptions` | `GET /event_subscriptions` | - | no | List event subscriptions with their event types and destinations. |
| `ngrok.create_event_subscription` | `POST /event_subscriptions` | - | yes | Subscribe event types to one or more event destinations. |
| `ngrok.get_event_subscription` | `GET /event_subscriptions/{subscription_id}` | `subscription_id` | no | Fetch one event subscription: its event types and the destinations they go to. |
| `ngrok.update_event_subscription` | `PATCH /event_subscriptions/{subscription_id}` | `subscription_id` | yes | Replace an event subscription's sources, destinations or labels. |
| `ngrok.delete_event_subscription` | `DELETE /event_subscriptions/{subscription_id}` | `subscription_id` | yes | Delete an event subscription. Its events stop being delivered. |
| `ngrok.list_event_sources` | `GET /event_subscriptions/{subscription_id}/sources` | `subscription_id` | no | List the event types attached to an event subscription. |
| `ngrok.create_event_source` | `POST /event_subscriptions/{subscription_id}/sources` | `subscription_id`, `type` | yes | Add an event type to an event subscription. |
| `ngrok.get_event_source` | `GET /event_subscriptions/{subscription_id}/sources/{source_type}` | `subscription_id`, `source_type` | no | Check that an event type is attached to an event subscription. |
| `ngrok.delete_event_source` | `DELETE /event_subscriptions/{subscription_id}/sources/{source_type}` | `subscription_id`, `source_type` | yes | Remove an event type from an event subscription. |
| `ngrok.list_vaults` | `GET /vaults` | - | no | List secret vaults used by traffic policies. |
| `ngrok.create_vault` | `POST /vaults` | `name` | yes | Create a vault to hold secrets for traffic policies. |
| `ngrok.get_vault` | `GET /vaults/{vault_id}` | `vault_id` | no | Fetch one vault: name, description and who created or last changed it. |
| `ngrok.update_vault` | `PATCH /vaults/{vault_id}` | `vault_id` | yes | Rename a vault or change its description or metadata. |
| `ngrok.delete_vault` | `DELETE /vaults/{vault_id}` | `vault_id` | yes | Delete a vault and every secret in it. |
| `ngrok.list_vault_secrets` | `GET /vaults/{vault_id}/secrets` | `vault_id` | no | List secrets in one vault. Secret values are never returned. |
| `ngrok.list_secrets` | `GET /vault_secrets` | - | no | List secrets across all vaults. Secret values are never returned. |
| `ngrok.create_secret` | `POST /vault_secrets` | `name`, `value` | yes | Store a secret in a vault for use in traffic policies. |
| `ngrok.get_secret` | `GET /vault_secrets/{secret_id}` | `secret_id` | no | Fetch one secret's metadata. The value is never returned. |
| `ngrok.update_secret` | `PATCH /vault_secrets/{secret_id}` | `secret_id` | yes | Change a secret's value, name, description or metadata. |
| `ngrok.delete_secret` | `DELETE /vault_secrets/{secret_id}` | `secret_id` | yes | Delete a secret from its vault. |
| `ngrok.list_service_users` | `GET /service_users` | - | no | List service users (non-human principals that own credentials). |
| `ngrok.create_service_user` | `POST /service_users` | `name` | yes | Create a service user to own API keys and authtokens. |
| `ngrok.get_service_user` | `GET /service_users/{service_user_id}` | `service_user_id` | no | Fetch one service user: name, active state and creation time. |
| `ngrok.update_service_user` | `PATCH /service_users/{service_user_id}` | `service_user_id` | yes | Rename a service user or turn it on or off. |
| `ngrok.delete_service_user` | `DELETE /service_users/{service_user_id}` | `service_user_id` | yes | Delete a service user and revoke the credentials it owns. |
| `ngrok.list_bot_users` | `GET /bot_users` | - | no | List bot users (non-human principals) with their active state. |
| `ngrok.create_bot_user` | `POST /bot_users` | `name` | yes | Create a bot user to own API keys and authtokens. |
| `ngrok.get_bot_user` | `GET /bot_users/{bot_user_id}` | `bot_user_id` | no | Fetch one bot user: name, active state and creation time. |
| `ngrok.update_bot_user` | `PATCH /bot_users/{bot_user_id}` | `bot_user_id` | yes | Rename a bot user or turn it on or off. |
| `ngrok.delete_bot_user` | `DELETE /bot_users/{bot_user_id}` | `bot_user_id` | yes | Delete a bot user and revoke the credentials it owns. |
| `ngrok.list_app_sessions` | `GET /app/sessions` | - | no | List browser sessions of users signed in through OAuth, OIDC or SAML on your endpoints. |
| `ngrok.get_app_session` | `GET /app/sessions/{app_session_id}` | `app_session_id` | no | Fetch one application session: user, endpoint, last activity and expiry. |
| `ngrok.delete_app_session` | `DELETE /app/sessions/{app_session_id}` | `app_session_id` | yes | Sign out one application session. |
| `ngrok.list_app_users` | `GET /app/users` | - | no | List users who signed in through OAuth, OIDC or SAML on your endpoints. |
| `ngrok.get_app_user` | `GET /app/users/{app_user_id}` | `app_user_id` | no | Fetch one application user: identity provider, email and last login. |
| `ngrok.delete_app_user` | `DELETE /app/users/{app_user_id}` | `app_user_id` | yes | Delete an application user and sign out all of their sessions. |
| `ngrok.list_ai_gateway_api_keys` | `GET /ai_gateway_api_keys` | - | no | List AI gateway API keys (metadata only; tokens are not returned). |
| `ngrok.create_ai_gateway_api_key` | `POST /ai_gateway_api_keys` | `endpoint_id` | yes | Mint an AI gateway API key for an endpoint. The token is shown once in this response. |
| `ngrok.get_ai_gateway_api_key` | `GET /ai_gateway_api_keys/{ai_gateway_api_key_id}` | `ai_gateway_api_key_id` | no | Fetch one AI gateway API key's metadata. The token is not returned. |
| `ngrok.update_ai_gateway_api_key` | `PATCH /ai_gateway_api_keys/{ai_gateway_api_key_id}` | `ai_gateway_api_key_id` | yes | Update an AI gateway API key's endpoint, description or metadata. |
| `ngrok.delete_ai_gateway_api_key` | `DELETE /ai_gateway_api_keys/{ai_gateway_api_key_id}` | `ai_gateway_api_key_id` | yes | Revoke an AI gateway API key. |
| `ngrok.list_ai_gateway_provider_keys` | `GET /ai_gateway_provider_keys` | - | no | List upstream AI provider keys. Values are never returned. |
| `ngrok.create_ai_gateway_provider_key` | `POST /ai_gateway_provider_keys` | `ai_gateway_api_key_id`, `provider_id`, `value` | yes | Attach an upstream AI provider key to an AI gateway API key. |
| `ngrok.get_ai_gateway_provider_key` | `GET /ai_gateway_provider_keys/{provider_key_id}` | `provider_key_id` | no | Fetch one AI provider key's metadata and redacted display name. |
| `ngrok.update_ai_gateway_provider_key` | `PATCH /ai_gateway_provider_keys/{provider_key_id}` | `provider_key_id` | yes | Update an AI provider key's description or metadata. |
| `ngrok.delete_ai_gateway_provider_key` | `DELETE /ai_gateway_provider_keys/{provider_key_id}` | `provider_key_id` | yes | Remove an AI provider key from its AI gateway API key. |

### Secret handling

- `token` is returned once by `create_api_key`, `create_authtoken` and
  `create_ai_gateway_api_key`. It is dropped from every get, list and update
  response of those resources.
- `value` on vault secrets and AI gateway provider keys is write-only. It is
  dropped from every response.
- Event destination targets echo the credentials they were given. The adapter
  drops `auth.creds.aws_secret_access_key` (Firehose, Kinesis, CloudWatch
  Logs), `datadog.api_key` and `azure_logs_ingestion.client_secret` from every
  event destination response.
- `create_tls_certificate` takes `private_key_pem`; ngrok never returns it.

`create_event_destination` and `update_event_destination` take a `target`
with exactly one kind set. The schema declares each kind's fields:
`firehose` (`auth`, `delivery_stream_arn`), `kinesis` (`auth`, `stream_arn`),
`cloudwatch_logs` (`auth`, `log_group_arn`), `datadog` (`api_key`, `ddsite`,
`ddtags`, `service`) and `azure_logs_ingestion` (`tenant_id`, `client_id`,
`client_secret`, `logs_ingestion_uri`, `data_collection_rule_id`,
`data_collection_stream_name`, all required). AWS `auth` is either
`role.role_arn` or `creds.aws_access_key_id` plus `creds.aws_secret_access_key`.

### Not covered

- **Edges, edge routes, edge modules and backends** (`/edges/*`,
  `/backends/*`): ngrok sunset these on 2025-12-31 and now answers with
  `ERR_NGROK_7008`. Use cloud endpoints with traffic policies instead.
  `list_edges` and `get_edge` stay for existing grants.
- **Abuse reports** (`/abuse_reports`): only for accounts ngrok has
  approved for abuse reporting.
- **`PATCH /event_subscriptions/{id}/sources/{type}`**: the body has no
  mutable fields, so there is nothing to update.

## Scope options

N/A — `FlowAPIKey`. ngrok API keys are account-wide and unscoped; per-key authorization is not exposed by the dashboard. Capability-level deny is the only in-band lever — flag `create_reserved_domain`, `delete_reserved_domain`, `create_reserved_addr`, `delete_reserved_addr`, `create_api_key`, `delete_api_key`, `create_authtoken`, `delete_authtoken`, `restart_agent`, `stop_agent`, `add_ip_policy_rule`, `delete_ip_policy_rule` as the high-risk surface. `create_api_key`/`create_authtoken` are especially sensitive — they mint long-lived credentials whose `token` is returned exactly once.

## Verify method

**Probe:** `ngrok.list_tunnels` with `limit=1` (`GET https://api.ngrok.com/tunnels?limit=1`), run once. Works for any account regardless of contents (an empty tunnel list still returns 200). A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** the stored API key in `Authorization: Bearer` AND the required `Ngrok-Version: 2` header.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 426 (Upgrade Required) → defensive — should never happen because the adapter always sets `Ngrok-Version: 2`; surface as `UPSTREAM_ERROR` so it gets attention.
- 429 → `RATE_LIMITED` (transient; ngrok caps at ~120 req/min/account and returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Required headers:** `Authorization: Bearer <api_key>` AND `Ngrok-Version: 2`. Omitting `Ngrok-Version` returns 426 with no useful body.
- **Cursor pagination:** All list endpoints page via `before_id` cursor returned as `next_page_uri`. The cursor is a base64 ID. Adapter exposes `before_id` directly; callers can also parse `next_page_uri`'s query string.
- **Tunnels vs endpoints:** Legacy ngrok lingo. A *tunnel* is the live connection from an agent. An *endpoint* is the abstract address. Modern ngrok unifies both behind endpoints; older accounts still see tunnels. Both are surfaced.
- **Edges (sunset):** ngrok sunset edges, routes, modules and backends on 2025-12-31. Calls now fail with `ERR_NGROK_7008`. Cloud endpoints with traffic policies replace them.
- **Tunnels are read-only:** the API spec has no `DELETE /tunnels/{id}`, so `stop_tunnel` fails locally with `BAD_REQUEST` and never calls ngrok. Use `stop_agent` or `delete_endpoint` instead.
- **Authtoken secret one-time:** Both `create_api_key` and `create_authtoken` return `token` once. Surface to caller, redact in logs.
- **Region values:** `us`, `us-cal-1`, `eu`, `ap`, `au`, `sa`, `jp`, `in`. Reserved domains/addresses are tied to a region.
- **Rate limits:** ~120 req/min per account. 429 returns `Retry-After`. Adapter returns `ErrRateLimited`.
- **Errors:** Returned as `{"error_code": "ERR_NGROK_…", "msg": "…", "status_code": 4xx, "details": {...}}`. Adapter maps the `status_code` first, then enriches the message from `msg`.
- **Soft-deleted resources:** Some delete endpoints return `204 No Content` immediately but the resource remains accessible for a few seconds. Subsequent list reads should re-poll if needed.

