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
generate this file for other sats, use `sat compose`. Compose mounts the file
at `/run/secrets/sat-credentials`. It keeps the host file's
owner and mode, and the sats run as UID 10001, so make the file readable by
that UID:

```sh
sudo chown 10001 secrets/*.json
sudo chmod 0400 secrets/*.json
```

For `gmail-triage` to refresh expired tokens, set `GOOGLE_CLIENT_ID` and
`GOOGLE_CLIENT_SECRET` in the environment or in a `.env` file here.

```sh
docker compose up -d
```

## Egress

Compose does not restrict outbound traffic. Every sat here can reach any host,
not only the hosts in its `sat.yaml` `egress` list.
