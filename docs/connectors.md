# Connector annotations

For how to choose the values and annotate a connector step by step, see
[`annotating-connectors.md`](annotating-connectors.md).

A connector can tell `sat init` and `sat edit` what each tool does and
which arguments name the place it acts in. With this, `sat` does not have
to guess from tool and argument names. A connector that declares nothing
still works, and `sat` keeps guessing for it.

## Effect

Each capability dict in a connector's `CAPABILITIES` list can set
`"effect"` to `"read"`, `"write"` or `"destructive"`:

- `read` reads data and changes nothing.
- `write` creates or changes data.
- `destructive` deletes data or does something that cannot be undone.

The older `"destructive": True` still means `destructive`.

`sat` uses the declared effect when it sorts tools into Read only and Read
and write. Without one, it uses the
`[Destructive — confirm with user before invoking] ` description prefix, then
the tool name: `get_`, `list_`, `search_` and similar read, and anything else
writes. In `--advanced`, effects guessed from the name are marked
`(guessed)`.

`sat.lock` includes the declared effect. `sat` and the runtime refuse a tool
that `sat.yaml` calls `read` when the connector declares it `write` or
`destructive`. `sat edit` raises a kept tool's effect to the one the connector
now declares when that is higher, turns on approval unless it is `read`, and
lists the change as widening.

## Scope roles

A scope role is a kind of place a sat can be limited to, such as a GitHub
account or a repository. A connector declares its roles once:

```python
SCOPE_ROLES = [
    {
        "name": "account",
        "label": "GitHub account",
        "description": "The user or organization whose resources the tools act on.",
        "case_insensitive": True,
    },
    {
        "name": "repository",
        "label": "Repository",
        "description": "A repository name within the account.",
        "case_insensitive": True,
    },
]

serve(adapter=..., capabilities=CAPABILITIES, service_name=..., tags=..., scope_roles=SCOPE_ROLES)
```

An argument names a role with `"x-scope": "<role>"` on its property in
`parameter_schema`. Only top-level arguments can have a role. A connector
fails at startup if an `x-scope` names a role it does not declare.

A capability that touches nothing a sat can be limited to sets
`"unscoped": True`. Examples are the rate limit, emoji and license lists,
and the profile of the user who owns the token.

`constellation_connector.annotations.apply` adds all of this to a generated
capability list without editing it:

```python
from constellation_connector import annotations

CAPABILITIES = annotations.apply(_CAPABILITIES, {
    "github.get_repo": {"effect": "read", "scopes": {"owner": "account", "repo": "repository"}},
    "github.list_org_members": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_rate_limit": {"effect": "read", "unscoped": True},
})
```

It copies each schema before it adds `x-scope`, so property dicts shared
between capabilities are not changed. It raises `ValueError` for an unknown
capability or argument.

## What `sat` does with roles

When a connector declares roles, `sat init` asks one `Limit <label>`
question per role, before the access level. The role's description is shown
with the question. When you answer with one or more values, every argument
with that role is pinned in every tool that takes it. When the schema
requires the argument, so does the pin:

```yaml
owner: {inFold: [madelinecameron, 6rhinos], present: required}
```

`inFold` matches without regard to ASCII case: `6Rhinos` matches `6rhinos`,
but other characters must match exactly, so the Kelvin sign `K` does not
match `k`. It is used when the role sets `case_insensitive`. Otherwise `sat`
writes `eq` for one value and `in` for several. An empty answer means no limit
for that role. A list argument must match in every element, and under
`present: required` or `anyOf` an empty list is refused.

When the schema does not require the argument, the pin has no `present`: the
agent may leave the argument out, and when it passes it, it must match. This
is a tool such as `github.list_followers`, whose `username` defaults to the
signed-in user.

When a tool takes several arguments with the same role and its schema
requires none of them, they are alternatives, like the `org` or `username`
whose repositories `github.list_repos` lists. `sat` then writes
`present: anyOf` on each of them instead, so the agent must pass at least one
of them, and every one it passes must match:

```yaml
org: {inFold: [madelinecameron, 6rhinos], present: anyOf}
username: {inFold: [madelinecameron, 6rhinos], present: anyOf}
```

`anyOf` makes one group of all such arguments at the same level of the pins.
So when one tool has alternatives for two roles, `sat` writes
`present: required` on each of them instead of joining them into one group.

`sat edit` asks every role question again. Its default is every value the
sat pins arguments with that role to, in any tool. The answer replaces every
pin of that role, and the diff marks anything that gives a tool more values
as `WIDENS`.

When a role is limited, Read only and Read and write leave out every tool
that is not `unscoped` and takes no argument with that role, because such a
tool could act outside the limit. `sat` prints how many tools it left out and
their names. You can still add them with Pick tools. If you pick such a tool,
`sat` keeps it and prints a warning that it cannot be limited.
