# Quickstart

Run a GitHub sat, connect Claude Code to it, and call it with curl. You need
Go 1.26 and Docker.

## Install

From the repository root:

```sh
make install    # sat and sat-runtime into ~/go/bin; set BINDIR to change
```

## Create the sat

```sh
sat init github --name github-issues
```

The first run builds `constellation/sat-base:dev` and
`constellation/connector-github:dev`, which takes a few minutes. Then it
asks:

- **Access**: read only, read and write (you approve each write), or pick
  tools one by one.
- **Limit owner** and **Limit repo**: the repository the sat may touch.
  Leave a field empty to allow any value.

It works out the credentials and the hosts the connector may reach
(`api.github.com`) from the connector, prints the `sat.yaml` it made and,
once you confirm, writes it with `sat.lock` to
`~/.config/constellation/sats/github-issues/`. `--advanced` asks about each
of these too.

To start from the reference sat instead, copy it in; it is already limited
to one repository, which you set with `sat edit`:

```sh
mkdir -p ~/.config/constellation/sats
cp -r sats/github-issues ~/.config/constellation/sats/
sat edit github-issues
```

## Save a token

```sh
sat auth github-issues
```

`sat auth` opens GitHub's page for a new fine-grained token with its name,
expiry (90 days), owner and permissions (Issues: read and write, Metadata:
read) filled in from the sat's tools and pins. Choose the repository under
Repository access, generate the token and paste it. `sat auth` shows only
stars while you paste it, then the stars with its last four characters after
Enter, checks it against GitHub through the connector and saves it in the
system keychain, or in
`~/.config/constellation/credentials/github-issues.json` with mode 0600 when
there is no keychain. It saves nothing if the check fails.

## Start it and connect Claude Code

```sh
sat up
sat connect claude-code
```

`sat up` starts every sat and prints its URL, such as
`http://127.0.0.1:20000/mcp`. `sat connect claude-code` adds it to Claude
Code's user config as `sat-github-issues`; Claude Code runs
`sat token github-issues` to get the bearer token each time it connects. Start a new
Claude Code session to use it.

## Call it with curl

`sat connect --json` prints each sat's URL and token:

```sh
sat connect --json github-issues
```

```json
{
  "mcpServers": {
    "sat-github-issues": {
      "type": "http",
      "url": "http://127.0.0.1:20000/mcp",
      "headers": {
        "Authorization": "Bearer 3f9c…"
      }
    }
  }
}
```

Put both in variables. The sat keeps MCP sessions, so open one first and
send its ID with every call:

```sh
URL=$(sat connect --json github-issues | jq -r '.mcpServers["sat-github-issues"].url')
AUTH=$(sat connect --json github-issues | jq -r '.mcpServers["sat-github-issues"].headers.Authorization')
mcp() {
  curl -s "$URL" \
    -H "Authorization: $AUTH" \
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
curl -s -X DELETE "$URL" -H "Authorization: $AUTH" -H "Mcp-Session-Id: $SID"
```

The second call is denied by the sat's policy and never reaches GitHub. A
tool that needs approval, such as `github.create_issue` in the reference
sat, fails with `APPROVAL_REQUIRED` from curl, which cannot give it; an MCP
client that supports elicitation asks you instead. The last line closes the
session, which would otherwise hold one of the sat's `SAT_MAX_SESSIONS`
slots until it has been idle for 30 minutes.

## Logs and stopping

`sat up` runs the sats with Docker Compose from
`~/.config/constellation/run/docker-compose.yaml`. To see one JSON line per
call, with argument names but no values:

```sh
docker compose --file ~/.config/constellation/run/docker-compose.yaml logs github-issues
```

`sat down` stops every sat. `sat rm github-issues` deletes the sat and its
token and removes it from Claude Code.

The other reference sats under [`sats/`](../sats) work the same way; their
READMEs say which credentials they need.
