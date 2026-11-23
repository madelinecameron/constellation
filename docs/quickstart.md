# Quickstart

Run the `github-issues` sat and call it. You need Docker, Go and `openssl`;
the commands run from the repository root.

Build the sat command and the images:

```sh
make install    # sat and sat-runtime into ~/go/bin; set BINDIR to change
make images
```

Point the sat at your repository by changing `owner` and `repo` in
[`sats/github-issues/sat.yaml`](../sats/github-issues/sat.yaml). The image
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
`constellation` project of [`deploy/compose`](../deploy/compose), which uses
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
[`sats/`](../sats) for credentials and [`deploy/compose`](../deploy/compose) to run
all three.
