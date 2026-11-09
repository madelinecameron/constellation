# Constellation

Constellation runs MCP connectors on their own, as **sats**, or together, as a
**constellation**.

> Status: pre-alpha. The manifest format, lock format and package APIs will
> change.

## What a sat is

A sat is one OCI image that runs two processes:

- the **sat runtime** (Go), which agents reach over MCP (streamable HTTP on
  `:8080`), and
- one unchanged **Python connector** from Clawband, which the runtime calls on
  localhost over the connector gRPC contract in
  [`proto/connector/v1`](proto/connector/v1/connector.proto).

Each sat is described by a `sat.yaml` manifest: the connector it runs, the
capabilities it exposes as tools (each marked `read`, `write` or
`destructive`), argument pins, credentials and OAuth scopes, the hosts it may
reach and its resource limits. A `sat.lock` pins the manifest's SHA-256 and a
hash of each capability's input schema. The lock is baked into the image, so
deploy config pins the image itself by digest (`image@sha256:…`).

Tool calls are checked with [Cedar](https://www.cedarpolicy.com/) before they
reach the connector. Any tool the manifest does not declare is denied.

See [`sats/gmail-triage/sat.yaml`](sats/gmail-triage/sat.yaml).

## Layout

| Path | Contents |
| --- | --- |
| `connectors/svc-*` | Python connectors imported from Clawband, grouped by service |
| `sdk/python`, `sdk/go`, `sdk/js` | Connector SDKs imported from Clawband |
| `proto/connector/v1` | Connector gRPC contract (package `clawband.connector.v1`) |
| `gen/` | Go code generated from `proto/` with `make generate` |
| `cmd/sat`, `internal/cli` | The `sat` command |
| `internal/manifest` | `sat.yaml` and `sat.lock` types, loading, validation and hashing |
| `internal/policy` | Compiles a manifest to Cedar and evaluates tool calls |
| `internal/parampolicy` | Argument pin operators shared with Clawband |
| `internal/connectorclient` | gRPC client for the connector on localhost |
| `internal/credentials` | Credentials file written by `sat auth` and read by the runtime |
| `internal/oauth` | OAuth provider registry, loopback authorization and token refresh |
| `internal/satruntime`, `cmd/sat-runtime` | The sat runtime: connector supervisor, startup checks and MCP server |
| `internal/connectortest` | In-process fake connector for tests |
| `sats/` | Reference sats: one `sat.yaml` and README per sat |
| `images/` | `sat-base` image (runtime, Python, SDK) and the Dockerfile that adds a connector and its `sat.yaml` |
| `deploy/compose` | Compose example running the reference sats |

## The `sat` command

```sh
go install ./cmd/sat
```

| Command | What it does |
| --- | --- |
| `sat lock <sat-dir> --image <ref>` | Write `sat.lock` from the capabilities the connector in the image declares. `--connector-dir <path>` runs a local connector instead. `--check` exits 1 if the lock is missing or stale. |
| `sat diff <old> <new>` | List what changed between two `sat.yaml` files, each change marked as widening, narrowing or neutral. Exits 1 if anything widens. `--json` for machine output. |
| `sat auth <sat-dir>` | Prompt for API-key fields or run the OAuth flow with the manifest's scopes, verify against the connector, and write the credentials (`--to file`, `docker` or `k8s`). |
| `sat policy <sat-dir>` | Print the Cedar policy the manifest compiles to. |
| `sat compose <sat-dir>...` | Print a hardened `docker-compose.yaml` for the sats. Images must be pinned by digest with `--image <sat>=<ref>@sha256:…`; `--allow-unpinned` accepts tags such as the `make images` dev builds. |
| `sat version` | Print the version. |

Exit codes: 0 success, 1 a stale lock or a widening diff, 2 any error.

## Sat runtime

`sat-runtime` is a sat image's entrypoint. It starts the connector, checks
that the connector offers every capability `sat.yaml` declares with the
schema hash `sat.lock` pins, and only then reports ready. Agents see only the
declared capabilities. Each call is checked against the input schema (with
undeclared properties rejected), the Cedar policy and the rate limit before
it reaches the connector, and is logged as one JSON line on stdout with
argument names but no values. The connector's own output goes to stderr.

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAT_CONNECTOR_CMD` | required | Connector command, split on whitespace and run without a shell |
| `SAT_CONNECTOR_ADDR` | `BIND_HOST:PORT` | Address the connector serves gRPC on; startup fails if it disagrees with `BIND_HOST` or `PORT` |
| `SAT_LISTEN_ADDR` | `:8080` | MCP listener: `/mcp`, `/healthz`, `/readyz` |
| `SAT_AUTH_TOKEN` | required | Bearer token `/mcp` requires, at least 32 characters |
| `SAT_ALLOW_UNAUTHENTICATED` | unset | `1` starts without `SAT_AUTH_TOKEN` and serves `/mcp` to anyone who can reach it, with a warning |
| `SAT_MAX_REQUEST_BYTES` | `1048576` | Largest `/mcp` request body; tool arguments may also nest at most 64 levels |
| `SAT_MANIFEST` | `/sat/sat.yaml` | Manifest path |
| `SAT_LOCK` | `/sat/sat.lock` | Lock path |
| `SAT_CREDENTIALS_FILE` | `/run/secrets/sat-credentials` | Credentials file, read only when `sat.yaml` declares credentials |

The connector inherits the environment except `SAT_*` variables, with
`HOME=/tmp`. SIGTERM and SIGINT are forwarded to it; if it exits on its own, the runtime exits
non-zero. Run as PID 1, the runtime also reaps the connector's orphaned
processes; run it without `docker run --init`, whose init cannot signal it
once it has dropped root.

Started as root, as the images and `sat compose` do, the runtime reads the
credentials file as UID 10001, starts the connector as UID 10002 with no
supplementary groups, and drops to UID 10001 for good before serving, so the
connector cannot read the credentials file (own it by 10001, mode 0400) or
the runtime's memory. It needs only the `SETUID` and `SETGID` capabilities
for this. Started as any other user, it runs the connector as that user and
logs a warning that the connector can read the credentials file. `sat-runtime healthcheck` exits 0 when the runtime on
`SAT_LISTEN_ADDR` is ready, for image health checks without curl.

## Development

Go 1.26, [buf](https://buf.build/) for code generation, and optionally
`golangci-lint` and `gitleaks`.

```sh
make build test lint
SAT_DOCKER_TESTS=1 go test ./internal/cli/   # also run tests that use Docker
make generate     # regenerate gen/ from proto/
make secrets      # scan the tree with gitleaks
```

Connector images are built from their directory with the Python SDK as a named
build context:

```sh
docker build --build-context sdk=sdk/python connectors/svc-email/connector-gmail
```

Sat images are built on `sat-base` from one Dockerfile, with the connector
directory as the build context and the sat directory as the `sat` context:

```sh
make images                 # sat-base and every sat in sats/
make image-github-issues    # sat-base and one sat
```

A sat image runs `/usr/local/bin/sat-runtime`, which starts the connector with
`SAT_CONNECTOR_CMD`. The connector listens on `BIND_HOST` and `PORT`
(`127.0.0.1:50051`), and the runtime dials that address, so overriding either
at run time needs nothing else. The image's `HEALTHCHECK` runs
`sat-runtime healthcheck`, which exits 0 once `/readyz` reports ready.

## License

[Apache-2.0](LICENSE)
