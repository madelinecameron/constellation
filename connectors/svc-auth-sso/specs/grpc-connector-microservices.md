# gRPC Connector Microservices Architecture

## Context

ClawBand's integration system has a complete OAuth connection framework and execution pipeline (idempotency, quota, grants, parameter validation, audit), but the actual connector execution at `execution/handler.go:438-540` is a stub returning mock data. As the number of supported services grows, implementing all connector logic in the monolith would create significant clutter. This spec extracts connector execution into individual gRPC microservices while keeping token management, OAuth flows, and access control centralized in the backend.

## Design Decisions

- **Centralized token management** -- backend decrypts tokens and passes them in gRPC Execute calls
- **Service discovery** -- connectors self-register with a [discovery service](./service-discovery.md); backend resolves connector addresses dynamically
- **OAuth stays centralized** -- backend handles all OAuth flows unchanged
- **Connector-declared capabilities** -- each connector advertises its capabilities on startup; backend aggregates them

---

## 1. Proto Service Contract

**File:** `proto/clawband/connector/v1/connector.proto`

```protobuf
syntax = "proto3";
package clawband.connector.v1;
option go_package = "github.com/clawband/proto/connector/v1;connectorv1";

service ConnectorService {
  // Returns all capabilities this connector supports.
  rpc GetCapabilities(GetCapabilitiesRequest) returns (GetCapabilitiesResponse);

  // Executes a specific capability with provided parameters and OAuth token.
  rpc Execute(ExecuteRequest) returns (ExecuteResponse);
}

message GetCapabilitiesRequest {}

message GetCapabilitiesResponse {
  repeated CapabilityDeclaration capabilities = 1;
}

message CapabilityDeclaration {
  string capability_id = 1;            // e.g. "gmail.read_subjects"
  string provider = 2;                 // e.g. "gmail"
  string description = 3;
  string parameter_schema_json = 4;    // JSON Schema string
  reserved 5;
  int32 timeout_override_ms = 6;
  repeated string required_scopes = 7; // OAuth scopes this capability requires
  repeated ScopeOption scope_options = 8; // Scope-to-capability mapping for OAuth UI
}

message ScopeOption {
  string scope = 1;                    // OAuth scope string
  string label = 2;                    // Human-readable label for scope selection UI
  repeated string capabilities = 3;    // Capability IDs this scope enables
  bool default = 4;                    // Whether selected by default in OAuth flow
}

message ExecuteRequest {
  string capability = 1;
  string parameters_json = 2;
  OAuthToken token = 3;
  string request_id = 4;              // For tracing/correlation
}

message OAuthToken {
  string access_token = 1;
  string token_type = 2;
}

message ExecuteResponse {
  string result_json = 1;
  ExecuteError error = 2;
}

message ExecuteError {
  string code = 1;                    // UPSTREAM_ERROR, INVALID_TOKEN, RATE_LIMITED, etc.
  string message = 2;
  bool retryable = 3;
}

```

### Design Points

- **Token passed inline in `ExecuteRequest`** -- no callback needed from connectors to the backend. The backend decrypts the token from `encrypted_credentials` and sends only the access token. Since this is internal service-to-service traffic, the security posture is acceptable.
- **Backend-managed token refresh** -- if a connector returns `INVALID_TOKEN`, the backend refreshes the token using its own OAuth credentials, re-encrypts and stores the new token, and retries the connector call once. Connectors never see refresh tokens or manage token lifecycle.
- **`ScopeOption` in `CapabilityDeclaration`** -- each connector declares the full scope-to-capability mapping, replacing the hardcoded `ProviderAvailableScopes` map in `scopes.go`. The backend aggregates these during sync to build the OAuth scope selection UI.
- **`required_scopes` on each capability** -- replaces the hardcoded `CapabilityRequiredScopes` map. The backend uses these during execution to verify the integration account has the needed scopes before routing to the connector.

---

## 2. New Backend Package: `internal/connector/`

### `registry.go` -- Discovery-Backed Connector Registry

Resolves connector addresses from the [discovery service](./service-discovery.md). Subscribes to changes via `Watch` stream.

```go
type ConnectorEntry struct {
    Provider string
    Address  string
    Conn     *grpc.ClientConn
    Client   connectorv1.ConnectorServiceClient
}

type Registry struct {
    discoveryClient discoveryv1.DiscoveryServiceClient
    connectors      map[string]*ConnectorEntry  // provider -> entry
    mu              sync.RWMutex
}

func NewRegistry(discoveryAddr string) *Registry
func (r *Registry) Sync(ctx context.Context) error       // initial ListServices + connect
func (r *Registry) Watch(ctx context.Context) error       // subscribe to changes
func (r *Registry) GetClient(provider string) (connectorv1.ConnectorServiceClient, error)
func (r *Registry) Providers() []string
func (r *Registry) Close()
```

