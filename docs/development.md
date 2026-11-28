# Development

Go 1.26 and Docker, [buf](https://buf.build/) for code generation, and
optionally `golangci-lint` and `gitleaks`.

## Make targets

| Target | What it does |
| --- | --- |
| `make install` | Install `sat` and `sat-runtime` into `BINDIR` (default `~/go/bin`), stamped with the version and the checkout's path |
| `make build` | `go build ./...` |
| `make test` | `go test ./...` |
| `make lint` | `go vet`, and `golangci-lint` if installed |
| `make vet` | `go vet ./...` |
| `make fmt`, `make fmt-check` | Format the Go code, or fail if it is not formatted |
| `make generate` | Regenerate `gen/` from `proto/` |
| `make proto-lint` | `buf lint` |
| `make secrets` | Scan the tree with gitleaks |
| `make image-base` | Build `constellation/sat-base:dev` |
| `make image-connector-<name>` | Build sat-base and `constellation/connector-<name>:dev`, e.g. `make image-connector-github` |
| `make e2e` | Build the reference sats' connector images and run the end-to-end test |

`SAT_DOCKER_TESTS=1 go test ./internal/cli/ ./internal/satruntime/` also
runs the tests that use Docker; they need `constellation/sat-base:dev`.

## End-to-end test

`make e2e` builds `sat`, copies the three reference sats into a temporary
sat home with fake credentials, and runs `sat up`, `sat connect --json` and
`sat ls` as a user would. It then checks each sat over MCP: allowed calls
must reach the API and come back with its authentication error, other calls
must be denied by policy or schema, no log line may contain an argument value
or a credential, the connector must run as UID 10002 and the runtime as
10001, and the connector must reach only its egress hosts. It ends with
`sat down`.

The temporary home gets its own Compose project, so the test does not touch
sats you run. Before starting, it takes down projects that killed runs left
behind. It needs network access to the sats' APIs.

## Images

`sat` builds the images itself when they are missing (see
[`sat-command.md`](sat-command.md)); the make targets run the same builds.

- `images/sat-base/Dockerfile` builds `sat-runtime` and installs Python and
  the connector SDK, with `sdk/python` as the named build context `sdk`.
- `images/sat/Dockerfile` adds one connector to sat-base, with the
  connector's directory as the build context. It holds no `sat.yaml`:
  `sat up` mounts the sat's directory at `/sat`.

A connector image runs `/usr/local/bin/sat-runtime`, which starts the
connector with `SAT_CONNECTOR_CMD`. The connector listens on `BIND_HOST` and
`PORT` (`127.0.0.1:50051`), and the runtime dials that address, so
overriding either at run time needs nothing else. The image's `HEALTHCHECK`
runs `sat-runtime healthcheck`, which exits 0 once `/readyz` reports ready.

## Layout

| Path | Contents |
| --- | --- |
| `connectors/svc-*` | Python connectors imported from Clawband, grouped by service; see [`connectors.md`](connectors.md) for effect and scope annotations and [`annotating-connectors.md`](annotating-connectors.md) for adding them |
| `sdk/python`, `sdk/go`, `sdk/js` | Connector SDKs imported from Clawband |
| `proto/connector/v1` | Connector gRPC contract (package `clawband.connector.v1`) |
| `gen/` | Go code generated from `proto/` with `make generate` |
| `cmd/sat`, `internal/cli` | The `sat` command, one file per concern: |
| `internal/cli/cli.go` | Command table, flag parsing, loading a sat by name |
| `internal/cli/init.go`, `access.go`, `roles.go`, `prompt.go` | `sat init` and `sat edit`: the wizard, access levels, scope pins from connector roles or argument names, terminal prompts |
| `internal/cli/build.go` | Finding the checkout and connectors, building images |
| `internal/cli/lock.go` | Building `sat.lock` from a connector's capabilities |
| `internal/cli/widen.go` | Diffing two manifests and classifying changes as widening, narrowing or neutral |
| `internal/cli/auth.go` | `sat auth`: API-key prompts, OAuth, verification |
| `internal/cli/up.go`, `compose.go`, `endpoints.go` | `sat up`, `down` and `ls`: the generated Compose file, ports and tokens, copying credentials in |
| `internal/cli/connect.go` | `sat connect` |
| `internal/cli/inspect.go`, `rm.go`, `version.go` | `sat inspect`, `sat rm`, `sat version` |
| `internal/cli/runner.go` | Running external commands and connector containers |
| `internal/home` | Locating the sat home and its paths; sat name rules |
| `internal/credstore` | Credential stores: files in the sat home, or a Vault field named by a `.ref` file |
| `internal/manifest` | `sat.yaml` and `sat.lock` types, loading, validation and hashing |
| `internal/policy` | Compiles a manifest to Cedar and evaluates tool calls |
| `internal/parampolicy` | Argument pin operators shared with Clawband |
| `internal/connectorclient` | gRPC client for the connector on localhost |
| `internal/credentials` | The credentials file format, read by the runtime |
| `internal/oauth` | OAuth provider registry, loopback authorization and token refresh |
| `internal/satruntime`, `cmd/sat-runtime` | The sat runtime: connector supervisor, startup checks, egress enforcement and MCP server |
| `internal/connectortest` | In-process fake connector for tests |
| `internal/strictjson` | Strict JSON decoding |
| `sats/` | Reference sats: `sat.yaml`, `sat.lock` and README per sat |
| `e2e/` | End-to-end test of the reference sats, run by `make e2e` |
| `docs/` | User and operator documentation |
| `images/` | The `sat-base` image and the Dockerfile that adds a connector |
