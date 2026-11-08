# ClawBand Connector Service

This repo contains one or more connector microservices for the ClawBand integration platform.

## CRITICAL: Use Shared Packages — Do NOT Reimplement

Every connector MUST use the official shared package for its language. The gRPC shell (port layer), error types, service discovery registration, proto translation, health checks, and graceful shutdown are ALL provided by these packages. **You MUST NOT reimplement any of this yourself. If you write your own gRPC server setup, proto translation, error mapping, or registration logic, your connector WILL be rejected.**

| Language | Package | Install |
|----------|---------|---------|
| Go | `connector-golang` | `go get github.com/clawband/connector-golang` |
| Python | `clawband-connector` | `pip install git+https://github.com/clawband/connector-python.git` |
| JavaScript | `@clawband/connector` | `npm install github:clawband/connector-js` |

Proto definitions: `github.com/clawband/clawband/proto/`
Generated Go stubs: `github.com/clawband/clawband/gen/go/`

## Architecture

Each connector follows a **hexagonal (ports-and-adapters) pattern** with two layers:

1. **Adapter** (`adapter/`) — Pure business logic that calls the provider's API. No gRPC, no protobuf. Accepts native types + credentials, returns native types + errors. **This is what you write.**
2. **Shell** — The gRPC translation layer. **This is provided by the shared package. Do not write this yourself.**

## What You Write (3 things only)

1. **Adapter** — A class/module with an `execute(capability, params, credentials)` method that calls the provider API
2. **Capability declarations** — Data describing what the connector can do (schemas, scopes, descriptions)
3. **Entry point** — ~10 lines wiring adapter + capabilities into the shared shell and starting the server

## Shared Helper Modules

Beyond the gRPC shell, the shared packages provide helpers you should use instead of hand-rolling. See section 4a of the build guide for full details.

| Helper | Python | Go |
|---|---|---|
| HTTP client (retry + error mapping) | `clawband_connector.HTTPClient` | `connector-wrappers/golang/httpclient` |
| OAuth 2.0 with auto-refresh | `clawband_connector.OAuth2Client` | `connector-wrappers/golang/oauth` |
| Webhook HMAC verification | `clawband_connector.webhooks` | `connector-wrappers/golang/webhooks` |
| Microsoft Graph (Outlook/OneDrive/Teams/Contacts) | `clawband_connector.microsoft_graph` | `connector-wrappers/golang/msgraph` |
| Test fixtures + canned servers | `clawband_connector.testing` | `connector-wrappers/golang/connectortest` |

## Key References

- `specs/connector-microservice-build-guide.md` — Full implementation guide with templates for Go, Python, and JavaScript
- `proto/` — Proto contract definitions (ConnectorService + DiscoveryService)

## Language Choice

| Scenario | Recommended |
|----------|-------------|
| Strong Go SDK or simple REST API | Go |
| Best SDK is Python | Python |
| Best SDK is JavaScript/TypeScript | JavaScript |
| No SDK, just REST | Any — pick what fits best |

The backend only sees the gRPC `ConnectorService` contract — it doesn't care what language the connector is written in.

## Testing

Only test the adapter. The shell is the shared package's responsibility. Use HTTP mocks (`httptest` in Go, `unittest.mock` in Python, `jest.fn()` in JS) to mock the provider API.

## Verification

After building your connector, run the verification script to ensure compliance:

```bash
./scripts/verify_connector.sh ./connector-<name>
```

This checks: shared package usage, no gRPC reimplementation, no proto leakage into adapter, Dockerfile exists, tests exist, correct GitHub URL references in dependency files. **Your connector must pass this check.**
