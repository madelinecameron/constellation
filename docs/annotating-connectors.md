# Annotating a connector

This guide is for adding effect and scope annotations to a connector, the
way `connector-github` has them. [`connectors.md`](connectors.md) describes
the format and what `sat` does with it. This guide covers how to choose the
values, how to wire them in, and how to check the result, for one
connector and for many.

A connector without annotations still works. `sat` guesses effects from
tool names and has no scope roles to ask about, so a sat limited to one
account or repository can only be pinned on argument names it recognizes.
Annotating fixes both.

## What you produce

For a connector in `connectors/<svc>/<connector>/`:

| File | Change |
| --- | --- |
| `annotations.py` | New. `SCOPE_ROLES` and `ANNOTATIONS`, as data |
| `capabilities.py` | Two lines: import `annotations.apply` and apply `ANNOTATIONS` at the end |
| `main.py` | Pass `scope_roles=SCOPE_ROLES` to `serve()` |
| `test_annotations.py` | New. Every capability is annotated, plus spot checks |
| `sats/*/sat.lock` | Relocked, for every reference sat on this connector |

Keep the annotations in `annotations.py` rather than editing each
capability dict. The annotations then sit together and can be reviewed as
data. `capabilities.py` is often generated and can be tens of thousands of
lines long.

## Choosing the values

### Effect

Every capability gets exactly one effect:

| Effect | Use for | Examples |
| --- | --- | --- |
| `read` | Reads and changes nothing | `get_*`, `list_*`, `search_*`, `check_*`, `compare_*`, `render_markdown` |
| `write` | Creates or changes something that can be changed back or set again | create, update, set, add, merge, lock, star, follow, dispatch, rerun, mark as read |
| `destructive` | Deletes, rewrites history, or takes away something that cannot be brought back with another call | `delete_*`, `remove_*`, `revoke_*`, `transfer_*`, `clear_*`, `replace_*` (replaces a whole list), `force_*`, `update_refs`, `update_git_ref` |

The effect decides what `sat init` offers by default:
- **Read only** gets `read` tools.
- **Read and write** adds `write` tools, each needing approval.
- `destructive` tools are only added when someone picks them.

Over-marking tools as destructive therefore hides them. Under-marking makes
them easy to grant.

Rules:

- **Judge by the API call, not the HTTP verb.** A `POST` that only renders
  or computes, such as `render_markdown` or `generate_release_notes`, is
  `read`. A `GET` that has a side effect, such as starting an export, is
  `write`.
- **Changing is not deleting.** If a later call can undo the change, use
  `write`. Examples: lock and unlock, archive and unarchive, star and
  unstar, follow and unfollow.
- **Anything that can delete refs or rewrite history is destructive.**
  This holds even when most calls only move a branch forward. GitHub's
  `update_refs` and `update_git_ref` take `force` and can delete refs, so
  both are `destructive`.
- **Cancelling or revoking access is destructive.** Cancelling an
  invitation, a sponsorship or a Copilot seat, or turning a member into an
  outside collaborator, cannot be undone by another call. The invitation
  or seat has to be granted again from scratch.
- **Decide overwrites one at a time.** `set_*` and `put_*` that replace a
  whole configuration lose the old value. GitHub marks configuration
  setters `write`, because setting the value again restores it. Use
  `destructive` when the overwrite drops data the caller may not have
  seen, such as `set_issue_labels`, which replaces all of an issue's
  labels.
- **Treat the legacy flag as unreliable.** Older connectors put
  `"destructive": True` on every tool that changes anything.
  `annotations.apply` refuses any effect other than `destructive` on such a
  tool, so remove the flag from `capabilities.py` for each tool you mark
  `write`. GitHub had 623 flagged tools, and 449 of them became `write`.
- When unsure between `write` and `destructive`, prefer `destructive` and
  leave a note in the PR.

### Scope roles

A role is a kind of place a sat can be limited to. Most connectors need
one or two:

| Connector | Roles |
| --- | --- |
| GitHub, GitLab | `account` (user or org), `repository` |
| Slack, Discord | `workspace`, `channel` |
| Google Calendar | `calendar` |
| Google Drive | `drive`, `folder` |
| Cloudflare | `account`, `zone` |
| Airtable | `base`, `table` |
| Gmail, Fastmail | none, or `mailbox` when tools take one |