On startup: queries discovery for services tagged `protocol=grpc`, connects to each. Subscribes to Watch stream for live updates (new connectors, removals, health changes). Caches last known state so the backend continues operating if the discovery service is briefly unavailable.

**Watch reconciliation:** When the backend reconnects to the discovery service after a Watch stream break, it performs a full `ListServices` and diffs against its cached registry. Connections to services no longer in the discovery response are closed and removed from the cache. New services are connected and synced. Existing services have their metadata refreshed. After reconciliation, a new Watch stream is opened.

### `store.go` -- In-Memory Capability Store

Thread-safe store populated during sync, replacing hardcoded maps in `scopes.go`.

```go
type CapabilityStore struct {
    mu              sync.RWMutex
    scopeOptions    map[string][]ScopeOption          // provider -> scope options
    requiredScopes  map[string][]string               // capability_id -> required scopes
}

func (s *CapabilityStore) GetProviderScopeOptions(provider string) []ScopeOption
func (s *CapabilityStore) GetRequiredScopes(capabilityID string) []string
func (s *CapabilityStore) ResolveScopesForCapabilities(provider string, capabilityIDs []string) ([]string, error)
func (s *CapabilityStore) DefaultScopesForProvider(provider string) []string
```

These mirror the existing function signatures in `scopes.go` for a smooth transition.

### `sync.go` -- Startup Capability Sync

Calls `GetCapabilities()` on each registered connector, upserts DB and populates the store.

```go
func SyncCapabilities(ctx context.Context, db *sql.DB, registry *Registry, store *CapabilityStore) error
```

- For each connector: call `GetCapabilities()`, iterate declarations
- UPSERT into `capability_catalog` (INSERT ON CONFLICT UPDATE on `capability_id`)
- UPSERT into `scope_options` table
- Populate CapabilityStore in-memory maps
- Mark `source = 'connector'` and update `last_synced_at`

### `executor.go` -- gRPC Execution Router

Replaces the stub `executeConnector()`.

```go
func Execute(
    ctx context.Context,
    client connectorv1.ConnectorServiceClient,
    capability string,
    paramsJSON string,
    token *connectorv1.OAuthToken,
    requestID string,
) (resultJSON string, err error)
```

---

## 3. Backend File Changes

### `internal/config/config.go`

Add field to Config struct:
```go
DiscoveryAddr string  // DISCOVERY_ADDR -- address of the service discovery microservice
```

### `internal/execution/handler.go`

**Handler struct** -- add `Registry *connector.Registry` and `Store *connector.CapabilityStore` fields.

**`NewHandler()`** -- accept registry and store as parameters.

**Line 160** (scope enforcement) -- replace `integrations.CapabilityRequiredScopes[req.Capability]` with `h.Store.GetRequiredScopes(req.Capability)`.

**Lines 438-540** (executeConnector stub) -- replace with:
1. Decrypt token from `encrypted_credentials` using `crypto.Decrypt()`
2. Get gRPC client from registry via provider
3. Call `connector.Execute()` with capability, params JSON, and access token
4. If connector returns `INVALID_TOKEN`: refresh the token using backend OAuth credentials, re-encrypt and UPDATE `encrypted_credentials`, retry step 3 once with the new access token
5. Parse `result_json` and return

**Line 260** (call site) -- update to pass `integrationAccountID` (already available as `req.IntegrationAccountID`).

### `internal/integrations/scopes.go`

Delete the hardcoded `ProviderAvailableScopes` and `CapabilityRequiredScopes` maps. Delete `ResolveScopesForCapabilities()` and `DefaultScopesForProvider()`. All call sites switch to the CapabilityStore directly.

### `internal/capabilities/handler.go`

**Line 119** -- replace `integrations.ProviderAvailableScopes[integ.provider]` with `store.GetProviderScopeOptions(integ.provider)`. Handler accepts the CapabilityStore as a dependency.

### `cmd/server/main.go`

Add between DB connect and handler initialization:
```go
// 1. Create discovery-backed connector registry
connectorRegistry := connector.NewRegistry(cfg.DiscoveryAddr)

// 2. Sync with discovery service and connect to connectors
connectorRegistry.Sync(ctx)
go connectorRegistry.Watch(ctx) // subscribe to live changes

// 3. Sync capabilities and build store
capStore := &connector.CapabilityStore{}
connector.SyncCapabilities(ctx, db, connectorRegistry, capStore)

// 4. Pass store and registry to handlers
executionHandler := execution.NewHandler(db, cfg.EncryptionKey, connectorRegistry, capStore)
capabilityHandler := capabilities.NewHandler(db, capStore)
```

### `go.mod`

Add dependencies:
```
google.golang.org/grpc
google.golang.org/protobuf
```

### Database Migration `006_capability_catalog_scopes`

