# Connector Microservice Build Guide

Companion to [grpc-connector-microservices.md](./grpc-connector-microservices.md), which defines the system-level architecture. This spec covers the internal design of each connector microservice: how to structure, build, and test them.

## Independence Requirement

Each connector is a **standalone, independently deployable service** with its own repository. Connectors can be written in **any language with gRPC support** -- Go, Python, JavaScript/TypeScript, Rust, Java, etc. The only hard contract is the `ConnectorService` proto definition.

**MANDATORY: Use Shared Connector Packages.** Every connector MUST use the official shared package for its language to implement the gRPC shell (port) layer. The shell handles proto translation, error mapping, input validation, service discovery registration, health checks, and graceful shutdown. **You MUST NOT reimplement any of this yourself.** The shared packages are:

| Language | Package | Repository | Install |
|----------|---------|------------|---------|
| Go | `connector-golang` | `github.com/clawband/connector-golang` | `go get github.com/clawband/connector-golang` |
| Python | `clawband-connector` | `github.com/clawband/connector-python` | `pip install git+https://github.com/clawband/connector-python.git` |
| JavaScript | `@clawband/connector` | `github.com/clawband/connector-js` | `npm install github:clawband/connector-js` |

These packages contain the adapter interface/types, the complete gRPC shell implementation, the service discovery registration client, and pre-generated proto stubs. Connector authors ONLY write the adapter (provider API logic) and capability declarations. See sections 12 and 13 for Python/JavaScript details.

Proto definitions live in the main ClawBand repo at `github.com/clawband/clawband/proto/`. Generated Go stubs are available via `github.com/clawband/clawband/gen/go/`.

All connectors can be built, tested, versioned, and deployed independently.

This matters for two reasons:
1. **Reuse.** The adapter layer (pure provider API logic) should be usable in other projects that have nothing to do with ClawBand. Coupling it to the backend's repo structure prevents that.
2. **Deployment.** In production, each connector runs as its own container/process. A shared repo structure with the backend creates unnecessary build context, dependency bloat, and CI coupling.

## Core Design Principle: Adapter / Shell Separation

Each connector has two layers with a clean boundary between them:

```
┌─────────────────────────────────────────────┐
│  gRPC Shell                                 │
│  - Implements ConnectorService proto        │
│  - Translates protobuf <-> adapter types    │
│  - Declares capabilities for GetCapabilities│
│  - Owns gRPC server lifecycle               │
│  - Returns errors to backend for handling    │
│                                             │
│  ┌───────────────────────────────────────┐  │
│  │  Provider Adapter                     │  │
│  │  - Pure business logic library          │  │
│  │  - Knows only the external service    │  │
│  │  - No protobuf, no gRPC imports       │  │
│  │  - Accepts plain native types + token   │  │
│  │  - Returns plain native types + errors  │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

**Why this matters:**

- **ClawBand's proto evolves faster than provider APIs.** When the `ConnectorService` contract changes (new fields, new RPCs, error code conventions), you update the shell across all connectors without touching any provider-specific logic.
- **Provider adapters are independently testable.** You can integration-test a Gmail adapter against the real API without spinning up gRPC. You can unit-test with HTTP mocks without any protobuf in the test.
- **Adapters are reusable.** If ClawBand later needs a CLI tool, a webhook handler, or a different transport, the adapter works unchanged. Adapters can also be written in a different language than the shell if a provider's best SDK is in Python or JavaScript.
- **Onboarding is simpler.** Someone building a new connector only needs to implement the adapter interface. The shell is copy-paste boilerplate from an existing connector.

---

## 1. Provider Adapter Layer

### The Adapter Interface

In Go, each adapter implements the `Adapter` interface from the shared `pkg/adapter` package. In other languages, adapters follow the same convention using native idioms (a Python class, a JavaScript object with an `execute` method). The adapter contract is NOT part of the proto-generated code -- it's an internal boundary within each connector.

```go
// pkg/adapter/adapter.go
package adapter

import "context"

// Result is the output of a capability execution.
type Result struct {
    Data interface{} // Will be JSON-marshaled by the shell
}

// Credentials holds the OAuth token passed by the shell.
type Credentials struct {
    AccessToken  string
    TokenType    string
}

// Error codes returned by adapters. The shell maps these to proto error codes.
type ErrorCode string

const (
    ErrUpstream     ErrorCode = "UPSTREAM_ERROR"     // Provider returned an error
    ErrInvalidToken ErrorCode = "INVALID_TOKEN"      // Token expired or revoked (backend handles refresh)
    ErrRateLimited  ErrorCode = "RATE_LIMITED"        // Provider rate limit hit
    ErrBadRequest   ErrorCode = "BAD_REQUEST"         // Parameters were valid per schema but rejected by provider
    ErrNotFound     ErrorCode = "NOT_FOUND"           // Requested resource doesn't exist at provider
)

// ExecutionError is returned by adapters when the provider call fails.
// It carries structured information the shell can translate to the proto error.
type ExecutionError struct {
    Code      ErrorCode
    Message   string
    Retryable bool
}

func (e *ExecutionError) Error() string { return string(e.Code) + ": " + e.Message }

// Adapter is the interface each provider adapter must implement.
type Adapter interface {
    // Execute runs a capability with the given parameters and credentials.
    // Errors should be *ExecutionError for provider-level failures.
    // Context cancellation/deadline is respected.
    Execute(ctx context.Context, capability string, params map[string]interface{}, creds Credentials) (*Result, error)
}
```

### What the Adapter Knows

- The external service's REST/GraphQL/WebSocket API
- How to authenticate requests (Bearer token, API key header, etc.)
- How to map capability names to API calls
- How to parse responses into native types
- How to detect expired tokens (returns ErrInvalidToken, backend handles refresh)
- How to detect rate limits and transient errors

### What the Adapter Does NOT Know

- Protobuf message types
- gRPC status codes
- ClawBand's capability catalog schema
- How capabilities are declared or synced
- Anything about the ConnectorService proto contract

### Adapter Implementation Pattern

```go
// connector-gmail/adapter/adapter.go
package adapter

import (
    "context"
    "net/http"

    sharedadapter "github.com/clawband/connector-golang/adapter"
)

type GmailAdapter struct {
    httpClient *http.Client
}

type Config struct{}

func New(cfg Config) *GmailAdapter {
    return &GmailAdapter{
        httpClient: &http.Client{},
    }
}

func (a *GmailAdapter) Execute(ctx context.Context, capability string, params map[string]interface{}, creds sharedadapter.Credentials) (*sharedadapter.Result, error) {
    switch capability {
    case "gmail.read_subjects":
        return a.readSubjects(ctx, params, creds)
    case "gmail.read_body":
        return a.readBody(ctx, params, creds)
    case "gmail.send":
        return a.send(ctx, params, creds)
    case "gmail.modify_labels":
        return a.modifyLabels(ctx, params, creds)
    case "gmail.list_labels":
        return a.listLabels(ctx, params, creds)
    default:
        return nil, &sharedadapter.ExecutionError{
            Code:    sharedadapter.ErrBadRequest,
            Message: "unknown capability: " + capability,
        }
    }
}
```

### HTTP Request Helper

If the provider returns 401, the adapter returns `ErrInvalidToken`. The backend handles token refresh and retries the call.

```go
// connector-gmail/adapter/api.go
package adapter

import (
    "context"
    "io"
    "net/http"

    sharedadapter "github.com/clawband/connector-golang/adapter"
)

// doRequest makes an authenticated API call. Returns ErrInvalidToken on 401
// so the backend can refresh the token and retry.
func (a *GmailAdapter) doRequest(ctx context.Context, req *http.Request, creds sharedadapter.Credentials) ([]byte, error) {
    req.Header.Set("Authorization", "Bearer "+creds.AccessToken)

    resp, err := a.httpClient.Do(req.WithContext(ctx))
    if err != nil {
        return nil, &sharedadapter.ExecutionError{
            Code: sharedadapter.ErrUpstream, Message: err.Error(), Retryable: true,
        }
    }
    defer resp.Body.Close()

    if resp.StatusCode == http.StatusUnauthorized {
        return nil, &sharedadapter.ExecutionError{
            Code: sharedadapter.ErrInvalidToken, Message: "token expired or revoked",
        }
    }

    return a.readResponse(resp)
}
```

Slack bot tokens don't expire, so the Slack adapter's `doRequest` is identical but will not encounter token expiry.

---

## 2. gRPC Shell Layer (Go Reference)

### Responsibilities

1. **Implements `ConnectorService`** from the proto contract
2. **Declares capabilities** for `GetCapabilities` (schemas, scopes, descriptions)
3. **Translates** between proto types and adapter types
4. **Maps** adapter errors to proto `ExecuteError`
5. **Manages** the gRPC server lifecycle
6. **Passes through** context (deadline, cancellation) to the adapter

### Shell Implementation Pattern

```go
// connector-gmail/internal/shell/server.go
package shell

