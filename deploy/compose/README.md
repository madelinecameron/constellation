# Compose example

Runs the three reference sats on one host. Each sat gets its own network and
publishes MCP on localhost only:

| Sat | MCP endpoint |
| --- | --- |
| `gmail-triage` | `http://127.0.0.1:8081` |
| `github-issues` | `http://127.0.0.1:8082` |
| `calendar-scheduler` | `http://127.0.0.1:8083` |

## Run

Build the images from the repository root:

```sh
make images
```

Write each sat's credentials to `secrets/<sat>.json` next to this file with
`sat auth`; each sat's README under [`sats/`](../../sats) has the command. To
generate this file for other sats, use `sat compose`, pinning each image with
`--image <sat>=<ref>@sha256:…` (or `--allow-unpinned` for local
`make images` builds). Compose mounts the file
at `/run/secrets/sat-credentials`. It keeps the host file's
owner and mode, and the sats run as UID 10001, so make the file readable by
that UID:

```sh
sudo chown 10001 secrets/*.json
sudo chmod 0400 secrets/*.json
```

```sh
docker compose up -d
```

## Egress

Compose does not restrict outbound traffic. Every sat here can reach any host,
not only the hosts in its `sat.yaml` `egress` list.