```sql
-- UP
ALTER TABLE capability_catalog
  ADD COLUMN required_scopes TEXT[] DEFAULT '{}',
  ADD COLUMN source TEXT NOT NULL DEFAULT 'seed',
  ADD COLUMN last_synced_at TIMESTAMPTZ;

CREATE TABLE scope_options (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL,
    scope TEXT NOT NULL,
    label TEXT NOT NULL,
    capabilities TEXT[] NOT NULL DEFAULT '{}',
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    last_synced_at TIMESTAMPTZ,
    UNIQUE(provider, scope)
);
CREATE INDEX idx_scope_options_provider ON scope_options(provider);
```

```sql
-- DOWN
ALTER TABLE capability_catalog
  DROP COLUMN IF EXISTS required_scopes,
  DROP COLUMN IF EXISTS source,
  DROP COLUMN IF EXISTS last_synced_at;

DROP TABLE IF EXISTS scope_options;
```

---

## 4. Connector Service Structure

Each connector follows a ports-and-adapters (hexagonal) pattern with two cleanly separated layers. See [connector-microservice-build-guide.md](./connector-microservice-build-guide.md) for full implementation details.

Each connector is a standalone project with its own repo and Go module. See [connector-microservice-build-guide.md](./connector-microservice-build-guide.md) for the full directory structure, shared package layout, and dependency graph.

```
# Shared packages (independent modules)
pkg/adapter/                 # Adapter interface + types (zero deps, stdlib only)
pkg/googleauth/              # Google token refresh (backend-only, not used by connectors)
pkg/registration/            # Service discovery self-registration client

# Connector services (each its own repo/module)
connector-gmail/             # github.com/clawband/connector-gmail
  adapter/                   # Pure Gmail API logic, implements pkg/adapter.Adapter
  internal/shell/            # gRPC translation layer + capability declarations
  cmd/server/main.go         # Entry point
  Dockerfile
  go.mod

connector-slack/             # github.com/clawband/connector-slack
  adapter/                   # Pure Slack API logic
  internal/shell/
  cmd/server/main.go
  Dockerfile
  go.mod

connector-calendar/          # github.com/clawband/connector-calendar
  adapter/                   # Pure Google Calendar API logic
  internal/shell/
  cmd/server/main.go
  Dockerfile
  go.mod
```

### Layer Separation

**`adapter/`** -- Pure Go library that only knows the external service's API. Implements the shared `Adapter` interface from `pkg/adapter`. No protobuf or gRPC imports. Accepts plain Go types + credentials, returns plain Go types + errors. Independently testable with `httptest` mocks.

**`internal/shell/`** -- Thin translation layer implementing the `ConnectorService` proto. Converts between protobuf messages and adapter types. Maps adapter `ExecutionError` codes to proto `ExecuteError` codes. Declares capabilities for `GetCapabilities`. This is the only layer that changes when the gRPC contract evolves.

**Dependency direction:**
```
cmd/server/main.go
    ├── adapter/          (provider-specific, implements pkg/adapter.Adapter)
    │   └── pkg/adapter   (shared interface + types, zero external deps)
    └── internal/shell/   (gRPC, implements proto ConnectorService)
        ├── proto/        (generated protobuf types)
        └── pkg/adapter   (shared types for translation)
```

The adapter never imports `proto/` or `internal/shell/`.

### Shared Packages

**`pkg/adapter`** -- The contract between the two layers. Contains the `Adapter` interface, `Credentials`, `Result`, `ExecutionError` with `ErrorCode` constants. Zero external dependencies (stdlib only).

**`pkg/googleauth`** -- Google OAuth token refresh logic used by the backend to refresh tokens when connectors return `INVALID_TOKEN`. This is a backend-side dependency, not imported by connectors. The Slack adapter doesn't need token refresh (bot tokens don't expire).

### Connector `main.go` Template

```go
package main

import (
    "context"
    "fmt"
    "log"
    "net"
    "os"

    gmailadapter "github.com/clawband/connector-gmail/adapter"
    "github.com/clawband/connector-gmail/internal/shell"
    "github.com/clawband/pkg/registration"
    connectorv1 "github.com/clawband/proto/connector/v1"
    "google.golang.org/grpc"
    "google.golang.org/grpc/health"
    healthgrpc "google.golang.org/grpc/health/grpc_health_v1"
)

func main() {
    port := os.Getenv("PORT")
    if port == "" {
        port = "50051"
    }

    ctx := context.Background()

    // 1. Create the adapter (pure business logic)
    a := gmailadapter.New(gmailadapter.Config{})

    // 2. Register with service discovery
    hostname, _ := os.Hostname()
    cancel, err := registration.Start(ctx, registration.Config{
        DiscoveryAddr: os.Getenv("DISCOVERY_ADDR"),
        ServiceName:   "connector-gmail",
        ServiceAddr:   fmt.Sprintf("%s:%s", hostname, port),
        Tags:          map[string]string{"provider": "gmail", "version": "0.1.0", "protocol": "grpc"},
        TTLSeconds:    30,
    })
    if err != nil {
        log.Printf("WARNING: service registration failed: %v", err)
    }
    defer cancel()

    // 3. Wrap it in the gRPC shell
    srv := grpc.NewServer()
    connectorv1.RegisterConnectorServiceServer(srv, shell.NewServer(a))

    healthSrv := health.NewServer()
    healthgrpc.RegisterHealthServer(srv, healthSrv)
    healthSrv.SetServingStatus("", healthgrpc.HealthCheckResponse_SERVING)

    // 4. Listen
    lis, err := net.Listen("tcp", ":"+port)
    if err != nil {
        log.Fatalf("failed to listen: %v", err)
    }
    log.Printf("Gmail connector listening on :%s", port)
    if err := srv.Serve(lis); err != nil {
        log.Fatalf("failed to serve: %v", err)
    }
}
```