import (
    "context"
    "encoding/json"

    "github.com/clawband/connector-gmail/adapter"
    sharedadapter "github.com/clawband/connector-golang/adapter"
    connectorv1 "github.com/clawband/clawband/proto/connector/v1"
    "google.golang.org/grpc/codes"
    "google.golang.org/grpc/status"
)

type Server struct {
    connectorv1.UnimplementedConnectorServiceServer
    adapter      sharedadapter.Adapter
    capabilities []*connectorv1.CapabilityDeclaration
}

func NewServer(a sharedadapter.Adapter) *Server {
    return &Server{
        adapter:      a,
        capabilities: declareCapabilities(),
    }
}

func (s *Server) GetCapabilities(ctx context.Context, req *connectorv1.GetCapabilitiesRequest) (*connectorv1.GetCapabilitiesResponse, error) {
    return &connectorv1.GetCapabilitiesResponse{Capabilities: s.capabilities}, nil
}

func (s *Server) Execute(ctx context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
    // 1. Translate proto -> adapter types
    var params map[string]interface{}
    if err := json.Unmarshal([]byte(req.ParametersJson), &params); err != nil {
        return nil, status.Errorf(codes.InvalidArgument, "invalid parameters: %v", err)
    }

    if req.Token == nil || req.Token.AccessToken == "" {
        return nil, status.Error(codes.InvalidArgument, "missing OAuth token")
    }

    creds := sharedadapter.Credentials{
        AccessToken: req.Token.AccessToken,
        TokenType:   req.Token.TokenType,
    }

    // 2. Call the adapter
    result, err := s.adapter.Execute(ctx, req.Capability, params, creds)

    // 3. Translate adapter result -> proto response
    if err != nil {
        return s.translateError(err), nil
    }

    resultJSON, err := json.Marshal(result.Data)
    if err != nil {
        return nil, status.Errorf(codes.Internal, "failed to marshal result: %v", err)
    }

    return &connectorv1.ExecuteResponse{
        ResultJson: string(resultJSON),
    }, nil
}

// translateError maps adapter errors to proto ExecuteError.
// This is the ONLY place where adapter error codes become proto error codes.
func (s *Server) translateError(err error) *connectorv1.ExecuteResponse {
    execErr, ok := err.(*sharedadapter.ExecutionError)
    if !ok {
        // Unexpected error -- treat as non-retryable upstream failure
        return &connectorv1.ExecuteResponse{
            Error: &connectorv1.ExecuteError{
                Code:      "UPSTREAM_ERROR",
                Message:   err.Error(),
                Retryable: false,
            },
        }
    }

    return &connectorv1.ExecuteResponse{
        Error: &connectorv1.ExecuteError{
            Code:      string(execErr.Code),
            Message:   execErr.Message,
            Retryable: execErr.Retryable,
        },
    }
}
```

### Capability Declarations

Capability declarations live in the shell layer because they use proto types and describe the contract with the backend (schemas, scopes, etc.). The adapter doesn't need to know about them.

```go
// connector-gmail/internal/shell/capabilities.go
package shell

import connectorv1 "github.com/clawband/clawband/proto/connector/v1"

const version = "0.1.0"

func declareCapabilities() []*connectorv1.CapabilityDeclaration {
    return []*connectorv1.CapabilityDeclaration{
        {
            CapabilityId: "gmail.read_subjects",
            Provider:     "gmail",
            Description:  "Read email subject lines and metadata",
            ParameterSchemaJson: `{
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Gmail search query (e.g. 'is:unread from:boss')"},
                    "max_results": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10}
                }
            }`,
            RequiredScopes:     []string{"https://www.googleapis.com/auth/gmail.readonly"},
            ScopeOptions: []*connectorv1.ScopeOption{
                {
                    Scope:        "https://www.googleapis.com/auth/gmail.readonly",
                    Label:        "Read emails (subjects, metadata, body)",
                    Capabilities: []string{"gmail.read_subjects", "gmail.read_body"},
                    Default:      true,
                },
            },
        },
        // ... remaining capabilities
    }
}
```

### Entry Point

The `main.go` wires the two layers together and registers with service discovery:

```go
// connector-gmail/cmd/server/main.go
package main

