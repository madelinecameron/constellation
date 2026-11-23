# Development

Go 1.26, [buf](https://buf.build/) for code generation, and optionally
`golangci-lint` and `gitleaks`.

```sh
make build test lint
SAT_DOCKER_TESTS=1 go test ./internal/cli/   # also run tests that use Docker
make e2e          # build the images and run the reference sats end to end
make generate     # regenerate gen/ from proto/
make secrets      # scan the tree with gitleaks
```

`make e2e` checks each `sat.lock` against its image, starts the three
reference sats with fake credentials on ports 18081-18083
(`SAT_E2E_PORT_BASE` moves them), and checks them over MCP. Each run uses
its own Compose project, `e2e-constellation-<port base>-<random>`, which the
test logs. Before starting, a run takes down every project that interrupted
runs left on its port base, so concurrent runs need different
`SAT_E2E_PORT_BASE` values. `SAT_E2E_PROJECT` names the project instead,
and a run also takes down whatever that project left running. The test needs
network access to the sats' APIs, because the allowed calls must come back
with the APIs' authentication errors.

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
| `sats/` | Reference sats: `sat.yaml`, `sat.lock` and README per sat |
| `e2e/` | End-to-end test of the reference sats, run by `make e2e` |
| `docs/` | Operator documentation: the credentials file format, approvals and egress enforcement |
| `images/` | `sat-base` image (runtime, Python, SDK) and the Dockerfile that adds a connector and its `sat.yaml` |
| `deploy/compose` | Compose example running the reference sats |