### Connector Dockerfile Template

```dockerfile
FROM golang:1.24-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o connector ./cmd/server

FROM alpine:3.19
RUN apk --no-cache add ca-certificates && adduser -D -H appuser
COPY --from=builder /app/connector /connector
USER appuser
EXPOSE 50051
ENTRYPOINT ["/connector"]
```

---

## 5. Gmail Connector Reference Implementation

### Google APIs Used

| Capability | Google API Endpoint | HTTP Method |
|---|---|---|
| `gmail.read_subjects` | `gmail.googleapis.com/gmail/v1/users/me/messages` | GET (list + batch get) |
| `gmail.read_body` | `gmail.googleapis.com/gmail/v1/users/me/messages/{id}` | GET |
| `gmail.send` | `gmail.googleapis.com/gmail/v1/users/me/messages/send` | POST |
| `gmail.modify_labels` | `gmail.googleapis.com/gmail/v1/users/me/messages/{id}/modify` | POST |
| `gmail.list_labels` | `gmail.googleapis.com/gmail/v1/users/me/labels` | GET |

### Token Usage Pattern

Every Gmail API call uses `Authorization: Bearer <access_token>`. If the API returns 401, the connector returns `ExecuteError{code: "INVALID_TOKEN"}`. The backend handles token refresh and retries the call with a new access token. Connectors never see refresh tokens.

Slack bot tokens do not expire, so Slack connectors will not encounter token expiry.

### Capability Implementation Outlines

**`gmail.read_subjects`**: List messages via `GET /users/me/messages?q={query}&maxResults={max_results}`, batch fetch metadata with `format=metadata&metadataHeaders=Subject,From,Date`. Return `{"items": [{"message_id", "subject", "from", "date"}]}`.

**`gmail.read_body`**: Fetch single message via `GET /users/me/messages/{message_id}?format={format}`, parse MIME body, decode base64. Return `{"message_id", "body", "content_type"}`.

**`gmail.send`**: Build RFC 2822 message from `to`, `subject`, `body`, `cc`, `bcc`. Base64url encode. POST to `/users/me/messages/send` with `{"raw": "..."}`. Return `{"message_id", "thread_id"}`.

**`gmail.modify_labels`**: POST to `/users/me/messages/{message_id}/modify` with `{"addLabelIds": [...], "removeLabelIds": [...]}`. Return `{"ok": true}`.

**`gmail.list_labels`**: GET `/users/me/labels`. Return `{"labels": [{"id", "name", "type"}]}`.

---

## 6. Key Flows

### Startup (Capability Sync)

```
Backend                    Gmail Connector         Slack Connector
   |-- gRPC Connect ------>|                       |
   |-- gRPC Connect ------------------------------>|
   |-- GetCapabilities() ->|                       |
   |<- [5 capabilities] ---|                       |
   |-- GetCapabilities() ------------------------->|
   |<- [7 capabilities] ---------------------------|
   |                                               |
   | UPSERT capability_catalog                     |
   | UPSERT scope_options                          |
   | Build in-memory CapabilityStore               |
   | Start HTTP server                             |
```

### Execution

```
API Client        Backend                         Gmail Connector      Google API
   |-- POST /v1/actions:execute ->|                    |                   |
   |               |  Steps 1-10: validate,            |                   |
   |               |  check scopes (from Store),       |                   |
   |               |  check grant, reserve quota       |                   |
   |               |                                   |                   |
   |               |  Step 11: Decrypt token           |                   |
   |               |  from encrypted_credentials       |                   |
   |               |                                   |                   |
   |               |-- gRPC Execute(cap, params, tok)->|                   |
   |               |                                   |-- Gmail API ----->|
   |               |                                   |<-- 200 OK --------|
   |               |<- ExecuteResponse(result_json) ---|                   |
   |               |                                   |                   |
   |               |  Steps 13-16: job, usage, audit   |                   |
   |<-- 200 OK ----|                                   |                   |
```

### Token Refresh (backend-managed)

