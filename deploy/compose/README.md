# Compose example

Runs the three reference sats on one host. Each sat gets its own network and
publishes MCP on localhost only:

| Sat | MCP endpoint |
| --- | --- |
| `calendar-scheduler` | `http://127.0.0.1:8081` |
| `github-issues` | `http://127.0.0.1:8082` |
| `gmail-triage` | `http://127.0.0.1:8083` |

## Run

Build the images from the repository root:

```sh
make images
```

Write each sat's credentials to `secrets/<sat>.json` next to this file with
`sat auth`; each sat's README under [`sats/`](../../sats) has the command. To
generate this file for other sats, use `sat compose`, pinning each image with
`--image <sat>=<ref>@sha256:…` (or `--allow-unpinned` for local
`make images` builds). It publishes the sats on consecutive ports from
`--port-base` (8081) in order of sat name, whatever order the sat
directories are given in, so `sat compose sats/*` matches the table above.
This file names its Compose project `constellation`, which `sat compose`
writes only when given `--project constellation`. Without `--project`,
Compose names the project after the directory holding the generated file,
so a file generated elsewhere does not replace this project's containers.

Compose mounts each sat's credentials file
at `/run/secrets/sat-credentials`. It keeps the host file's
owner and mode. Each sat starts as root with only the `SETUID`, `SETGID`,
`SETPCAP` and `NET_ADMIN` capabilities, reads the file as UID 10001, starts
the connector as UID 10002 and then drops to UID 10001. Make the file readable by UID 10001 only, so
the connector cannot read the refresh token or client secret in it. A sat
whose connector could read the file refuses to start:

```sh
sudo chown 10001 secrets/*.json
sudo chmod 0400 secrets/*.json
```

Each sat requires a bearer token for MCP. Compose reads it from
`SAT_<NAME>_AUTH_TOKEN` on the host, where `<NAME>` is the sat's name in upper
case with `-` as `_`, and refuses to start without it. The token must be at
least 32 characters:

```sh
export SAT_GMAIL_TRIAGE_AUTH_TOKEN=$(openssl rand -hex 32)
export SAT_GITHUB_ISSUES_AUTH_TOKEN=$(openssl rand -hex 32)
export SAT_CALENDAR_SCHEDULER_AUTH_TOKEN=$(openssl rand -hex 32)
docker compose up -d
```

Agents send it as `Authorization: Bearer <token>`.

## Egress

Each sat's runtime lets its connector resolve and reach only the hosts in its
`sat.yaml` `egress` list, on TCP port 443, through a DNS proxy in the runtime
and nftables rules it installs in the sat's own network namespace with
`NET_ADMIN`. A sat without `NET_ADMIN` refuses to start. An egress host that
resolves to a private address is not reachable unless the sat's environment
sets `SAT_EGRESS_ALLOW_PRIVATE=1`. [`docs/egress.md`](../../docs/egress.md)
describes the proxy, the rules and what they do not stop. To see a sat's
rules:

```sh
docker compose exec gmail-triage nft list table inet sat_egress
```
