# The `sat` command

```sh
make install    # sat and sat-runtime into ~/go/bin; set BINDIR to change
```

`sat` keeps every sat in the sat home: `$CONSTELLATION_HOME`, else
`$XDG_CONFIG_HOME/constellation`, else `~/.config/constellation`. Sats are
named by their directory under `<home>/sats/`. A name is lowercase letters,
digits and `-`, and starts with a letter.

`sat` builds connector images from the checkout it was installed from. Set
`CONSTELLATION_REPO` to use another checkout; without either, it looks for
one above the current directory. Images are built only when missing:

- `constellation/sat-base:dev`: the runtime, Python and the connector SDK.
- `constellation/connector-<name>:dev`: sat-base plus one connector, e.g.
  `constellation/connector-github:dev`. Every sat on that connector runs
  this image, with its own sat directory mounted read-only at `/sat`.
  `sat init` writes it as `connector.image` in `sat.yaml`, but `sat up`
  always runs the image built from `connector.name`, so changing
  `connector.image` has no effect and `sat edit` lists it as neutral.

Exit codes: 0 success, 2 any error.

## `sat connectors [<search>]`

List the connectors a sat can be created on, with their category. With a
search term, list only those whose name or category contains it, ignoring
case: `sat connectors calendar`.

## `sat init [<connector>] [--name <name>] [--advanced] [--rebuild]`

Create a sat on a connector, named with or without its `connector-` prefix
(`github` or `connector-github`). Without a connector, `sat init` asks which
one, with a list you can filter by typing. A name that matches no connector
fails and suggests the connectors whose names contain it. Two connectors share
the name `apple`; name them with their category: `calendar/apple` or
`contacts/apple`. The sat is named after the connector
unless `--name` is given; `sat init` fails if a sat of that name exists.

It builds the images if they are missing, asks for the sat's access level
(read only, read and write with approval for each write, or picked tools)
and what to limit the sat to, and infers the credentials and egress hosts from the connector: a pasted token
(`api_key`) for providers whose connector takes a personal token, such as
GitHub, GitLab, Slack, Notion, Asana and Todoist, else `oauth2` when the tools
name OAuth scopes. It prints the
`sat.yaml`, asks before writing, and writes `sat.yaml` and `sat.lock` to
`<home>/sats/<name>/`. It needs an interactive terminal.

The limit questions depend on the connector:

- If the connector declares scope roles (see
  [`connectors.md`](connectors.md)), `sat init` asks one `Limit <label>`
  question per role before the access level, such as `Limit GitHub account`
  and `Limit Repository`. Answer with one value, or several separated by
  commas. Every argument with that role is pinned in every tool that takes
  it. An argument the tool requires stays required (`present: required`); an
  optional one may be left out but must match when given. When a tool takes
  several optional arguments with the role and requires none of them, at
  least one of them becomes required (`present: anyOf`). ASCII case is
  ignored (`inFold`) when the role is case-insensitive. An empty answer means
  no limit. When a role is
  limited, Read only and Read and write leave out tools that cannot be
  limited to it, and `sat` prints how many and which ones. You can add them
  with Pick tools, but `sat` warns that they can act outside the limit.
- Otherwise it asks after the access level for a value for each scope
  argument it finds by name, such as `owner` and `repo`.

Tools are sorted into read and write by the effect the connector declares.
When the connector declares none, the effect is guessed from the tool name.

| Flag | Meaning |
| --- | --- |
| `--name <name>` | Name of the new sat. Default: the connector's name without `connector-`. |
| `--advanced` | Also ask for each tool's effect, approval and argument pins, the credentials and the egress hosts. Effects guessed from the tool name are marked `(guessed)`. |
| `--rebuild` | Rebuild the sat-base and connector images even if they exist. |

## `sat edit <name> [--advanced] [--rebuild]`

Ask the `sat init` questions again, starting from the sat's current
`sat.yaml`, list what changed with anything that widens access marked
`WIDENS`, and rewrite `sat.yaml` and `sat.lock`. A tool whose parameter
schema in the connector changed since the sat was locked is listed as
widening too, since it may now take arguments no pin covers. When anything
widens, `sat edit` says so and the "Write?" question defaults to no. Run it
after editing `sat.yaml` by hand, or after the connector's tool schemas
changed, to lock the sat again. Takes `--advanced` and `--rebuild` like
`sat init`.