```
API Client        Backend                         Gmail Connector      Google API
   |-- POST /v1/actions:execute ->|                    |                   |
   |               |-- gRPC Execute(cap, params, tok)->|                   |
   |               |                                   |-- Gmail API ----->|
   |               |                                   |<-- 401 ----------|
   |               |<- INVALID_TOKEN ------------------|                   |
   |               |                                   |                   |
   |               |-- Refresh token (Google OAuth) ---|------------------>|
   |               |<-- new access_token --------------|-------------------|
   |               |  Re-encrypt, UPDATE DB            |                   |
   |               |                                   |                   |
   |               |-- gRPC Execute (new token) ------>|                   |
   |               |                                   |-- Gmail API ----->|
   |               |                                   |<-- 200 OK --------|
   |               |<- ExecuteResponse(result_json) ---|                   |
   |<-- 200 OK ----|                                   |                   |
```

### OAuth Flow with Dynamic Scopes

```
User Browser        Frontend        Backend              Gmail Connector
    |-- connect -->    |               |                       |
    |              GET /integrations/gmail/scopes              |
    |                  |-------------->|                       |
    |                  |  Read from CapabilityStore            |
    |                  |  (populated from connector at startup)|
    |                  |<-- scope_options                      |
    |<-- scope picker -|               |                       |
    |-- select scopes->|               |                       |
    |              POST .../connect/start                      |
    |              {capabilities: [...]}                       |
    |                  |-------------->|                       |
    |                  |  ResolveScopesForCapabilities()        |
    |                  |  (reads from CapabilityStore)          |
    |                  |<-- authorization_url                  |
    |<-- redirect -----|               |                       |
```

---

## 7. Docker Compose Changes

Add discovery service and connector services to `docker-compose.yml`:

```yaml
  discovery:
    build: services/discovery
    ports:
      - "50050:50050"   # gRPC
      - "8090:8080"     # REST debug API
    volumes:
      - discovery-data:/data
    environment:
      GRPC_PORT: "50050"
      HTTP_PORT: "8080"
      MDNS_ENABLED: "true"
      MDNS_SERVICE_TYPE: "_clawband._tcp.local"
      SNAPSHOT_PATH: "/data/discovery.json"
      SNAPSHOT_INTERVAL: "30s"

  backend:
    environment:
      DISCOVERY_ADDR: discovery:50050
      # No per-connector address vars needed

  connector-gmail:
    build: connector-gmail
    environment:
      PORT: "50051"
      DISCOVERY_ADDR: discovery:50050

  connector-slack:
    build: connector-slack
    environment:
      PORT: "50051"
      DISCOVERY_ADDR: discovery:50050

  connector-calendar:
    build: connector-calendar
    environment:
      PORT: "50051"
      DISCOVERY_ADDR: discovery:50050

volumes:
  discovery-data:
```

Adding a new connector requires zero backend config changes -- deploy it with `DISCOVERY_ADDR` and the backend picks it up automatically via the Watch stream.

Docker Compose's default network provides DNS resolution by service name. In development this is unencrypted gRPC. For production, add mTLS or use a service mesh.

---

## 8. Test Coverage

Tests are organized by package across three boundaries: the backend's connector infrastructure, the shared packages, and each connector microservice. The adapter/shell separation in connectors makes unit testing straightforward -- adapters are testable with `httptest` mocks (no gRPC), and shells are testable with mock adapters (no real API calls).

### Backend: `internal/connector/registry.go` -- Discovery-Backed Registry

Uses a mock discovery gRPC server (via `bufconn`) instead of a real discovery service.

**Sync:**
- Sync with a mock discovery returning 3 services tagged `protocol=grpc` -- verify the registry creates ConnectorEntry for each with correct provider (from `provider` tag) and address
- Sync when discovery returns services with non-grpc protocol tags -- verify they are ignored
- Sync when discovery returns zero services -- verify registry is empty, no error
- Sync when discovery is unreachable -- verify it returns an error

**Watch:**
- Start Watch, mock discovery emits a REGISTERED event for a new connector -- verify the registry adds a new ConnectorEntry and establishes a gRPC connection to it
- Mock discovery emits DEREGISTERED event -- verify the registry removes the entry and closes its gRPC connection
- Mock discovery emits STATUS_CHANGED(UNHEALTHY) -- verify GetClient returns an error for that provider (stops routing)
- Mock discovery emits STATUS_CHANGED(HEALTHY) after UNHEALTHY -- verify GetClient works again
- Watch stream breaks (mock discovery closes the stream) -- verify the registry attempts reconnection and does a full ListServices to reconcile

**GetClient:**
- GetClient for a registered provider -- returns a valid ConnectorServiceClient
- GetClient for an unknown provider -- returns an error
- GetClient after a provider is deregistered -- returns an error