Each role needs:
- **`name`:** used in `x-scope`. Lowercase, and unique within the connector.
- **`label`:** shown as the question "Limit <label>", for example
  "GitHub account".
- **`description`:** one line shown under the question.
- **`case_insensitive`:** true when the service treats `Foo` and `foo` as
  the same value, like GitHub logins and repository names. Domain names
  are also case-insensitive. IDs usually are not.

Add a role only for arguments the user would want to limit and can name. A
role whose values are opaque IDs that nobody can list or recognize gives a
question nobody can answer.

### Which arguments get `x-scope`

Give an argument a role when its value names **where the call acts**:
- the owner of the repository being read or changed
- the org whose members are listed
- the user whose repositories are listed

Leave out arguments that name **who or what the call acts on**, inside
that place:
- the collaborator to add
- the user to follow or block
- the assignee or reviewer
- the member being removed

`check_collaborator(owner, repo, username)` scopes `owner` and `repo` but
not `username`.

Rules:

- **Only top-level string arguments can have a role.** Nested and
  non-string arguments can't. The SDKs enforce this: `annotations.apply`,
  the Python servicer and the JS server all refuse an `x-scope` anywhere
  else.
- **Mark alternatives, and don't require them.** If a tool takes several
  arguments with the same role and requires none of them, they are
  alternatives. `list_repos` takes `org` or `username`. Map them all, and
  leave them optional in the schema: `sat` then writes `present: anyOf`, so
  the agent must pass one and each one passed must match.
- **Map optional arguments too.** When a role is limited, optional scope
  arguments may be left out. Present means it must match; absent passes.
  If leaving one out makes the call act on "everything the token can
  see", mention the tool in the PR.
- **Know the limits.** Mention these tools in the PR:
  - Tools with two account/repository pairs (`transfer_issue`,
    `create_repo_from_template`) are pinned one argument at a time. Map
    them anyway.
  - An argument that packs a scope into a larger value can't be pinned.
    `create_pull`'s `head` takes `owner:branch`, so it stays unscoped.
  - A list of scopes can't be pinned. `create_variant_analysis` takes
    `repositories` and `repository_owners` as lists, so they stay
    unscoped.

### Unscoped

Set `"unscoped": True` only when the tool touches nothing that belongs to
any account or place. Examples: rate limits, API metadata, emoji and
license lists, gitignore templates, and the token owner's own profile.

When a role is limited, `sat` keeps unscoped tools and leaves out every
other tool that has no argument with that role. So be strict:
- Search tools are not unscoped. They can reach anything the token can
  see.
- Notifications, gists, "my issues" and public firehose lists (all users,
  all repositories) are not unscoped either.

## Steps for one connector

Commands run from the repository root. `D` is the connector directory:

```sh
D=connectors/svc-developer-tools/connector-github
RUN="uv run -q --no-project --with ./sdk/python --with-requirements $D/requirements.txt"
```

1. **Look at what you are annotating.** This prints indented JSON with
   one entry per tool, giving its id, description, legacy flag, and
   arguments with their types and descriptions:

   ```sh
   $RUN python sdk/python/scripts/annotation_report.py summarize $D > /tmp/tools.json
   ```

2. **Write `$D/annotations.py`:**

   ```python
   """Effect and scope annotations for the GitHub capabilities."""

   SCOPE_ROLES = [
       {"name": "account", "label": "GitHub account",
        "description": "User or organization login whose resources the call acts on",
        "case_insensitive": True},
   ]

   ANNOTATIONS = {
       "github.get_rate_limit": {"effect": "read", "unscoped": True},
       "github.get_repo": {"effect": "read", "scopes": {"owner": "account", "repo": "repository"}},
       "github.list_repos": {"effect": "read", "scopes": {"org": "account", "username": "account"}},
       ...
   }
   ```

   Every capability needs an entry. Leave out `unscoped` when it is false,
   and `scopes` when there are none. Keep the entries sorted by id.

3. **Wire it in.** At the end of `capabilities.py`:

   ```python
   from annotations import ANNOTATIONS
   from constellation_connector import annotations as _annotations

   CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
   ```

   And in `main.py`, pass `scope_roles=SCOPE_ROLES` to `serve()`. The
   servicer refuses to start if an `x-scope` names an undeclared role.