Each role question defaults to every value the sat pins that role to, in
any tool, and the answer replaces every pin of that role. A kept tool whose
connector now declares a higher effect is raised to it, with approval unless
it only reads, and listed as widening. Changing an `in` pin to `inFold`
widens even with the same values, since case variants then match.

## `sat auth <name>`

Get the sat's credentials, check them against the service through the
connector, and save them. For an `api_key` credential it prompts for each
field and shows one star per character as it is typed or pasted; after
Enter it shows the stars with the last four characters (values of 12 or
more characters), so you can check the right value landed. For providers that take a personal token it first
opens the page that creates one, and prints its URL. For GitHub that page is
a new fine-grained token with the name, a 90-day expiry, the owner pin as
resource owner and the least permissions the sat's tools need filled in; if a
tool needs a permission `sat auth` cannot map, it opens a classic token with
the scopes the connector declares instead. For GitLab the name and
`read_api` or `api` scope are filled in. For `oauth2` it opens the provider's consent page
for the scopes in `sat.yaml` (and prints the URL), receives the redirect on
`http://127.0.0.1:8976/callback` and keeps the access token, refresh token and
client. It saves nothing if the check fails.

The OAuth client comes from `--client-id` and `--client-secret`, else
`$SAT_OAUTH_CLIENT_ID` and `$SAT_OAUTH_CLIENT_SECRET`, else the client saved
for the provider in `<home>/oauth-clients/<provider>.json`. With none of
these, `sat auth` prints where to create an OAuth app and the redirect URI to
register, then asks for the client ID and the secret (masked the same way; providers
that take PKCE without a secret, such as GitLab and Microsoft, accept an
empty one). Google services share one `google` client and Microsoft services
one `microsoft` client. `sat auth` saves a client it asked for right away, so
running it again after a failed sign-in does not ask again; a client given
with the flags or variables replaces the saved one once it signs in. Without a terminal, `sat auth` fails with the same steps and the flags to
pass instead.

A new sat's credentials go to the system keychain. When saving there fails,
for example because there is no keychain, it is locked or the credentials are
too large for it, `sat auth` says why and saves them to
`<home>/credentials/<name>.json` (mode 0600) instead. It always prints where
it saved them. With none of `--keychain`, `--vault` or `--file`, a sat
that already has credentials keeps them where they are. See [`credentials.md`](credentials.md).

| Flag | Meaning |
| --- | --- |
| `--provider <id>` | Credential provider to authorize when `sat.yaml` declares several. |
| `--field <name>` | `api_key` field to prompt for; repeatable. Default `access_token`. |
| `--client-id <id>` | OAuth client ID, or `$SAT_OAUTH_CLIENT_ID`. |
| `--client-secret <secret>` | OAuth client secret, or `$SAT_OAUTH_CLIENT_SECRET`, which keeps it out of the process list. |
| `--var <name>=<value>` | OAuth provider URL variable, e.g. `tenant=contoso`; repeatable. |
| `--listen <addr>` | Loopback address for the OAuth redirect. Default `127.0.0.1:8976`, so the redirect URI is `http://127.0.0.1:8976/callback`. Use another when that port is taken, and register `http://<addr>/callback` with the provider. |
| `--timeout <duration>` | How long to wait for the OAuth redirect and the check. Default `5m`. |
| `--no-verify` | Save without checking against the connector. |
| `--keychain` | Save to the system keychain. Fails when that does not work, and then saves nothing: run `sat auth` again, with `--file` to save to a file. |
| `--vault <path>` | Save to this Vault KV v2 entry, e.g. `secret/team/app`. Later commands read the sat's credentials from there. |
| `--file` | Save to `<home>/credentials/<name>.json`. |

Only one of `--keychain`, `--vault` and `--file` can be given. Moving a sat
to another store deletes the old copy; when that fails, `sat auth` prints
where the old copy is and the command that deletes it.