**Cache resilience:**
- Sync, then disconnect mock discovery, call GetClient -- verify it still returns cached clients (not an error)
- Concurrent Sync + GetClient from multiple goroutines -- no data races (run with `-race`)

### Backend: `internal/connector/store.go` -- CapabilityStore

Pure in-memory tests, no I/O.

**GetRequiredScopes:**
- Populate store with Gmail capabilities, query `gmail.read_subjects` -- returns `["https://www.googleapis.com/auth/gmail.readonly"]`
- Query unknown capability -- returns nil/empty slice
- Populate with multiple providers, query capabilities from each -- returns correct scopes per provider

**GetProviderScopeOptions:**
- Populate with Gmail scope options, query `gmail` -- returns all Gmail scope options with correct labels, capabilities, and default flags
- Query unknown provider -- returns nil/empty slice

**ResolveScopesForCapabilities:**
- Resolve `["gmail.read_subjects", "gmail.send"]` for provider `gmail` -- returns deduplicated union of required scopes
- Resolve a capability that doesn't belong to the given provider -- returns an error
- Resolve empty capabilities list -- returns empty scopes, no error
- Resolve capabilities that share the same underlying scope -- verify deduplication (scope appears once, not twice)

**DefaultScopesForProvider:**
- Populate with Gmail scope options (some marked default, some not) -- returns only the scopes marked default
- Provider with no default scopes -- returns empty slice

**Thread safety:**
- Concurrent reads while a write/populate is in progress -- no data races (run with `-race`)

### Backend: `internal/connector/sync.go` -- Capability Sync

Uses a mock ConnectorServiceClient (implement the `ConnectorServiceClient` interface with canned responses) and a test database.

**Happy path:**
- Mock connector returns 3 capabilities -- verify all 3 are UPSERTed into `capability_catalog` with correct `required_scopes`, `source='connector'`, and `last_synced_at` set
- Verify scope_options table is populated from the capabilities' ScopeOption declarations
- Verify CapabilityStore is populated (GetRequiredScopes and GetProviderScopeOptions return expected data)

**Deduplication:**
- Two capabilities declare the same ScopeOption (same provider + scope string) -- verify scope_options table has one row, with the `capabilities` array containing both capability IDs merged
- Sync twice with the same data -- verify no duplicate rows (UPSERT is idempotent)

**Sync with updated data:**
- First sync: capability has description "v1". Second sync: same capability_id with description "v2" -- verify the DB row is updated to "v2"

**Partial failure:**
- Registry has 2 connectors, one returns capabilities, the other returns a gRPC error -- verify the successful connector's capabilities are still synced; the failed one is logged as a warning

### Backend: `internal/connector/executor.go` -- gRPC Execution Router

Uses a mock `ConnectorServiceClient`.

**Execute:**
- Mock returns `ExecuteResponse{result_json: "..."}` -- verify the result JSON is returned correctly
- Mock returns `ExecuteResponse{error: {code: "UPSTREAM_ERROR", ...}}` -- verify the error is propagated with correct code and message
- Mock returns `ExecuteResponse{error: {code: "INVALID_TOKEN"}}` -- verify the executor refreshes the token and retries the call once
- Retry with refreshed token succeeds -- verify updated token is returned for re-encryption
- Retry with refreshed token also returns INVALID_TOKEN -- verify error is propagated to caller
- Context deadline exceeded before mock responds -- verify context.DeadlineExceeded is returned
- Mock returns gRPC Unavailable status -- verify the error is mapped appropriately

### Backend: `internal/execution/handler.go` -- Modified Execution Handler

These are integration-level tests for the modified execution path. Use a test database, mock ConnectorServiceClient, and a populated CapabilityStore.

**Token decryption + gRPC routing:**
- Insert an integration_account with encrypted credentials, call the execution handler -- verify the handler decrypts the token and passes it to the connector via gRPC Execute
- Verify the decrypted token matches the original pre-encryption values

**Backend-managed token refresh:**
- Mock connector returns INVALID_TOKEN, backend refreshes token and retries -- verify the handler re-encrypts the new token and UPDATEs `encrypted_credentials` in the database
- Mock connector returns INVALID_TOKEN, token refresh fails -- verify the handler returns INVALID_TOKEN to the caller

**Scope enforcement via CapabilityStore:**
- Populate store with `gmail.send` requiring scope `gmail.send`. Create an integration_account with only `gmail.readonly` scope. Call execute for `gmail.send` -- verify it returns MISSING_SCOPE error without ever calling the connector
- Same setup but with `gmail.send` scope present -- verify it passes scope check and calls the connector

**Provider routing:**
- Register two connectors (gmail, slack) in the registry. Execute a Gmail capability -- verify the Gmail connector is called, not the Slack connector
- Execute a capability for a provider with no registered connector -- verify it returns UPSTREAM_ERROR

### Shared: `pkg/adapter/` -- Adapter Types

Minimal tests since this package is mostly type definitions, but verify the error interface:

- `ExecutionError` implements the `error` interface
- `ExecutionError.Error()` returns a formatted string containing the code and message

### Backend: `pkg/googleauth/` -- Token Refresh (backend-only)

Uses `httptest.NewServer` to mock Google's token endpoint. This package is used by the backend to refresh tokens when connectors return `INVALID_TOKEN`.

- Mock returns 200 with new access_token -- verify the returned token has the new access token and preserves the original refresh token (Google doesn't always return a new one)
- Mock returns 200 with both new access_token AND new refresh_token -- verify both are captured
- Mock returns 401 (refresh token revoked) -- verify it returns an error
- Mock returns 500 -- verify it returns an error with the status code in the message
- Request includes correct form params: `client_id`, `client_secret`, `refresh_token`, `grant_type=refresh_token`

### Connector Adapters: `connector-gmail/adapter/`

Uses `httptest.NewServer` to mock the Gmail REST API. No gRPC, no protobuf in these tests.

**`gmail.read_subjects`:**
- Mock returns a message list with 2 IDs, then metadata for each -- verify the adapter returns `{"items": [{message_id, subject, from, date}, ...]}` with correct values parsed from headers
- Mock returns an empty message list -- verify the adapter returns `{"items": []}`, not an error
- `query` parameter is passed as the `q` query param to the Gmail API
- `max_results` parameter is passed as `maxResults`

**`gmail.read_body`:**
- Mock returns a message with base64-encoded body -- verify the adapter decodes it correctly
- `message_id` parameter is used in the URL path

**`gmail.send`:**
- Verify the adapter builds a valid RFC 2822 message from `to`, `subject`, `body` params
- Verify the message is base64url-encoded in the POST body
- Mock returns `{id: "msg_123", threadId: "thread_456"}` -- verify the adapter returns both

**`gmail.modify_labels`:**
- Verify `addLabelIds` and `removeLabelIds` are passed in the POST body
- Mock returns 200 -- verify `{"ok": true}` is returned

**`gmail.list_labels`:**
- Mock returns 3 labels -- verify all are returned with id, name, type

**Token expiry detection:**
- Mock returns 401 -- verify the adapter returns `ErrInvalidToken` (the backend handles refresh)
- Mock returns 200 on first call -- verify the adapter returns the result with no error

**Error mapping:**
- Mock returns 429 -- verify `ErrRateLimited` with `Retryable: true`
- Mock returns 500 -- verify `ErrUpstream` with `Retryable: true`
- Mock returns 404 -- verify `ErrNotFound` with `Retryable: false`
- Mock returns 400 -- verify `ErrBadRequest` with `Retryable: false`
- Context cancelled before mock responds -- verify `context.Canceled` passes through (not wrapped in ExecutionError)

**Each adapter (`slack/adapter/`, `calendar/adapter/`) follows the same pattern:** mock the provider's REST API with `httptest`, verify each capability produces correct output, verify error code mapping, verify Slack's `{"ok": false, "error": "..."}` response pattern is correctly detected.

### Connector Shells: `connector-gmail/internal/shell/`

Uses a mock `adapter.Adapter` (implement the interface with canned returns). No real API calls, no `httptest`.

**GetCapabilities:**
- Call GetCapabilities -- verify it returns the expected number of declarations with correct capability_ids, providers, schemas, scopes, and scope_options
- Verify all JSON schema strings are valid JSON (parse them)
- Verify required_scopes is non-empty for every capability

**Execute -- proto-to-adapter translation:**
- Call Execute with valid proto request -- verify the mock adapter receives correct `capability`, `params` (deserialized from JSON), and `Credentials` (mapped from OAuthToken)
- Mock adapter returns `Result{Data: map[...]}` -- verify the shell serializes it to `result_json` and the response has no error

**Execute -- error translation:**
- Mock adapter returns `ExecutionError{Code: ErrUpstream}` -- verify proto response has `ExecuteError{code: "UPSTREAM_ERROR"}` with matching message and retryable flag
- Mock adapter returns `ExecutionError{Code: ErrInvalidToken}` -- verify proto error code is `"INVALID_TOKEN"`
- Mock adapter returns `ExecutionError{Code: ErrRateLimited, Retryable: true}` -- verify proto error has `retryable: true`
- Mock adapter returns a non-ExecutionError (unexpected error) -- verify it's mapped to `"UPSTREAM_ERROR"` with `retryable: false` (defensive fallback)

**Execute -- input validation:**
- Call with nil Token -- verify gRPC InvalidArgument error
- Call with empty AccessToken -- verify gRPC InvalidArgument error
- Call with malformed parameters_json -- verify gRPC InvalidArgument error

### `pkg/registration/` -- Client Library Tests

Covered in the [service-discovery.md](./service-discovery.md) test section (section 11). Included here for completeness -- these tests verify that connectors correctly register, heartbeat, and deregister with the discovery service.

---

## 9. Implementation Checklist

### Shared Infrastructure

1. Add proto definitions (`proto/clawband/connector/v1/connector.proto`), generate Go code
2. Create `pkg/adapter/` -- shared `Adapter` interface, `Credentials`, `Result`, `ExecutionError`
3. Create `pkg/googleauth/` -- Google token refresh helper (used by the backend for token refresh on INVALID_TOKEN, not imported by connectors)
4. Add gRPC deps to backend `go.mod`
5. Add migration 006 (`capability_catalog` columns + `scope_options` table)
6. Add `DiscoveryAddr` field to `internal/config/config.go`
7. Build service discovery microservice (see [service-discovery.md](./service-discovery.md))
8. Build `pkg/registration/` shared library for connector self-registration

### Backend Changes

9. Create `internal/connector/` package (discovery-backed registry, store, sync, executor)
10. Wire registry, sync, Watch, and CapabilityStore into `cmd/server/main.go` startup
11. Replace `executeConnector()` stub in `execution/handler.go` with gRPC routing + token decryption + backend-managed token refresh on INVALID_TOKEN
12. Replace `integrations.CapabilityRequiredScopes` usage in `execution/handler.go` with `CapabilityStore.GetRequiredScopes()`
13. Replace `integrations.ProviderAvailableScopes` usage in `capabilities/handler.go` with `CapabilityStore.GetProviderScopeOptions()`
14. Delete hardcoded `ProviderAvailableScopes`, `CapabilityRequiredScopes`, `ResolveScopesForCapabilities()`, and `DefaultScopesForProvider()` from `scopes.go` -- all call sites use CapabilityStore
15. Update `integrations/handler.go` (`ListProviderScopes`, `ConnectStart`) to read from CapabilityStore

### Connector Services

16. Build Gmail connector (adapter + shell, 5 capabilities calling real Google APIs)
17. Build Slack connector (adapter + shell, 7 capabilities calling Slack Web API)
18. Build Calendar connector (adapter + shell, 5 capabilities calling Google Calendar API)
19. Add `registration.Start()` to each connector's `main.go`
20. Add all services to Docker Compose with `DISCOVERY_ADDR` env vars

### What Stays Unchanged

- OAuth flow (`integrations/handler.go`, `oauth.go`)
- `encrypted_credentials` table and encryption
- Full execution pipeline (steps 1-10, 13-16 in `Execute()`)
- Auth, session, API key middleware
- Grants, billing, usage, jobs, audit handlers
- Frontend (zero changes -- API response shapes are identical)

### What Gets Removed

- `executeConnector()` stub in `execution/handler.go` (lines 438-540)
- Hardcoded `ProviderAvailableScopes` map in `scopes.go` (lines 13-122)
- Hardcoded `CapabilityRequiredScopes` map in `scopes.go` (lines 125-148)
- `ResolveScopesForCapabilities()` and `DefaultScopesForProvider()` from `scopes.go`
- Seed INSERT statements in migrations 001 and 005 become no-ops (sync overwrites them)

---

## 10. Error Handling

### Connector unavailable at startup

- Log a warning, do not crash
- Mark connector as unavailable in the registry
- Use existing `capability_catalog` rows from DB (from previous sync or seed data)
- Retry connection in background with exponential backoff
- When connector becomes available, sync capabilities

### Connector unavailable during execution

- gRPC `Unavailable` maps to `UPSTREAM_ERROR` with `retryable: true`
- Existing error handling in `Execute()` already handles this pattern

### Token expired during execution

- Connector returns `ExecuteError{code: "INVALID_TOKEN"}`
- Backend attempts token refresh using stored refresh token and OAuth credentials
- If refresh succeeds: re-encrypt and store new token, retry the connector call once
- If refresh fails or retry also returns INVALID_TOKEN: return error indicating the integration needs reconnection

---

## 11. Adding a New Integration

With this architecture, adding a new integration (e.g. GitHub, Jira, Linear) requires:

1. **Create adapter** in `connector-<provider>/adapter/` implementing `pkg/adapter.Adapter` (pure provider API logic, own Go module)
2. **Create shell** in `connector-<provider>/internal/shell/` (gRPC translation + capability declarations)
3. **Wire `main.go`** in `connector-<provider>/cmd/server/` (create adapter, wrap in shell, add `registration.Start()`, start gRPC)
4. **Deploy** with `DISCOVERY_ADDR` env var -- the backend discovers it automatically via the Watch stream
5. **Add OAuth config** to backend if needed (client ID/secret for the new provider)
6. **Add OAuth exchange function** to `integrations/oauth.go` for the new provider

Zero changes needed to:
- Backend config (no new env vars, no restart)
- The execution pipeline
- The grants system
- The capability catalog (auto-synced from connector on discovery)
- The scope selection UI (auto-synced)
- The frontend
