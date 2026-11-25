# github-issues

Reads, opens and comments on issues in one GitHub repository, using
[`connector-github`](../../connectors/svc-developer-tools/connector-github).

## What it can do

| Tool | Effect | Pins |
| --- | --- | --- |
| `github.get_authenticated_user` | read | |
| `github.get_repo` | read | `owner`, `repo` |
| `github.list_issues` | read | `owner`, `repo` |
| `github.get_issue` | read | `owner`, `repo`; `number` must be a number |
| `github.create_issue` | write, approval | `owner`, `repo`; `assignees` forbidden |
| `github.create_issue_comment` | write | `owner`, `repo`; `number` must be a number; `body` at most 10000 characters |

`github.create_issue` asks the human at the MCP client to approve each new
issue; see [approvals](../../docs/approvals.md).

Every tool is pinned to `owner: example-org` and `repo: [example-repo]`.
Change those two values to the repository the sat should work on with
`sat edit github-issues` (see [Use it](#use-it)). `repo` takes a list, so one
sat can cover several repositories of the same owner.

The connector puts `number` into the request path without escaping it, so a
value like `7/../../../../other-org/other-repo/issues/7` would reach another
repository. The `number` pin only accepts numbers, which closes that path.

## What it can't do

- Edit, close, reopen, lock or delete issues or comments.
- Assign people to new issues.
- Search issues: `github.search_issues` takes a free-text query that can name
  any repository, so it cannot be pinned to one.
- Anything outside issues: code, branches, releases, Actions, gists. GitHub
  treats every pull request as an issue, so `github.get_issue` reads a pull
  request's title and description and `github.create_issue_comment` comments
  on it. Diffs, reviews and merges are not reachable.

## Use it

Copy the sat into your sat home, then save a token, start it and connect
Claude Code. Run the copy from the repository root:

```sh
mkdir -p ~/.config/constellation/sats
cp -r sats/github-issues ~/.config/constellation/sats/
sat edit github-issues    # set owner and repo to your repository
sat auth github-issues
sat up github-issues
sat connect claude-code github-issues
```

If you set `CONSTELLATION_HOME`, copy into `$CONSTELLATION_HOME/sats/`
instead.

`sat edit` asks for the `owner` and `repo` pins, shows what changes and
rewrites `sat.yaml` and `sat.lock`. If you edit `sat.yaml` by hand instead,
run `sat edit github-issues` afterwards: `sat up` refuses to start a sat
whose `sat.lock` does not match its `sat.yaml`.

## Credentials

A fine-grained GitHub personal access token limited to the pinned
repositories, with these repository permissions:

- Issues: read and write
- Metadata: read

`sat auth github-issues` prompts for the token without echoing it, checks it
against GitHub through the connector and saves it in the sat home. It saves
nothing if the check fails.
