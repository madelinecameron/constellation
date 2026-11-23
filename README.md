# Constellation

Constellation runs MCP connectors in locked-down containers called **sats**.
Run one sat on its own, or several together as a **constellation**.

> Status: pre-alpha. The manifest format, lock format and package APIs will
> change. The connectors are Clawband's as imported plus path injection
> fixes; Clawband's own later connector fixes are not yet ported.

## How it works

A sat is one Docker image with two processes:

- the **sat runtime**, which agents talk to over MCP on port 8080, and
- one **Python connector** (Gmail, GitHub, Google Drive, …) that does the
  real API calls.

A `sat.yaml` file says which connector the sat runs, which of its tools
agents may call, which arguments are pinned to fixed values, which
credentials it needs and which hosts it may reach. The runtime blocks
everything else. Tools marked `requireApproval` wait for you to approve each
call in your MCP client. `sat.lock` pins the manifest and the connector's
tool schemas, so a changed manifest or connector is caught before the sat
starts.

## Setup

You need Go 1.26, Docker and `openssl`. From the repository root:

```sh
make install    # installs sat and sat-runtime into ~/go/bin
make images     # builds the base image and the reference sats
```

Make sure `~/go/bin` is on your `PATH`, or set `BINDIR` to install elsewhere.

## Run a sat

This runs the `github-issues` reference sat on port 8090.

1. Set `owner` and `repo` in
   [`sats/github-issues/sat.yaml`](sats/github-issues/sat.yaml), then lock
   and rebuild:

   ```sh
   sat lock sats/github-issues --image constellation/sat-github-issues:dev
   make image-github-issues
   ```

2. Store a fine-grained GitHub token (Issues: read and write, Metadata:
   read). `sat auth` prompts for it and checks it against GitHub. The file
   must be readable only by the runtime's UID 10001:

   ```sh
   mkdir -p ~/sat-quickstart/secrets
   sat auth sats/github-issues --image constellation/sat-github-issues:dev \
     --out ~/sat-quickstart/secrets/github-issues.json
   sudo chown 10001 ~/sat-quickstart/secrets/github-issues.json
   sudo chmod 0400 ~/sat-quickstart/secrets/github-issues.json
   ```

3. Generate a compose file and start the sat:

   ```sh
   sat compose sats/github-issues --allow-unpinned --port-base 8090 \
     > ~/sat-quickstart/docker-compose.yaml
   cd ~/sat-quickstart
   export SAT_GITHUB_ISSUES_AUTH_TOKEN=$(openssl rand -hex 32)
   docker compose up -d --wait
   ```

4. Point your MCP client at `http://127.0.0.1:8090/mcp` with the header
   `Authorization: Bearer $SAT_GITHUB_ISSUES_AUTH_TOKEN`.

`docker compose logs` shows one line per tool call. `docker compose down`
stops the sat. [`docs/quickstart.md`](docs/quickstart.md) walks through the
same steps and calls the sat with curl.

To run all three reference sats together, see
[`deploy/compose`](deploy/compose).

## Make your own sat

```sh
sat init sats/drive-reader --connector google-drive
```

`sat init` asks which tools to expose, whether each needs approval, which
arguments to pin, which credentials to use and which hosts to allow. It then
writes `sat.yaml` and `sat.lock` and builds the image. Run it again on the
same directory to add or remove tools; it shows what gets wider before
writing. Leave out `--connector` to pick one from a list.

Then run it like the example above, using `sat auth` and `sat compose` on
the new directory.

## `sat` commands

| Command | What it does |
| --- | --- |
| `sat init <dir>` | Create or edit a sat interactively |
| `sat lock <dir> --image <ref>` | Write `sat.lock`; `--check` fails if it is stale |
| `sat auth <dir>` | Get credentials (API key or OAuth) and write them for the sat |
| `sat compose <dir>...` | Print a hardened `docker-compose.yaml` for one or more sats |
| `sat diff <old> <new>` | Show what changed between two `sat.yaml` files and flag anything that widens access |
| `sat policy <dir>` | Print the Cedar policy the manifest compiles to |
| `sat version` | Print the version |

Run `sat <command> -h` for flags.

## More docs

- [`docs/quickstart.md`](docs/quickstart.md): the full walkthrough, with curl
- [`docs/sat-command.md`](docs/sat-command.md): every `sat` command in detail
- [`docs/runtime.md`](docs/runtime.md): the sat runtime, its environment
  variables and how it isolates the connector
- [`docs/approvals.md`](docs/approvals.md): approving tool calls
- [`docs/credentials.md`](docs/credentials.md): the credentials file format
- [`docs/egress.md`](docs/egress.md): how outbound traffic is restricted
- [`docs/development.md`](docs/development.md): building, testing and the
  repository layout

## License

[Apache-2.0](LICENSE)
