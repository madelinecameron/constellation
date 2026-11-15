# Constellation

Constellation runs MCP connectors on their own, as **sats**, or together, as a
**constellation**.

> Status: pre-alpha. The manifest format, lock format and package APIs will
> change. The connectors are Clawband's as imported plus path
> injection fixes; Clawband's own later connector fixes are not yet ported.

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
Capabilities marked `requireApproval` also wait for the human at the MCP
client to approve each call; see [`docs/approvals.md`](docs/approvals.md).

See [`sats/gmail-triage/sat.yaml`](sats/gmail-triage/sat.yaml).

## Quickstart

Run the `github-issues` sat and call it. You need Docker, Go and `openssl`;
the commands run from the repository root.

Build the sat command and the images:

```sh
make install    # sat and sat-runtime into ~/go/bin; set BINDIR to change
make images
```

Point the sat at your repository by changing `owner` and `repo` in
[`sats/github-issues/sat.yaml`](sats/github-issues/sat.yaml). The image
carries `sat.lock`, which pins the manifest's hash, so after any change to
`sat.yaml` lock it again and rebuild the image:

```sh
sat lock sats/github-issues --image constellation/sat-github-issues:dev
make image-github-issues
sat lock sats/github-issues --image constellation/sat-github-issues:dev --check
```

Store a fine-grained GitHub token (Issues: read and write, Metadata: read).
`sat auth` prompts for it, checks it against GitHub and writes it with mode
0600. Make it readable only by the runtime's UID 10001:

```sh
mkdir -p ~/sat-quickstart/secrets
sat auth sats/github-issues --image constellation/sat-github-issues:dev \
  --out ~/sat-quickstart/secrets/github-issues.json
sudo chown 10001 ~/sat-quickstart/secrets/github-issues.json
sudo chmod 0400 ~/sat-quickstart/secrets/github-issues.json
```

Generate a compose file and start the sat with a bearer token for agents.
Compose names the project `sat-quickstart` after the file's directory, and
`--port-base 8090` publishes it on port 8090, so it runs alongside the
`constellation` project of [`deploy/compose`](deploy/compose), which uses
8081-8083:

```sh
sat compose sats/github-issues --allow-unpinned --port-base 8090 \
  > ~/sat-quickstart/docker-compose.yaml
cd ~/sat-quickstart
export SAT_GITHUB_ISSUES_AUTH_TOKEN=$(openssl rand -hex 32)
docker compose up -d --wait
```

The sat serves MCP at `http://127.0.0.1:8090/mcp`. Point an MCP client
there with `Authorization: Bearer $SAT_GITHUB_ISSUES_AUTH_TOKEN`, or call it
with curl. The sat keeps MCP sessions, so open one first and send its ID with
every call:

```sh
mcp() {
  curl -s http://127.0.0.1:8090/mcp \
    -H "Authorization: Bearer $SAT_GITHUB_ISSUES_AUTH_TOKEN" \
    -H "Mcp-Session-Id: $SID" \
    -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' \
    -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$1\",\"params\":${2:-{\}}}" "${@:3}"
}
SID=$(mcp initialize '{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"curl","version":"0"}}' -D - -o /dev/null |
  tr -d '\r' | awk 'tolower($1) == "mcp-session-id:" {print $2}')
mcp tools/list
mcp tools/call '{"name":"github.list_issues","arguments":{"owner":"<owner>","repo":"<repo>"}}'
mcp tools/call '{"name":"github.list_issues","arguments":{"owner":"someone-else","repo":"<repo>"}}'
curl -s -X DELETE http://127.0.0.1:8090/mcp \
  -H "Authorization: Bearer $SAT_GITHUB_ISSUES_AUTH_TOKEN" -H "Mcp-Session-Id: $SID"
```

The second call is denied by the sat's policy and never reaches GitHub.
`github.create_issue` needs approval, which curl cannot give, so it fails
with `APPROVAL_REQUIRED`; an MCP client that supports elicitation asks you
instead. The last line closes the session, which would otherwise hold one
of the sat's `SAT_MAX_SESSIONS` slots until it has been idle for 30 minutes.
`docker compose logs` shows one JSON line per call, with argument names but
no values. `docker compose down` stops the sat.

The other reference sats work the same way; see their READMEs under
[`sats/`](sats) for credentials and [`deploy/compose`](deploy/compose) to run
all three.

## Adding a sat

`sat init` builds a sat by asking questions in the terminal. Run it inside
this checkout:

```sh
sat init sats/drive-reader --connector google-drive
```

It builds the connector's image, then asks for:

- the capabilities to expose, from everything the connector declares;
- each capability's effect, whether calls need approval, and pins for its
  arguments;
- the credentials, with OAuth scopes taken from the chosen capabilities;
- the egress hosts, suggested from the connector's source and OAuth provider.

It then writes `sat.yaml` and `sat.lock` and rebuilds the image. Run it again
on an existing sat to add or remove capabilities; it shows what widens before
writing. Without `--connector` it asks which connector to use.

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

## The `sat` command

```sh
make install    # sat and sat-runtime into ~/go/bin; set BINDIR to change
```

