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
Change those two values in `sat.yaml` to the repository the sat should work
on. `repo` takes a list, so one sat can cover several repositories of the same
owner.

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

## Credentials

A fine-grained GitHub personal access token limited to the pinned
repositories, with these repository permissions:

- Issues: read and write
- Metadata: read

After `make image-github-issues`, run from the repository root:

```sh
mkdir -p deploy/compose/secrets
sat auth sats/github-issues --image constellation/sat-github-issues:dev \
  --out deploy/compose/secrets/github-issues.json
```

`sat auth` prompts for the token without echoing it, checks it against GitHub
through the connector in the image, and writes the credentials file with mode
0600. It writes nothing if the check fails.

## Lock

`sat.lock` pins `sat.yaml` and the input schema of each capability, and
`make image-github-issues` copies it into the image. After changing `sat.yaml`, run
from the repository root:

```sh
sat lock sats/github-issues --image constellation/sat-github-issues:dev
make image-github-issues
```

The sat refuses to start if its lock does not match `sat.yaml` or the
connector.
