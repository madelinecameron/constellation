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
`SAT_CONNECTOR_CMD` and dials it at `SAT_CONNECTOR_ADDR`. The connector listens
on `BIND_HOST` and `PORT` (`127.0.0.1:50051`). `SAT_CONNECTOR_ADDR` is set from
them when the image is built, so set it too if you override either at run time.

## License

[Apache-2.0](LICENSE)
