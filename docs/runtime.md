# Sat runtime

`sat-runtime` is the entrypoint of every connector image. It starts the connector, checks
that the connector offers every capability `sat.yaml` declares with the
schema hash `sat.lock` pins, and only then reports ready. Agents see only the
declared capabilities. Each call is checked against the input schema (with
undeclared properties rejected), the Cedar policy and the rate limit before
it reaches the connector, and is logged as one JSON line on stdout with
argument names but no values. Calls to capabilities marked `requireApproval`
also wait for the human at the MCP client to approve them through MCP
elicitation ([`approvals.md`](approvals.md)), which is why `/mcp`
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

`sat up` mounts the sat's directory read-only at `/sat`, so the runtime
finds `sat.yaml` and `sat.lock` at their default paths. `/run/secrets` is a
tmpfs that only UID 10001 can enter. Once the container has started,
`sat up` runs `sat-runtime write-credentials` in it as UID 10001 with
`docker exec`, which reads the credentials from standard input and writes
them to `/run/secrets/sat-credentials` with mode 0400. A runtime whose
`sat.yaml` declares credentials waits up to 60 seconds for that file before
it exits.

Started as root, as the images and `sat up` do, the runtime reads the
credentials file as UID 10001, starts the connector as UID 10002 with no
supplementary groups and no capabilities, and drops to UID 10001 for good
before serving, so the connector cannot read the credentials file (own it by
10001, mode 0400) or the runtime's memory. Before starting the connector it
starts a DNS proxy that resolves only the hosts in the `egress` list and
installs nftables rules that send UID 10002's DNS queries to the proxy and
let it reach only the addresses the proxy answered with, on TCP port 443;
see [`egress.md`](egress.md). It needs the `SETUID`, `SETGID`,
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