import (
    "context"
    "fmt"
    "log"
    "net"
    "os"

    gmailadapter "github.com/clawband/connector-gmail/adapter"
    "github.com/clawband/connector-gmail/internal/shell"
    "github.com/clawband/connector-golang/registration"
    connectorv1 "github.com/clawband/clawband/proto/connector/v1"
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

    // 3. Wrap adapter in the gRPC shell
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

---

## 3. Project Structure (Go)

Each connector is its own standalone project. Shared packages are published in separate repos and imported as dependencies. **Do not copy or reimplement shared package code.**

### Shared Packages (separate repos)

```
# github.com/clawband/connector-golang — Go shared connector package
connector-golang/
    adapter/
      adapter.go             # Adapter interface, Credentials, Result,
                             # ExecutionError, ErrorCode constants
    registration/
      registration.go        # Service discovery self-registration client
    go.mod

# github.com/clawband/clawband — Main repo (proto definitions + generated stubs)
clawband/
    proto/
      clawband/connector/v1/connector.proto
      clawband/discovery/v1/discovery.proto
    gen/go/
      clawband/connector/v1/
        connector.pb.go      # generated
        connector_grpc.pb.go # generated
      clawband/discovery/v1/
        discovery.pb.go      # generated
        discovery_grpc.pb.go # generated
      go.mod

# github.com/clawband/connector-python — Python shared connector package
# github.com/clawband/connector-js — JavaScript shared connector package
```

### Connector Projects (each its own repo/module)

Each connector is a self-contained project. It imports the shared packages as versioned dependencies.

```
# connector-gmail (github.com/clawband/connector-gmail)
connector-gmail/
    adapter/
      adapter.go           # GmailAdapter implementing pkg/adapter.Adapter
      api.go               # HTTP helpers: doRequest, readResponse
      read_subjects.go     # gmail.read_subjects implementation
      read_body.go         # gmail.read_body implementation
      send.go              # gmail.send implementation
      modify_labels.go     # gmail.modify_labels implementation
      list_labels.go       # gmail.list_labels implementation
    internal/shell/
      server.go            # gRPC ConnectorService implementation
      capabilities.go      # CapabilityDeclaration definitions
    cmd/server/
      main.go              # Entry point: creates adapter, wraps in shell
    Dockerfile
    go.mod                 # Imports connector-golang, clawband/proto

# connector-slack (github.com/clawband/connector-slack)
connector-slack/
    adapter/
      adapter.go           # SlackAdapter
      api.go               # HTTP helpers (no token refresh needed)
      send_message.go
      list_channels.go
      read_history.go
      list_users.go
      add_reaction.go
      list_files.go
      upload_file.go
    internal/shell/
      server.go
      capabilities.go
    cmd/server/
      main.go
    Dockerfile
    go.mod                 # Imports connector-golang, clawband/proto

# connector-calendar (github.com/clawband/connector-calendar)
connector-calendar/
    adapter/
      adapter.go           # CalendarAdapter
      api.go               # HTTP helpers: doRequest, readResponse
      read_events.go
      create_event.go
      update_event.go
      delete_event.go
      freebusy.go
    internal/shell/
      server.go
      capabilities.go
    cmd/server/
      main.go
    Dockerfile
    go.mod                 # Imports connector-golang, clawband/proto
```

### Dependency Graph

```
connector-gmail/
    ├── adapter/              (provider-specific, implements connector-golang/adapter.Adapter)
    │   └── connector-golang/adapter  (shared interface + types -- imported as dependency)
    ├── internal/shell/       (gRPC, implements proto ConnectorService)
    │   ├── clawband/proto    (generated protobuf types -- imported as dependency)
    │   └── connector-golang/adapter  (shared types for translation -- imported as dependency)
    └── cmd/server/main.go
        └── connector-golang/registration  (service discovery -- imported as dependency)
```

The adapter imports only `connector-golang/adapter`. It never imports `proto/` or `internal/shell/`.
The shell imports both `connector-golang/adapter` (for type translation) and `clawband/proto` (for gRPC).
None of these import anything from `src/backend/`.

---

## 4. Shared Packages

> **CRITICAL: You MUST use the shared packages below. Do NOT reimplement the gRPC shell, error types, service discovery registration, or proto translation yourself. These packages exist specifically so that every connector uses identical, tested infrastructure code. If you write your own gRPC server setup, proto translation, error mapping, or registration logic, your connector WILL be rejected.**

Shared packages eliminate boilerplate across connectors. Each supported language has its own published package containing error types, the gRPC shell (proto translation + error mapping), and the service discovery registration client. Connector authors ONLY write the adapter (provider logic) and capability declarations.

| Language | Package | Repository | Install |
|---|---|---|---|
| Go | `connector-golang` | `github.com/clawband/connector-golang` | `go get github.com/clawband/connector-golang` |
| Python | `clawband-connector` | `github.com/clawband/connector-python` | `pip install git+https://github.com/clawband/connector-python.git` |
| JavaScript | `@clawband/connector` | `github.com/clawband/connector-js` | `npm install github:clawband/connector-js` |

### Go: `connector-golang`

Single module containing the adapter interface, types, registration client, and shell utilities.

**`connector-golang/adapter`** contains:
- `Adapter` interface
- `Credentials`, `Result` structs
- `ExecutionError` with `ErrorCode` constants

**`connector-golang/registration`** contains:
- `Start()` function that registers, heartbeats, and deregisters with the discovery service

Proto stubs for the `ConnectorService` and `DiscoveryService` are in `github.com/clawband/clawband/gen/go/`.

The Go shell (`internal/shell/server.go`) is copy-paste boilerplate -- identical across all Go connectors. See section 2 for the full reference implementation.

### Python: `clawband-connector`

Published as a pip package. Contains everything a Python connector needs except the adapter and capabilities:

- **`ExecutionError`** and error code constants (`UPSTREAM_ERROR`, `INVALID_TOKEN`, etc.)
- **`ConnectorServicer`** -- complete gRPC shell (proto translation, error mapping, input validation). Identical to the Go shell's logic.
- **`start_registration()`** -- service discovery heartbeat client
- **`serve()`** -- convenience entry point that wires gRPC server, health check, registration, and graceful shutdown
- **Pre-generated proto stubs** for `ConnectorService` and `DiscoveryService`

A Python connector author never touches protobuf types or gRPC server code. They write an adapter class, declare capabilities as plain dicts, and call `serve()`. See section 12 for complete details.

### JavaScript: `@clawband/connector`

Published as an npm package. Same scope as the Python package:

- **`ExecutionError`** and `ErrorCodes` constants
- **`createConnectorService()`** -- gRPC service factory (proto translation, error mapping)
- **`startRegistration()`** -- service discovery heartbeat client
- **`createServer()`** -- convenience entry point that wires gRPC server, health check, registration, and graceful shutdown
- **Pre-generated proto stubs** for `ConnectorService` and `DiscoveryService`

A JavaScript connector author writes an adapter class, declares capabilities as plain objects, and calls `createServer()`. See section 13 for complete details.

### What Each Connector Author Writes (Any Language)

Regardless of language, a connector author creates exactly three things:

1. **Adapter** -- a class/module with an `execute(capability, params, credentials)` method that calls the provider API. This is the only provider-specific code.
2. **Capability declarations** -- data describing what the connector can do (schemas, scopes, descriptions). In Go, these are proto struct literals. In Python/JS, these are plain dicts/objects that the package converts to proto messages.
3. **Entry point** -- ~10 lines wiring the adapter and capabilities into the shared shell and starting the server.

---

## 4a. Shared Helper Modules (Optional but Recommended)

Beyond the gRPC shell, the shared packages also provide helpers for the patterns every adapter ends up implementing. Use these instead of hand-rolling auth, retry, signature verification, or fixture loading -- they are tested centrally and behave identically across connectors.

| Helper | Python | Go |
|---|---|---|
| HTTP client with retry/error mapping | `from clawband_connector import HTTPClient` | `connector-wrappers/golang/httpclient` |
| OAuth 2.0 token holder + auto-refresh | `from clawband_connector import OAuth2Client, OAuth2Token, from_credentials` | `connector-wrappers/golang/oauth` |
| Webhook signature verification (Stripe, GitHub, Slack, generic HMAC) | `from clawband_connector.webhooks import verify_stripe, verify_github, verify_slack, verify_hmac` | `connector-wrappers/golang/webhooks` |
| Microsoft Graph client (auth + delta + pagination) | `from clawband_connector.microsoft_graph import GraphClient, graph_client_from_credentials` | `connector-wrappers/golang/msgraph` |
| Test fixtures + canned HTTP servers | `from clawband_connector.testing import load_fixture, FakeResponse, fake_session` | `connector-wrappers/golang/connectortest` |

### `HTTPClient` -- structured retry + error mapping

Wraps `requests.Session` (Python) / `net/http` (Go) and maps response codes to `ExecutionError`:

- 401 / 403 -> `INVALID_TOKEN`
- 404 -> `NOT_FOUND`
- 429 -> `RATE_LIMITED` (retryable)
- 4xx (other) -> `BAD_REQUEST`
- 5xx -> `UPSTREAM_ERROR` (retryable)
- network errors -> `UPSTREAM_ERROR` (retryable)

Honors `Retry-After`. Exponential backoff with jitter, capped by `backoff_max`. Subclass / configure for provider-specific 4xx body parsing (e.g. Plaid's `error_code`).

```python
from clawband_connector import HTTPClient


class FooAdapter:
    def __init__(self):
        self.http = HTTPClient(base_url="https://api.foo.com")

    def list_things(self, creds):
        return self.http.get_json(
            "/v1/things", headers={"Authorization": f"Bearer {creds['access_token']}"}
        )
```

### `OAuth2Client` -- refresh-on-expiry

Wraps an access/refresh token pair. Refreshes via standard `refresh_token` grant when `token_endpoint` is configured, or via a custom callback for non-standard flows. Thread/goroutine-safe -- shared across gRPC workers safely.

```python
from clawband_connector import OAuth2Client, from_credentials

oauth = OAuth2Client(
    token=from_credentials(creds),
    token_endpoint="https://oauth.foo.com/token",
    client_id=os.environ["FOO_CLIENT_ID"],
    client_secret=os.environ["FOO_CLIENT_SECRET"],
)
resp = http.get("/v1/me", headers=oauth.auth_header())
```

### `webhooks` -- signature verification

Constant-time HMAC verification with provider-specific helpers. `verify_stripe`, `verify_github`, `verify_slack` handle each provider's quirks (timestamp tolerance, prefix conventions). `verify_hmac` covers ad-hoc HMAC patterns.

### `microsoft_graph` -- Wave 1 connectors

Pre-wired client for Outlook mail/calendar, OneDrive, Outlook contacts, and Teams. Adds bearer auth, the `Prefer: IdType="ImmutableId"` header (Graph IDs rotate on move/copy without it), `outlook.timezone` Prefer support, `@odata.nextLink` pagination via `iter_pages` / `iter_items`, and `@odata.deltaLink` change tracking via `delta`.

```python
from clawband_connector.microsoft_graph import graph_client_from_credentials

graph = graph_client_from_credentials(
    credentials=creds,
    client_id=os.environ["MS_CLIENT_ID"],
    client_secret=os.environ["MS_CLIENT_SECRET"],
)
for msg in graph.iter_items("/me/messages"):
    process(msg)

# Incremental sync:
items, next_delta = graph.delta("/me/messages/delta")
# persist next_delta; pass it on the next sync
```

### `testing` -- fixtures + canned servers

Convention: each connector has a `fixtures/` directory next to its tests with recorded provider responses. `load_fixture(__file__, "list_things.json")` reads them. `FakeResponse` + `fake_session` (Python) or `SequenceServer` / `RoutedServer` (Go) drive `HTTPClient` / `GraphClient` without touching the network.

```python
from clawband_connector.testing import load_fixture, FakeResponse, fake_session


def test_list_things():
    body = load_fixture(__file__, "list_things.json")
    session = fake_session([FakeResponse(200, json_body=body)])
    adapter = FooAdapter(http=HTTPClient("https://api.foo.com", session=session))
    assert adapter.list_things({"access_token": "x"}) == body
```

These helpers are **optional** -- existing connectors that hand-rolled their HTTP layer continue to work. New connectors should use them; they shrink each adapter by ~100 LOC and unify error semantics across the platform.

---

## 5. Capability Implementation Pattern (Go Reference)

Each capability maps to one file in the adapter package. Here's the complete pattern using `gmail.read_subjects` as the reference:

```go
// connector-gmail/adapter/read_subjects.go
package adapter

import (
    "context"
    "encoding/json"
    "fmt"
    "net/http"
    "net/url"

    sharedadapter "github.com/clawband/connector-golang/adapter"
)

type readSubjectsParams struct {
    Query      string `json:"query"`
    MaxResults int    `json:"max_results"`
}

type messageHeader struct {
    MessageID string `json:"message_id"`
    Subject   string `json:"subject"`
    From      string `json:"from"`
    Date      string `json:"date"`
}

func (a *GmailAdapter) readSubjects(ctx context.Context, params map[string]interface{}, creds sharedadapter.Credentials) (*sharedadapter.Result, error) {
    // 1. Extract parameters (already validated against schema by the backend)
    p := readSubjectsParams{MaxResults: 10}
    if v, ok := params["query"].(string); ok {
        p.Query = v
    }
    if v, ok := params["max_results"].(float64); ok {
        p.MaxResults = int(v)
    }

    // 2. List message IDs
    listURL := fmt.Sprintf(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages?maxResults=%d",
        p.MaxResults,
    )
    if p.Query != "" {
        listURL += "&q=" + url.QueryEscape(p.Query)
    }

    req, _ := http.NewRequestWithContext(ctx, "GET", listURL, nil)
    body, err := a.doRequest(ctx, req, creds)
    if err != nil {
        return nil, err
    }

    var listResp struct {
        Messages []struct {
            ID string `json:"id"`
        } `json:"messages"`
    }
    if err := json.Unmarshal(body, &listResp); err != nil {
        return nil, &sharedadapter.ExecutionError{
            Code: sharedadapter.ErrUpstream, Message: "failed to parse message list",
        }
    }

    // 3. Batch fetch metadata for each message
    var items []messageHeader
    for _, msg := range listResp.Messages {
        metaURL := fmt.Sprintf(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/%s?format=metadata&metadataHeaders=Subject&metadataHeaders=From&metadataHeaders=Date",
            msg.ID,
        )
        req, _ := http.NewRequestWithContext(ctx, "GET", metaURL, nil)
        body, err := a.doRequest(ctx, req, creds)
        if err != nil {
            continue // skip individual failures
        }

        header := parseMessageHeaders(msg.ID, body)
        items = append(items, header)
    }

    // 4. Return plain Go types -- no protobuf here
    return &sharedadapter.Result{
        Data: map[string]interface{}{
            "items": items,
        },
    }, nil
}
```

### Pattern Summary

1. **Parse params** from `map[string]interface{}` into a typed struct. Parameters are already validated against the JSON schema by the backend before the gRPC call reaches the connector.
2. **Make API calls** using the adapter's `doRequest` helper (returns `ErrInvalidToken` on 401).
3. **Parse responses** into Go structs.
4. **Return `Result`** with plain Go data.
5. **Return `ExecutionError`** for provider-level failures with the appropriate error code.

---

## 6. Error Handling

### Error Flow

```
Provider API  -->  Adapter (Go error)  -->  Shell (proto error)  -->  Backend (HTTP error)
  401              ErrInvalidToken          INVALID_TOKEN             Backend refreshes token + retries
  429              ErrRateLimited           RATE_LIMITED              429 to API consumer
  500              ErrUpstream              UPSTREAM_ERROR            "Provider error"
  404              ErrNotFound              NOT_FOUND                 "Resource not found"
  timeout          context.DeadlineExceeded (no translation needed -- gRPC propagates)
```

### Adapter Error Rules

- Always return `*ExecutionError` for provider-level failures, not raw `error`
- Set `Retryable: true` for transient failures (429s, 500s, network errors)
- Set `Retryable: false` for permanent failures (401s, 400s, 404s)
- Let `context.DeadlineExceeded` and `context.Canceled` pass through unwrapped -- gRPC handles these natively

### Shell Translation Rules

The shell's `translateError` method (shown in section 2) is the single point where adapter errors become proto errors. Rules:

| Adapter error | Proto `ExecuteError.code` |
|---|---|
| `ErrUpstream` | `"UPSTREAM_ERROR"` |
| `ErrInvalidToken` | `"INVALID_TOKEN"` |
| `ErrRateLimited` | `"RATE_LIMITED"` |
| `ErrBadRequest` | `"BAD_REQUEST"` |
| `ErrNotFound` | `"NOT_FOUND"` |
| Non-`ExecutionError` | `"UPSTREAM_ERROR"` (defensive) |

When ClawBand adds new error codes to the proto, you update this mapping in the shell layer across all connectors. The adapters don't change.

---

## 7. Testing Strategy (Go)

### Adapter Tests (unit + integration)

The adapter layer is testable without any gRPC:

```go
// connector-gmail/adapter/adapter_test.go
package adapter_test

import (
    "context"
    "net/http"
    "net/http/httptest"
    "testing"

    gmailadapter "github.com/clawband/connector-gmail/adapter"
    "github.com/clawband/connector-golang/adapter"
)

func TestReadSubjects(t *testing.T) {
    // Mock the Gmail API
    server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        switch {
        case r.URL.Path == "/gmail/v1/users/me/messages" && r.Method == "GET":
            w.Write([]byte(`{"messages": [{"id": "msg1"}]}`))
        case r.URL.Path == "/gmail/v1/users/me/messages/msg1" && r.Method == "GET":
            w.Write([]byte(`{"id": "msg1", "payload": {"headers": [
                {"name": "Subject", "value": "Test email"},
                {"name": "From", "value": "sender@example.com"},
                {"name": "Date", "value": "2026-01-01T00:00:00Z"}
            ]}}`))
        }
    }))
    defer server.Close()

    a := gmailadapter.New(gmailadapter.Config{
        BaseURL: server.URL, // Override for testing
    })

    result, err := a.Execute(ctx, "gmail.read_subjects", map[string]interface{}{
        "max_results": float64(5),
    }, adapter.Credentials{AccessToken: "test-token"})

    if err != nil {
        t.Fatalf("unexpected error: %v", err)
    }
    // Assert result.Data shape...
}
```

To support testing, each adapter should accept an optional `BaseURL` in its config. Default to the real API URL; override to the httptest server in tests.

### Shell Tests

Test the translation logic in isolation:

```go
// connector-gmail/internal/shell/server_test.go
package shell_test

// Test that translateError maps adapter errors correctly
// Test that Execute properly marshals/unmarshals between proto and adapter types
// Test that GetCapabilities returns the expected declarations
// Test that a 401 response from the mock API results in ErrInvalidToken being returned
```

### Integration Tests

Run against real provider APIs with test OAuth tokens. These live outside CI (they require real credentials) but are critical for validating each connector before release:

```go
// connector-gmail/adapter/integration_test.go
//go:build integration

package adapter_test

// Uses real Gmail API with test account credentials from env vars
// Tests each capability end-to-end
```

---

## 8. Go Module Structure

Each connector and shared package is its own Go module with its own versioning. They are independent projects that reference each other through published module versions, not local file paths.

```
# Shared Go connector package (adapter + registration)
module github.com/clawband/connector-golang
go 1.24
require (
    github.com/clawband/clawband/gen/go v0.1.0
    google.golang.org/grpc
)

# Proto-generated Go code (connector + discovery stubs)
module github.com/clawband/clawband/gen/go
go 1.24
require (
    google.golang.org/grpc
    google.golang.org/protobuf
)

# Gmail connector -- standalone service
module github.com/clawband/connector-gmail
go 1.24
require (
    github.com/clawband/connector-golang v0.1.0
    github.com/clawband/clawband/gen/go v0.1.0
    google.golang.org/grpc
)

# Slack connector -- standalone service
module github.com/clawband/connector-slack
go 1.24
require (
    github.com/clawband/connector-golang v0.1.0
    github.com/clawband/clawband/gen/go v0.1.0
    google.golang.org/grpc
)
```

### Local Development

If developing multiple connectors and shared packages in a single workspace, use `go.work` to resolve local copies instead of published versions:

```
// go.work (developer's machine only, not committed)
go 1.24

use (
    ./connector-golang
    ./connector-gmail
    ./connector-slack
    ./connector-calendar
)
```

This is a convenience for local development only. CI builds and production containers always resolve dependencies from published module versions. The `go.work` file should not be committed to any individual connector's repo.

---

## 9. Building a New Connector (Step-by-Step)

When adding a new integration (e.g. GitHub), you create a new standalone project in any language with gRPC support. No backend code changes are required for the connector itself -- the backend discovers it automatically via [service discovery](./service-discovery.md). Choose Go if you want the convenience of `connector-golang`. Choose Python or JavaScript if the provider's best SDK is in that language (see sections 12 and 13 for complete templates). **Regardless of language, you MUST use the shared connector package — do not reimplement the gRPC shell yourself.**

### Step 1: Create the project

```
connector-github/
    adapter/
      adapter.go      # GitHubAdapter implementing pkg/adapter.Adapter
      api.go          # HTTP helpers (GitHub uses long-lived tokens, no refresh)
    internal/shell/
      server.go       # Copy from any existing connector, no changes needed
      capabilities.go # Declare GitHub capabilities, schemas, scopes
    cmd/server/
      main.go         # Create adapter, wrap in shell, register with discovery, start gRPC
    Dockerfile
    go.mod            # module github.com/clawband/connector-github
```

Initialize the module:
```
go mod init github.com/clawband/connector-github
go get github.com/clawband/connector-golang
go get github.com/clawband/clawband/gen/go
```

### Step 2: Implement the adapter

Implement `Execute()` with a switch on capability names. Implement each capability as a separate file in `adapter/`. Use `pkg/adapter` types only -- no proto imports.

### Step 3: Write adapter tests

```
connector-github/adapter/
    adapter_test.go # Unit tests with httptest mock server
```

Verify each capability returns the expected `Result.Data` shape and that error cases return the correct `ExecutionError.Code`.

### Step 4: Create the shell

Copy `internal/shell/server.go` from any existing connector -- the adapter interface is the same, so no changes are needed. Update `capabilities.go` to declare the new provider's capabilities, schemas, and scopes.

### Step 5: Wire `main.go`

Create adapter, wrap in shell, add service discovery registration, start gRPC server. Copy from any existing connector's `main.go` and adjust the adapter config:

```go
// Create adapter
a := adapter.New(adapter.Config{})

// Register with service discovery
hostname, _ := os.Hostname()
cancel, _ := registration.Start(ctx, registration.Config{
    DiscoveryAddr: os.Getenv("DISCOVERY_ADDR"),
    ServiceName:   "connector-github",
    ServiceAddr:   fmt.Sprintf("%s:%s", hostname, port),
    Tags:          map[string]string{"provider": "github", "version": "0.1.0", "protocol": "grpc"},
})
defer cancel()

// Wrap in shell and serve
srv := grpc.NewServer()
connectorv1.RegisterConnectorServiceServer(srv, shell.NewServer(a))
```

### Step 6: Add Dockerfile

Copy from any existing connector. They're all identical except the module name.

### Step 7: Deploy

Deploy the container with `DISCOVERY_ADDR` set. The connector registers itself with service discovery, the backend discovers it via its Watch stream, calls `GetCapabilities()`, and syncs the new capabilities. The frontend scope selection UI populates automatically.

**Zero backend changes required.** No config edits, no restarts, no code modifications. The only backend change needed is if the new provider requires OAuth -- in that case, add the OAuth exchange function to `integrations/oauth.go` and the client ID/secret to the backend's env vars.

---

## 10. Updating the gRPC Contract

When the `ConnectorService` proto changes (new fields, new RPCs, renamed error codes):

1. **Update `proto/clawband/connector/v1/connector.proto`**
2. **Regenerate Go code** (`buf generate` or `protoc`)
3. **Update each connector's shell layer** (`internal/shell/server.go` and `capabilities.go`)
4. **Adapter layer is untouched** -- it doesn't import proto types

If the change is additive (new optional field), shells may not even need changes -- the generated code handles zero-value defaults.

If the change affects `pkg/adapter` (new error codes, new fields in `Credentials` or `Result`):

1. **Update `pkg/adapter/adapter.go`**
2. **Update adapter implementations** that need the new functionality
3. **Update shells** to translate the new types

The two-step approach means you can update `pkg/adapter` and all shells first (mechanical change), then update individual adapters as needed (provider-specific logic).

### Multi-Language Regeneration

When the proto changes, regenerate stubs for all languages in use:

- **Go:** `buf generate` or `protoc --go_out=. --go-grpc_out=.`
- **Python:** `python -m grpc_tools.protoc --python_out=. --grpc_python_out=.`
- **JavaScript:** `grpc_tools_node_protoc --js_out=. --grpc_out=.`

Then update each connector's shell layer in its respective language. The adapter layer is untouched regardless of language.

---

## 11. Provider-Specific Notes

### Gmail

- **API style:** REST (googleapis.com)
- **Auth:** Bearer token, tokens expire after ~1 hour
- **Token expiry:** Access tokens expire after ~1 hour. Adapter returns `ErrInvalidToken` on 401; backend handles refresh.
- **Rate limits:** Per-user quotas, 429 responses. Adapter returns `ErrRateLimited`.
- **Batch API:** Gmail supports batch requests (`POST /batch/gmail/v1`). Consider for `read_subjects` when fetching many message headers.

### Google Calendar

- **API style:** REST (googleapis.com)
- **Auth:** Same as Gmail. Returns `ErrInvalidToken` on 401; backend handles refresh.
- **Recurring events:** `read_events` should use `singleEvents=true` to expand recurring events into instances.
- **Time zones:** Calendar API returns times in the calendar's time zone. Normalize to UTC in the adapter before returning.

### Slack

- **API style:** REST (api.slack.com), responses always 200 with `{"ok": false, "error": "..."}` on failure
- **Auth:** Bearer token, bot tokens do not expire. No refresh logic needed.
- **Error detection:** Check `resp.ok` field, not HTTP status. Map `resp.error` strings to appropriate `ErrorCode`.
- **Rate limits:** Slack returns `429` with `Retry-After` header. Adapter returns `ErrRateLimited` with the retry hint in the message.
- **Pagination:** `list_channels`, `list_users`, `list_files` use cursor-based pagination. Accept `cursor` and `limit` parameters.

### Language Choice Guidelines

| Provider SDK ecosystem | Recommended language |
|---|---|
| Strong Go SDK or simple REST API | Go (leverage `pkg/adapter`, shared tooling) |
| Best SDK is Python (e.g. many ML/AI services) | Python |
| Best SDK is JavaScript/TypeScript (e.g. many SaaS APIs) | JavaScript |
| No SDK, just REST | Any -- pick what the implementer knows best |

The backend doesn't care what language a connector is written in. It only sees the gRPC `ConnectorService` contract.

---

## 12. Python Connector Development

Python connectors install the `clawband-connector` package and write only the adapter and capability declarations. The shell, error types, registration client, and proto stubs are provided by the package.

```
pip install git+https://github.com/clawband/connector-python.git requests
```

### What the Connector Author Writes

#### Adapter

The adapter is the only provider-specific code. It's a plain Python class with an `execute` method. Use `ExecutionError` from the package for provider-level failures.

```python
# connector-gmail-py/adapter.py
import requests
from clawband_connector import (
    ExecutionError,
    UPSTREAM_ERROR,
    INVALID_TOKEN,
    RATE_LIMITED,
    NOT_FOUND,
)


class GmailAdapter:
    def __init__(self):
        self.session = requests.Session()
        self.base_url = "https://gmail.googleapis.com/gmail/v1"

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "gmail.read_subjects": self._read_subjects,
            "gmail.read_body": self._read_body,
            "gmail.send": self._send,
            "gmail.modify_labels": self._modify_labels,
            "gmail.list_labels": self._list_labels,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError("BAD_REQUEST", f"unknown capability: {capability}")
        return handler(params, credentials)

    def _do_request(self, method: str, url: str, credentials: dict, **kwargs) -> dict:
        headers = {"Authorization": f"Bearer {credentials['access_token']}"}
        resp = self.session.request(method, url, headers=headers, **kwargs)

        if resp.status_code == 401:
            raise ExecutionError(INVALID_TOKEN, "token expired or revoked")
        if resp.status_code == 429:
            raise ExecutionError(RATE_LIMITED, "rate limit exceeded", retryable=True)
        if resp.status_code >= 500:
            raise ExecutionError(
                UPSTREAM_ERROR, f"server error: {resp.status_code}", retryable=True
            )
        if resp.status_code == 404:
            raise ExecutionError(NOT_FOUND, "resource not found")

        resp.raise_for_status()
        return resp.json()

    def _read_subjects(self, params: dict, credentials: dict) -> dict:
        query_params = {"maxResults": params.get("max_results", 10)}
        if params.get("query"):
            query_params["q"] = params["query"]

        list_resp = self._do_request(
            "GET",
            f"{self.base_url}/users/me/messages",
            credentials,
            params=query_params,
        )

        items = []
        for msg in list_resp.get("messages", []):
            meta = self._do_request(
                "GET",
                f"{self.base_url}/users/me/messages/{msg['id']}",
                credentials,
                params={
                    "format": "metadata",
                    "metadataHeaders": ["Subject", "From", "Date"],
                },
            )
            headers = {
                h["name"]: h["value"]
                for h in meta.get("payload", {}).get("headers", [])
            }
            items.append(
                {
                    "message_id": msg["id"],
                    "subject": headers.get("Subject", ""),
                    "from": headers.get("From", ""),
                    "date": headers.get("Date", ""),
                }
            )

        return {"items": items}

    # ... remaining capability methods follow the same pattern
```

#### Capability Declarations

Capabilities are plain dicts. The package converts them to proto messages internally -- the connector author never imports protobuf.

```python
# connector-gmail-py/capabilities.py
CAPABILITIES = [
    {
        "capability_id": "gmail.read_subjects",
        "provider": "gmail",
        "description": "Read email subject lines and metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Gmail search query"},
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/gmail.readonly"],
        "scope_options": [
            {
                "scope": "https://www.googleapis.com/auth/gmail.readonly",
                "label": "Read emails (subjects, metadata, body)",
                "capabilities": ["gmail.read_subjects", "gmail.read_body"],
                "default": True,
            },
        ],
    },
    # ... remaining capabilities
]
```

#### Entry Point

```python
# connector-gmail-py/main.py
from clawband_connector import serve
from adapter import GmailAdapter
from capabilities import CAPABILITIES

serve(
    adapter=GmailAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-gmail",
    tags={"provider": "gmail", "version": "0.1.0", "protocol": "grpc"},
)
```

That's it. The `serve()` function handles gRPC server creation, health check registration, service discovery registration, hostname resolution, and graceful shutdown. It reads `PORT` and `DISCOVERY_ADDR` from environment variables.

### Project Structure

```
connector-gmail-py/
    adapter.py             # GmailAdapter (provider-specific logic)
    capabilities.py        # Capability declarations (plain dicts)
    main.py                # Entry point (~5 lines)
    requirements.txt       # git+https://github.com/clawband/connector-python.git, requests
    Dockerfile
```

### Dockerfile

```dockerfile
FROM python:3.12-slim
RUN useradd -r -s /bin/false appuser
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
USER appuser
EXPOSE 50051
CMD ["python", "main.py"]
```

No proto generation step -- the `clawband-connector` package includes pre-generated stubs.

### Testing

Only the adapter needs testing. The shell is the package's responsibility.

```python
# connector-gmail-py/test_adapter.py
import pytest
from unittest.mock import patch
from adapter import GmailAdapter
from clawband_connector import ExecutionError, INVALID_TOKEN


class TestReadSubjects:
    def setup_method(self):
        self.adapter = GmailAdapter()

    @patch("adapter.requests.Session.request")
    def test_returns_subjects(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, {"messages": [{"id": "msg1"}]}),
            MockResponse(
                200,
                {
                    "id": "msg1",
                    "payload": {
                        "headers": [
                            {"name": "Subject", "value": "Test email"},
                            {"name": "From", "value": "sender@example.com"},
                            {"name": "Date", "value": "2026-01-01"},
                        ]
                    },
                },
            ),
        ]

        result = self.adapter.execute(
            "gmail.read_subjects",
            {"max_results": 5},
            {"access_token": "test-token", "token_type": "Bearer"},
        )

        assert len(result["items"]) == 1
        assert result["items"][0]["subject"] == "Test email"

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401, {})

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "gmail.read_subjects",
                {},
                {"access_token": "expired", "token_type": "Bearer"},
            )
        assert exc.value.code == INVALID_TOKEN


class MockResponse:
    def __init__(self, status_code, json_data):
        self.status_code = status_code
        self._json = json_data

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")
```

### Package Internals (Reference)

The following code lives inside the `clawband-connector` package, NOT in each connector. It's included here as a reference for package maintainers.

<details>
<summary>clawband_connector/errors.py</summary>

```python
class ExecutionError(Exception):
    """Raised by adapters for provider-level failures."""

    def __init__(self, code: str, message: str, retryable: bool = False):
        self.code = code
        self.message = message
        self.retryable = retryable
        super().__init__(f"{code}: {message}")


UPSTREAM_ERROR = "UPSTREAM_ERROR"
INVALID_TOKEN = "INVALID_TOKEN"
RATE_LIMITED = "RATE_LIMITED"
BAD_REQUEST = "BAD_REQUEST"
NOT_FOUND = "NOT_FOUND"
```

</details>

<details>
<summary>clawband_connector/servicer.py -- gRPC shell</summary>

```python
import json
import grpc
from .errors import ExecutionError
from .generated.clawband.connector.v1 import connector_pb2, connector_pb2_grpc


def _to_proto_capabilities(capabilities):
    """Convert plain dicts to proto CapabilityDeclaration messages."""
    protos = []
    for cap in capabilities:
        scope_options = []
        for so in cap.get("scope_options", []):
            scope_options.append(
                connector_pb2.ScopeOption(
                    scope=so["scope"],
                    label=so["label"],
                    capabilities=so.get("capabilities", []),
                    default=so.get("default", False),
                )
            )
        protos.append(
            connector_pb2.CapabilityDeclaration(
                capability_id=cap["capability_id"],
                provider=cap["provider"],
                description=cap.get("description", ""),
                parameter_schema_json=json.dumps(cap.get("parameter_schema", {})),
                required_scopes=cap.get("required_scopes", []),
                scope_options=scope_options,
            )
        )
    return protos


class ConnectorServicer(connector_pb2_grpc.ConnectorServiceServicer):
    def __init__(self, adapter, capabilities):
        self.adapter = adapter
        self.capabilities = _to_proto_capabilities(capabilities)

    def GetCapabilities(self, request, context):
        return connector_pb2.GetCapabilitiesResponse(capabilities=self.capabilities)

    def Execute(self, request, context):
        if not request.token or not request.token.access_token:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "missing OAuth token")

        try:
            params = json.loads(request.parameters_json)
        except json.JSONDecodeError as e:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"invalid parameters: {e}")

        credentials = {
            "access_token": request.token.access_token,
            "token_type": request.token.token_type,
        }

        try:
            result = self.adapter.execute(request.capability, params, credentials)
            return connector_pb2.ExecuteResponse(result_json=json.dumps(result))
        except ExecutionError as e:
            return connector_pb2.ExecuteResponse(
                error=connector_pb2.ExecuteError(
                    code=e.code,
                    message=e.message,
                    retryable=e.retryable,
                )
            )
        except Exception as e:
            return connector_pb2.ExecuteResponse(
                error=connector_pb2.ExecuteError(
                    code="UPSTREAM_ERROR",
                    message=str(e),
                    retryable=False,
                )
            )
```

</details>

<details>
<summary>clawband_connector/registration.py -- service discovery client</summary>

```python
import threading
import logging
import grpc
from .generated.clawband.discovery.v1 import discovery_pb2, discovery_pb2_grpc

log = logging.getLogger(__name__)


def start_registration(
    discovery_addr, service_name, service_addr, tags, ttl_seconds=30
):
    """Register with the discovery service and begin heartbeating.
    Always returns a callable cancel function (no-op on failure)."""

    def noop():
        pass

    try:
        channel = grpc.insecure_channel(discovery_addr)
        client = discovery_pb2_grpc.DiscoveryServiceStub(channel)
        resp = client.Register(
            discovery_pb2.RegisterRequest(
                name=service_name,
                address=service_addr,
                tags=tags,
                ttl_seconds=ttl_seconds,
            )
        )
    except Exception as e:
        log.warning("service registration failed: %s", e)
        return noop

    lease_id = resp.lease_id
    interval = resp.ttl_seconds / 2
    stop_event = threading.Event()

    def heartbeat_loop():
        while not stop_event.wait(interval):
            try:
                client.Heartbeat(discovery_pb2.HeartbeatRequest(lease_id=lease_id))
            except Exception as e:
                log.warning("heartbeat failed: %s", e)

    thread = threading.Thread(target=heartbeat_loop, daemon=True)
    thread.start()

    def cancel():
        stop_event.set()
        try:
            client.Deregister(discovery_pb2.DeregisterRequest(lease_id=lease_id))
        except Exception:
            pass
        channel.close()

    return cancel
```

</details>

<details>
<summary>clawband_connector/serve.py -- convenience entry point</summary>

```python
import os
import socket
import logging

import grpc
from concurrent import futures
from grpc_health.v1 import health as health_module
from grpc_health.v1 import health_pb2, health_pb2_grpc

from .servicer import ConnectorServicer
from .registration import start_registration
from .generated.clawband.connector.v1 import connector_pb2_grpc

log = logging.getLogger(__name__)


def serve(adapter, capabilities, service_name=None, tags=None, ttl_seconds=30):
    """Start a connector gRPC server with health check and service discovery.
    Reads PORT and DISCOVERY_ADDR from environment variables."""
    logging.basicConfig(level=logging.INFO)
    port = os.environ.get("PORT", "50051")

    # Service discovery registration
    cancel = lambda: None
    discovery_addr = os.environ.get("DISCOVERY_ADDR")
    if discovery_addr and service_name:
        hostname = socket.gethostname()
        cancel = start_registration(
            discovery_addr=discovery_addr,
            service_name=service_name,
            service_addr=f"{hostname}:{port}",
            tags=tags or {},
            ttl_seconds=ttl_seconds,
        )

    # gRPC server
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    connector_pb2_grpc.add_ConnectorServiceServicer_to_server(
        ConnectorServicer(adapter, capabilities), server
    )

    health = health_module.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health, server)
    health.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port(f"[::]:{port}")
    server.start()
    log.info("%s listening on :%s", service_name or "connector", port)

    try:
        server.wait_for_termination()
    finally:
        cancel()
```

</details>

---

## 13. JavaScript Connector Development

JavaScript connectors install the `@clawband/connector` package and write only the adapter and capability declarations. The shell, error types, registration client, and proto stubs are provided by the package.

```
npm install github:clawband/connector-js
```

### What the Connector Author Writes

#### Adapter

The adapter is a plain JavaScript class with an async `execute` method. Use `ExecutionError` from the package for provider-level failures.

```javascript
// connector-gmail-js/adapter.js
const { ExecutionError, ErrorCodes } = require('@clawband/connector');

class GmailAdapter {
    constructor() {
        this.baseUrl = 'https://gmail.googleapis.com/gmail/v1';
    }

    async execute(capability, params, credentials) {
        const handlers = {
            'gmail.read_subjects': (p, c) => this.readSubjects(p, c),
            'gmail.read_body': (p, c) => this.readBody(p, c),
            'gmail.send': (p, c) => this.send(p, c),
            'gmail.modify_labels': (p, c) => this.modifyLabels(p, c),
            'gmail.list_labels': (p, c) => this.listLabels(p, c),
        };

        const handler = handlers[capability];
        if (!handler) {
            throw new ExecutionError(ErrorCodes.BAD_REQUEST, `unknown capability: ${capability}`);
        }
        return handler(params, credentials);
    }

    async doRequest(method, url, credentials, options = {}) {
        const resp = await fetch(url, {
            method,
            headers: {
                'Authorization': `Bearer ${credentials.accessToken}`,
                'Content-Type': 'application/json',
                ...options.headers,
            },
            body: options.body ? JSON.stringify(options.body) : undefined,
        });

        if (resp.status === 401) throw new ExecutionError(ErrorCodes.INVALID_TOKEN, 'token expired or revoked');
        if (resp.status === 429) throw new ExecutionError(ErrorCodes.RATE_LIMITED, 'rate limit exceeded', true);
        if (resp.status >= 500) throw new ExecutionError(ErrorCodes.UPSTREAM_ERROR, `server error: ${resp.status}`, true);
        if (resp.status === 404) throw new ExecutionError(ErrorCodes.NOT_FOUND, 'resource not found');

        return resp.json();
    }

    async readSubjects(params, credentials) {
        const queryParams = new URLSearchParams({
            maxResults: String(params.max_results || 10),
        });
        if (params.query) queryParams.set('q', params.query);

        const listResp = await this.doRequest(
            'GET', `${this.baseUrl}/users/me/messages?${queryParams}`, credentials,
        );

        const items = [];
        for (const msg of (listResp.messages || [])) {
            const meta = await this.doRequest(
                'GET',
                `${this.baseUrl}/users/me/messages/${msg.id}?format=metadata&metadataHeaders=Subject&metadataHeaders=From&metadataHeaders=Date`,
                credentials,
            );
            const headers = {};
            for (const h of (meta.payload?.headers || [])) {
                headers[h.name] = h.value;
            }
            items.push({
                message_id: msg.id,
                subject: headers.Subject || '',
                from: headers.From || '',
                date: headers.Date || '',
            });
        }

        return { items };
    }

    // ... remaining capability methods follow the same pattern
}

module.exports = { GmailAdapter };
```

#### Capability Declarations

Capabilities are plain objects. The package converts them to proto messages internally -- the connector author never imports protobuf.

```javascript
// connector-gmail-js/capabilities.js
module.exports = [
    {
        capabilityId: 'gmail.read_subjects',
        provider: 'gmail',
        description: 'Read email subject lines and metadata',
        parameterSchema: {
            type: 'object',
            properties: {
                query: { type: 'string', description: 'Gmail search query' },
                max_results: { type: 'integer', minimum: 1, maximum: 100, default: 10 },
            },
        },
        requiredScopes: ['https://www.googleapis.com/auth/gmail.readonly'],
        scopeOptions: [
            {
                scope: 'https://www.googleapis.com/auth/gmail.readonly',
                label: 'Read emails (subjects, metadata, body)',
                capabilities: ['gmail.read_subjects', 'gmail.read_body'],
                default: true,
            },
        ],
    },
    // ... remaining capabilities
];
```

#### Entry Point

```javascript
// connector-gmail-js/main.js
const { createServer } = require('@clawband/connector');
const { GmailAdapter } = require('./adapter');
const capabilities = require('./capabilities');

createServer({
    adapter: new GmailAdapter(),
    capabilities,
    serviceName: 'connector-gmail',
    tags: { provider: 'gmail', version: '0.1.0', protocol: 'grpc' },
});
```

That's it. The `createServer()` function handles gRPC server creation, health check registration, service discovery, hostname resolution, and graceful shutdown. It reads `PORT` and `DISCOVERY_ADDR` from environment variables.

### Project Structure

```
connector-gmail-js/
    adapter.js             # GmailAdapter (provider-specific logic)
    capabilities.js        # Capability declarations (plain objects)
    main.js                # Entry point (~6 lines)
    package.json
    Dockerfile
```

### Dockerfile

```dockerfile
FROM node:22-alpine
RUN adduser -D -H appuser
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --production
COPY . .
USER appuser
EXPOSE 50051
CMD ["node", "main.js"]
```

No proto generation step -- the `@clawband/connector` package includes pre-generated stubs.

### Testing

Only the adapter needs testing. The shell is the package's responsibility.

```javascript
// connector-gmail-js/adapter.test.js
const { GmailAdapter } = require('./adapter');
const { ExecutionError, ErrorCodes } = require('@clawband/connector');

describe('GmailAdapter', () => {
    let adapter;

    beforeEach(() => {
        adapter = new GmailAdapter();
    });

    describe('read_subjects', () => {
        it('returns parsed subjects', async () => {
            global.fetch = jest.fn()
                .mockResolvedValueOnce(mockResponse(200, {
                    messages: [{ id: 'msg1' }],
                }))
                .mockResolvedValueOnce(mockResponse(200, {
                    id: 'msg1',
                    payload: { headers: [
                        { name: 'Subject', value: 'Test email' },
                        { name: 'From', value: 'sender@example.com' },
                        { name: 'Date', value: '2026-01-01' },
                    ]},
                }));

            const result = await adapter.execute(
                'gmail.read_subjects',
                { max_results: 5 },
                { accessToken: 'test-token', tokenType: 'Bearer' },
            );

            expect(result.items).toHaveLength(1);
            expect(result.items[0].subject).toBe('Test email');
        });

        it('throws INVALID_TOKEN on 401', async () => {
            global.fetch = jest.fn().mockResolvedValue(mockResponse(401, {}));

            await expect(
                adapter.execute(
                    'gmail.read_subjects', {},
                    { accessToken: 'expired', tokenType: 'Bearer' },
                )
            ).rejects.toThrow(ExecutionError);
        });
    });
});

function mockResponse(status, body) {
    return { status, json: async () => body };
}
```

### Package Internals (Reference)

The following code lives inside the `@clawband/connector` package, NOT in each connector. Included here as a reference for package maintainers.

<details>
<summary>errors.js</summary>

```javascript
class ExecutionError extends Error {
    constructor(code, message, retryable = false) {
        super(`${code}: ${message}`);
        this.code = code;
        this.errorMessage = message;
        this.retryable = retryable;
    }
}

const ErrorCodes = {
    UPSTREAM_ERROR: 'UPSTREAM_ERROR',
    INVALID_TOKEN: 'INVALID_TOKEN',
    RATE_LIMITED: 'RATE_LIMITED',
    BAD_REQUEST: 'BAD_REQUEST',
    NOT_FOUND: 'NOT_FOUND',
};

module.exports = { ExecutionError, ErrorCodes };
```

</details>

<details>
<summary>server.js -- gRPC shell</summary>

```javascript
const grpc = require('@grpc/grpc-js');
const { ExecutionError } = require('./errors');
const messages = require('./generated/clawband/connector/v1/connector_pb');
const services = require('./generated/clawband/connector/v1/connector_grpc_pb');

function toProtoCapabilities(capabilities) {
    return capabilities.map(cap => {
        const proto = new messages.CapabilityDeclaration();
        proto.setCapabilityId(cap.capabilityId);
        proto.setProvider(cap.provider);
        proto.setDescription(cap.description || '');
        proto.setParameterSchemaJson(JSON.stringify(cap.parameterSchema || {}));
        proto.setRequiredScopesList(cap.requiredScopes || []);
        proto.setScopeOptionsList((cap.scopeOptions || []).map(so => {
            const opt = new messages.ScopeOption();
            opt.setScope(so.scope);
            opt.setLabel(so.label);
            opt.setCapabilitiesList(so.capabilities || []);
            opt.setDefault(so.default || false);
            return opt;
        }));
        return proto;
    });
}

function createConnectorService(adapter, capabilities) {
    const protoCapabilities = toProtoCapabilities(capabilities);

    return {
        getCapabilities(call, callback) {
            const response = new messages.GetCapabilitiesResponse();
            response.setCapabilitiesList(protoCapabilities);
            callback(null, response);
        },

        async execute(call, callback) {
            const request = call.request;
            const token = request.getToken();

            if (!token || !token.getAccessToken()) {
                return callback({
                    code: grpc.status.INVALID_ARGUMENT,
                    message: 'missing OAuth token',
                });
            }

            let params;
            try {
                params = JSON.parse(request.getParametersJson());
            } catch (e) {
                return callback({
                    code: grpc.status.INVALID_ARGUMENT,
                    message: `invalid parameters: ${e.message}`,
                });
            }

            const credentials = {
                accessToken: token.getAccessToken(),
                tokenType: token.getTokenType(),
            };

            try {
                const result = await adapter.execute(
                    request.getCapability(), params, credentials
                );
                const response = new messages.ExecuteResponse();
                response.setResultJson(JSON.stringify(result));
                callback(null, response);
            } catch (e) {
                const response = new messages.ExecuteResponse();
                const error = new messages.ExecuteError();

                if (e instanceof ExecutionError) {
                    error.setCode(e.code);
                    error.setMessage(e.errorMessage);
                    error.setRetryable(e.retryable);
                } else {
                    error.setCode('UPSTREAM_ERROR');
                    error.setMessage(e.message);
                    error.setRetryable(false);
                }

                response.setError(error);
                callback(null, response);
            }
        },
    };
}

module.exports = { createConnectorService, toProtoCapabilities };
```

</details>

<details>
<summary>registration.js -- service discovery client</summary>

```javascript
const grpc = require('@grpc/grpc-js');
const discovery_messages = require('./generated/clawband/discovery/v1/discovery_pb');
const discovery_services = require('./generated/clawband/discovery/v1/discovery_grpc_pb');

async function startRegistration({ discoveryAddr, serviceName, serviceAddr, tags, ttlSeconds = 30 }) {
    const noop = () => {};
    let client;

    try {
        client = new discovery_services.DiscoveryServiceClient(
            discoveryAddr, grpc.credentials.createInsecure()
        );

        const req = new discovery_messages.RegisterRequest();
        req.setName(serviceName);
        req.setAddress(serviceAddr);
        req.setTtlSeconds(ttlSeconds);
        Object.entries(tags).forEach(([k, v]) => req.getTagsMap().set(k, v));

        const resp = await new Promise((resolve, reject) => {
            client.register(req, (err, resp) => err ? reject(err) : resolve(resp));
        });

        const leaseId = resp.getLeaseId();
        const interval = (resp.getTtlSeconds() / 2) * 1000;

        const timer = setInterval(() => {
            const hb = new discovery_messages.HeartbeatRequest();
            hb.setLeaseId(leaseId);
            client.heartbeat(hb, (err) => {
                if (err) console.warn('heartbeat failed:', err.message);
            });
        }, interval);

        return () => {
            clearInterval(timer);
            const dereg = new discovery_messages.DeregisterRequest();
            dereg.setLeaseId(leaseId);
            client.deregister(dereg, () => {});
            client.close();
        };
    } catch (e) {
        console.warn('service registration failed:', e.message);
        if (client) client.close();
        return noop;
    }
}

module.exports = { startRegistration };
```

</details>

<details>
<summary>create-server.js -- convenience entry point</summary>

```javascript
const os = require('os');
const grpc = require('@grpc/grpc-js');
const { HealthImplementation } = require('grpc-health-check');
const { createConnectorService } = require('./server');
const { startRegistration } = require('./registration');
const services = require('./generated/clawband/connector/v1/connector_grpc_pb');

async function createServer({ adapter, capabilities, serviceName, tags, ttlSeconds = 30 }) {
    const port = process.env.PORT || '50051';

    // Service discovery registration
    let cancel = () => {};
    const discoveryAddr = process.env.DISCOVERY_ADDR;
    if (discoveryAddr && serviceName) {
        const hostname = os.hostname();
        cancel = await startRegistration({
            discoveryAddr,
            serviceName,
            serviceAddr: `${hostname}:${port}`,
            tags: tags || {},
            ttlSeconds,
        });
    }

    // gRPC server
    const server = new grpc.Server();
    server.addService(
        services.ConnectorServiceService,
        createConnectorService(adapter, capabilities),
    );

    const healthImpl = new HealthImplementation({ '': 'SERVING' });
    healthImpl.addToServer(server);

    server.bindAsync(`0.0.0.0:${port}`, grpc.ServerCredentials.createInsecure(), (err) => {
        if (err) {
            console.error('failed to bind:', err);
            process.exit(1);
        }
        console.log(`${serviceName || 'connector'} listening on :${port}`);
    });

    // Graceful shutdown
    for (const signal of ['SIGTERM', 'SIGINT']) {
        process.on(signal, () => {
            cancel();
            server.tryShutdown(() => process.exit(0));
        });
    }
}

module.exports = { createServer };
```

</details>
