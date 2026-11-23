# The `sat` command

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

[`credentials.md`](credentials.md) describes the credentials file
`sat auth` writes, for writing one by hand, e.g. for an OAuth sat on a server
without a browser.