## `sat up [name...]`

Start every sat, or the named ones. For each sat, `sat up`:

1. checks that `sat.lock` matches `sat.yaml`, and that credentials are saved
   if `sat.yaml` declares any;
2. builds the connector image if it is missing;
3. gives the sat a port on `127.0.0.1`, the first free one from 20000 up, and
   a random 32-byte bearer token, both kept in `<home>/run/endpoints.json`
   so they stay the same across runs. If another process has taken a
   sat's port since, the sat moves to a free one and keeps its token; run
   `sat connect` again for clients that use the old URL. Two `sat up` runs
   at once take turns allocating ports, so they never hand out the same one;
4. writes `<home>/run/docker-compose.yaml` (mode 0600);
5. creates the container afresh, starts it, streams the credentials into
   its in-memory `/run/secrets` with `docker exec`, owned by UID 10001 with
   mode 0400, and waits until it is healthy.

It starts the sats one at a time and prints each one's URL. A sat that
fails a check, fails to start or does not become healthy is reported with
the reason and its container is removed; the others still start, and
`sat up` exits non-zero. A sat whose `sat.yaml` no longer loads is left out
of the compose file; if a container from an earlier `sat up` still runs for
it, `sat up` stops it, since it no longer matches `sat.yaml`.

The generated Compose project is `constellation` for the default home and
`constellation-<hash>` for any other, so two homes never share containers.
Each container is read-only, has its own network, drops every capability
except `SETUID`, `SETGID`, `SETPCAP` and `NET_ADMIN`, runs with
`no-new-privileges`, and gets the memory and CPU limits from `sat.yaml`
(default 256 MiB and half a CPU) and a limit of 512 processes. A sat with
credentials is not restarted by Docker, since its credentials are gone once
its container stops; run `sat up` again after a reboot.

## `sat down [name...]`

Stop and remove the containers of every sat, or of the named ones, with
their copies of the credentials. Ports and tokens are kept. A named sat
that is not in the compose file, such as one whose `sat.yaml` stopped
loading after it was started, is found by its Compose labels and removed
too.

## `sat ls`

List every sat with its connector, whether its credentials are `stored`,
`missing` or `not needed`, its container state and its URL. A sat whose
credential store cannot be reached shows `error: <reason>` there, with the
full error on stderr, and the other sats are still listed.

## `sat connect claude-code [name...]`

Register every running sat, or the named ones, with Claude Code in its user
scope as `sat-<name>`. A sat that `sat up` gave a port but whose container
is not running is skipped with a message. For each sat it runs `claude mcp remove --scope user sat-<name>`,
then

```sh
claude mcp add-json --scope user sat-<name> \
  '{"type":"http","url":"<url>","headersHelper":"CONSTELLATION_HOME=<home> <path to sat> token <name>"}'
```

The bearer token is in neither the command line nor Claude Code's config.
Each time Claude Code connects to the sat it runs the `headersHelper`
command, and `sat token <name>` prints `{"Authorization": "Bearer <token>"}`
from `<home>/run/endpoints.json`. If you move the `sat` binary or the sat
home, run `sat connect claude-code` again.

## `sat connect --json [name...]`

Print an MCP config for other clients, with the running sats only:

```json
{
  "mcpServers": {
    "sat-github-issues": {
      "type": "http",
      "url": "http://127.0.0.1:20000/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

## `sat inspect <name>`

Print the sat's connector, tools with their effects, approvals and pins,
whether its credentials are saved, its egress hosts and limits, and the Cedar
policy `sat.yaml` compiles to.

## `sat rm <name> [--yes] [--keep-credentials]`

Delete the sat's credentials (from Vault too, if saved there), then stop the
sat, delete its directory and its port and token, and remove `sat-<name>`
from Claude Code if it is registered. Asks first unless `--yes` is given.

The credentials go first, so if their store cannot be reached (for example
Vault is down) `sat rm` stops before removing anything and says so. Fix
access and run it again, or pass `--keep-credentials` to remove the sat and
leave its credentials where they are; `sat rm` then prints where they are
and the command that deletes them.

## `sat version`

Print the version.