4. **Remove the legacy flag** from tools you marked `write`. `apply`
   raises `ValueError` for each one you miss.

5. **Check:**

   ```sh
   $RUN python sdk/python/scripts/annotation_report.py check $D -v
   ```

   This prints counts per effect, the unscoped tools, and the tools a
   limited sat will leave out. It fails on:
   - a missing effect
   - a legacy flag that disagrees with the effect
   - an undeclared role
   - an unscoped tool that has scope arguments

   It also lists string arguments that look like scopes but have no
   `x-scope`. Go through that list: most are targets, but any real scope you
   missed shows up there.

6. **Test.** Add `test_annotations.py`; see `connector-github`'s for a
   model. Assert that every capability is annotated, and spot-check the
   cases that matter for this service: a scope, a target that is not a
   scope, an unscoped tool, a search tool that is not unscoped. Then run:

   ```sh
   (cd $D && uv run -q --no-project --with pytest --with ../../../sdk/python \
       --with-requirements requirements.txt python -m pytest -q)
   ```

7. **Build the image and look at what it serves:**

   ```sh
   make image-connector-<short-name>     # e.g. image-connector-github
   docker run --rm --network none --entrypoint python \
       constellation/connector-<short-name>:dev main.py --print-capabilities | head
   ```

   The output should contain `effect`, `unscoped`, `x-scope` inside
   `parameterSchemaJson`, and `scopeRoles`.

8. **Relock the reference sats.** Lock hashes include the effect,
   `unscoped` and the schema with its `x-scope`, so they change. `make
   relock` rebuilds the reference sats' connector images and rewrites every
   committed `sats/*/sat.lock`. A new reference sat's connector must be
   listed in `E2E_CONNECTORS` in the Makefile. Then run `make e2e`.

9. **Try it in a sat.** In a temporary home, run `sat init <connector>`.
   Answer the role questions, then check that:
   - the questions read well
   - the left-out list is what you expect
   - `sat inspect` shows `inFold` or `in` pins, with `present: required`
     on required arguments, `anyOf` for alternatives, and no `present` on
     other optional arguments

   Run `sat up` with a fake token and call a tool outside the limit: it
   must return `POLICY_DENIED`.

## Doing the other connectors

There are about 130 connector directories. Work through them in this
order:
1. connectors that the reference sats use
2. connectors that people are setting up sats for
3. everything else

A connector left alone keeps working on the guesses.

For a large connector, split the classifying, then merge the results and
check them in one place. This is how GitHub's 1,236 tools were done:

1. **Split.** Run `summarize --start N --end M` to cut the capabilities
   into slices of 100 to 150 tools.
2. **Classify each slice on its own.** A person or an agent works from the
   summary and the rules above, and writes a JSON file of
   `{id: {"effect", "unscoped", "scopes"}}`, with notes on judgment calls.
   The slices don't depend on each other, so they can be done in parallel.
   Give every classifier the same rules and the same role names.
3. **Merge and validate.** Check that:
   - every capability appears exactly once
   - every mapped argument exists and is a string
   - names agree with effects: every `delete_*` is destructive, and every
     `list_*` and `get_*` is read
   - each `owner`-like argument is mapped the same way in every tool

   Slice edges are where tools go missing, so count them.
4. **Write `annotations.py`** from the merged data, then do steps 3 to 9
   above.
5. **Read the notes and the `check -v` lists** before opening the PR. The
   few dozen judgment calls are what a reviewer should see.

Small connectors (under about 50 tools) are quicker to annotate by hand in
one pass.

## Review checklist

- Every capability has an effect, and `check` passes.
- No tool is both `write` and carries `"destructive": True`.
- Each role has a label and description a user understands, and the right
  `case_insensitive`.
- Targets (collaborator, assignee, member, user to follow) have no
  `x-scope`.
- Unscoped tools really touch nothing account-specific. In particular, no
  search tools.
- The left-out count for a limited sat is plausible, and its biggest
  groups make sense: search, the token owner's own data, ID-only lookups.
- Reference sats are relocked, and `make e2e` passes.
