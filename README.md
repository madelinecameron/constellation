# Constellation

Constellation runs MCP connectors in locked-down containers called **sats**.
Each sat gives an agent a fixed set of tools on one service (GitHub, Gmail,
Google Drive, …) and blocks everything else.

> Status: pre-alpha. The manifest format, lock format and package APIs will
> change. The connectors are Clawband's as imported plus path injection
> fixes; Clawband's own later connector fixes are not yet ported.

## How it works

A sat is one container with two processes:

- the **sat runtime**, which agents talk to over MCP, and
- one **Python connector** that makes the real API calls.

A sat's `sat.yaml` says which connector it runs, which tools agents may call,
which argument values are pinned, which credentials it needs and which hosts
it may reach. The runtime blocks everything else. Tools marked
`requireApproval` wait for you to approve each call in your MCP client.
`sat.lock` pins `sat.yaml` and the connector's tool schemas, so a sat whose
manifest or connector changed does not start.

The runtime holds the credentials and runs the connector as a different
user that cannot read them, and the connector can only reach the hosts in
`sat.yaml`. An agent that has a shell and runs as you can still reach them;
see [what this protects against](docs/credentials.md#what-this-protects-against).

## Setup

You need Go 1.26 and Docker. From the repository root:

```sh
make install
```

This installs `sat` and `sat-runtime` into `~/go/bin` (set `BINDIR` to
change it). Make sure that directory is on your `PATH`. `sat` remembers the
checkout it was installed from and builds connector images from it when it
needs them.

## Run a sat

```sh
sat init github --name github-issues   # pick what the sat may do
sat auth github-issues                 # create and paste a GitHub token
sat up                                 # start every sat
sat connect claude-code                # add them to Claude Code
```

`sat init` builds the connector image the first time, asks which accounts
and repositories to limit the sat to and what access it should have (read
only, read and write, or picked tools), and writes `sat.yaml` and
`sat.lock`. It needs an interactive terminal.

`sat auth` opens the page that creates the token, with its permissions
filled in where the service allows it (GitHub and GitLab), asks for the
token, checks it against the service and saves it in the system keychain
(or a 0600 file when there is none). For OAuth services it runs
the OAuth flow instead. The first time a provider needs an OAuth app,
`sat auth` says where to create one and which redirect URI to register
(`http://127.0.0.1:8976/callback`), then asks for its client ID and secret
and keeps them for every later sat on that provider.

`sat up` starts every sat on `127.0.0.1`, from port 20000 up, each with its
own bearer token, and prints their URLs. `sat connect claude-code` registers
each one with Claude Code as `sat-<name>`; Claude Code gets the token by
running `sat token <name>` when it connects, so the token is not stored in
its config. For other MCP clients,
`sat connect --json` prints the URLs and tokens as an `mcpServers` config.

`sat ls` shows every sat, whether its credentials are saved, whether it runs
and its URL. `sat down` stops the sats.

The [reference sats](sats) are ready-made sats. To use one, copy it into
your sat home; its README says how.

## Change a sat

```sh
sat edit github-issues
sat up github-issues
```

`sat edit` asks the same questions as `sat init`, starting from the current
answers, shows anything that gives the sat more access (then asks before
writing, defaulting to no), and rewrites
`sat.yaml` and `sat.lock`. `sat up` restarts the sat with the change. Add
`--advanced` to `sat init` or `sat edit` to also set each tool's effect,
approval and argument pins, the credentials and the allowed hosts.

`sat inspect <name>` prints a sat's tools and the Cedar policy it compiles
to. `sat rm <name>` stops a sat and deletes it and its credentials.

## Where things live

Everything `sat` writes is in the sat home: `$CONSTELLATION_HOME`, else
`$XDG_CONFIG_HOME/constellation`, else `~/.config/constellation`.

| Path | Contents |
| --- | --- |
| `sats/<name>/sat.yaml`, `sat.lock` | The sat |
| `credentials/<name>.ref` | The keychain entry or Vault field that holds its credentials |
| `credentials/<name>.json` | Or the credentials themselves (mode 0600) |
| `oauth-clients/<provider>.json` | The OAuth client `sat auth` asked for (mode 0600) |
| `run/docker-compose.yaml`, `run/endpoints.json` | Written by `sat up` |

## Credentials in Vault

To keep a sat's credentials in HashiCorp Vault instead of a file:

```sh
sat auth github-issues --vault secret/team/app
```

This saves them as JSON in the field `github_issues_credentials` of that KV
v2 entry, using the `vault` CLI with your `VAULT_ADDR` and `VAULT_TOKEN`.
From then on `sat up` reads them from Vault, and `sat auth github-issues`
saves new ones there too; `sat auth github-issues --keychain` or `--file`
moves them back. See
[`docs/credentials.md`](docs/credentials.md).

## Commands

| Command | What it does |
| --- | --- |
| `sat connectors [search]` | List the connectors, or those matching a search |
| `sat init [connector]` | Create a sat on a connector, asking which if none given |
| `sat edit <name>` | Change a sat |
| `sat auth <name>` | Get, check and save a sat's credentials |
| `sat up [name...]` | Start every sat, or the named ones |
| `sat down [name...]` | Stop every sat, or the named ones |
| `sat ls` | List sats with their credentials, state and URL |
| `sat connect claude-code [name...]` | Add running sats to Claude Code |
| `sat connect --json [name...]` | Print an MCP config for other clients |
| `sat inspect <name>` | Print a sat's tools and Cedar policy |
| `sat rm <name>` | Delete a sat's credentials, then stop and delete the sat |
| `sat version` | Print the version |

Run `sat <command> --help` for flags.

## More docs

- [`docs/quickstart.md`](docs/quickstart.md): the same steps, then calling
  the sat with curl
- [`docs/sat-command.md`](docs/sat-command.md): every command and flag
- [`docs/runtime.md`](docs/runtime.md): the sat runtime and how it isolates
  the connector
- [`docs/approvals.md`](docs/approvals.md): approving tool calls
- [`docs/credentials.md`](docs/credentials.md): where credentials are kept
  and their format
- [`docs/egress.md`](docs/egress.md): how outbound traffic is restricted
- [`docs/development.md`](docs/development.md): building, testing and the
  repository layout

## License

[Apache-2.0](LICENSE)