| Command | What it does |
| --- | --- |
| `sat init <sat-dir>` | Create or edit a sat by picking the connector, capabilities, pins, credentials and egress hosts in the terminal; writes `sat.yaml` and `sat.lock` and builds the image. Run it inside the checkout, or pass `--repo`. |
| `sat lock <sat-dir> --image <ref>` | Write `sat.lock` from the capabilities the connector in the image declares. `--connector-dir <path>` runs a local connector instead. `--check` exits 1 if the lock is missing or stale. Fails if a capability `sat.yaml` declares `read` is one the connector marks destructive; the runtime refuses to start on the same mismatch. |
| `sat diff <old> <new>` | List what changed between two `sat.yaml` files, each change marked as widening, narrowing or neutral. Exits 1 if anything widens. `--json` for machine output. |
| `sat auth <sat-dir>` | Prompt for API-key fields or run the OAuth flow with the manifest's scopes, verify against the connector, and write the credentials (`--to file`, `docker` or `k8s`). |
| `sat policy <sat-dir>` | Print the Cedar policy the manifest compiles to. |
| `sat compose <sat-dir>...` | Print a hardened `docker-compose.yaml` for the sats. Images must be pinned by digest with `--image <sat>=<ref>@sha256:…`; `--allow-unpinned` accepts tags such as the `make images` dev builds. The file names no Compose project unless given `--project <name>`, so Compose names the project after the directory holding the file. |
| `sat version` | Print the version. |

Exit codes: 0 success, 1 a stale lock or a widening diff, 2 any error.

[`docs/credentials.md`](docs/credentials.md) describes the credentials file
`sat auth` writes, for writing one by hand, e.g. for an OAuth sat on a server
without a browser.

## Sat runtime

`sat-runtime` is a sat image's entrypoint. It starts the connector, checks
that the connector offers every capability `sat.yaml` declares with the
schema hash `sat.lock` pins, and only then reports ready. Agents see only the
declared capabilities. Each call is checked against the input schema (with
undeclared properties rejected), the Cedar policy and the rate limit before
it reaches the connector, and is logged as one JSON line on stdout with
argument names but no values. Calls to capabilities marked `requireApproval`
also wait for the human at the MCP client to approve them through MCP
elicitation ([`docs/approvals.md`](docs/approvals.md)), which is why `/mcp`
keeps MCP sessions. The connector's own output goes to stderr.

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAT_CONNECTOR_CMD` | required | Connector command, split on whitespace and run without a shell |
| `SAT_CONNECTOR_ADDR` | `BIND_HOST:PORT` | Address the connector serves gRPC on; startup fails if it disagrees with `BIND_HOST` or `PORT` |
| `SAT_LISTEN_ADDR` | `:8080` | MCP listener: `/mcp`, `/healthz`, `/readyz` |
| `SAT_AUTH_TOKEN` | required | Bearer token `/mcp` requires, at least 32 characters |
| `SAT_ALLOW_UNAUTHENTICATED` | unset | `1` starts without `SAT_AUTH_TOKEN` and serves `/mcp` to anyone who can reach it, with a warning; anyone can then also close or fill its MCP sessions |
| `SAT_MAX_REQUEST_BYTES` | `1048576` | Largest `/mcp` request body; tool arguments may also nest at most 64 levels |
| `SAT_APPROVAL_TIMEOUT` | `5m` | How long a call waits for approval before failing with `APPROVAL_TIMEOUT` |
| `SAT_MAX_PENDING_APPROVALS` | `4` | Calls one MCP session may have waiting for approval at once; more fail with `TOO_MANY_PENDING_APPROVALS` |
| `SAT_MAX_SESSIONS` | `64` | Open MCP sessions at most; sessions idle for 30 minutes are closed |
| `SAT_MANIFEST` | `/sat/sat.yaml` | Manifest path |
| `SAT_LOCK` | `/sat/sat.lock` | Lock path |
| `SAT_CREDENTIALS_FILE` | `/run/secrets/sat-credentials` | Credentials file, read only when `sat.yaml` declares credentials |
| `SAT_EGRESS_UNENFORCED` | unset | `1` starts without restricting the connector's egress, with a warning; for development only |
| `SAT_EGRESS_ALLOW_PRIVATE` | unset | `1` lets egress hosts resolve to private and unique local addresses, never metadata, loopback or link-local ones, with a warning; for hosts on an internal network |

The connector inherits the environment except `SAT_*` variables, with
`HOME=/tmp`. SIGTERM and SIGINT are forwarded to it; if it exits on its own, the runtime exits
non-zero. Run as PID 1, the runtime also reaps the connector's orphaned
processes; run it without `docker run --init`, whose init cannot signal it
once it has dropped root.

Started as root, as the images and `sat compose` do, the runtime reads the
credentials file as UID 10001, starts the connector as UID 10002 with no
supplementary groups and no capabilities, and drops to UID 10001 for good
before serving, so the connector cannot read the credentials file (own it by
10001, mode 0400) or the runtime's memory. Before starting the connector it
starts a DNS proxy that resolves only the hosts in the `egress` list and
installs nftables rules that send UID 10002's DNS queries to the proxy and
let it reach only the addresses the proxy answered with, on TCP port 443;
see [`docs/egress.md`](docs/egress.md). It needs the `SETUID`, `SETGID`,
`SETPCAP` and `NET_ADMIN` capabilities for this, keeps only `NET_ADMIN` after
dropping root, to allow addresses as the proxy answers, and refuses to start
if it cannot install the rules.
Started as any other user, it cannot restrict the connector and refuses to
start unless `SAT_EGRESS_UNENFORCED=1`, in which case it runs the connector
as that user and logs warnings that the connector can read the credentials
file and reach any host. `sat-runtime healthcheck` exits 0 when the runtime on
`SAT_LISTEN_ADDR` is ready, for image health checks without curl. Started as
root, as `docker exec` and Docker health checks start it in these
containers, it first drops to UID 10001.

## Development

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

## License

[Apache-2.0](LICENSE)
