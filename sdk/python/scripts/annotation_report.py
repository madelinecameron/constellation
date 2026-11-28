"""Summarize a connector's capabilities for annotating, and check its annotations.

    python annotation_report.py summarize <connector-dir> [--start N] [--end N]
    python annotation_report.py check <connector-dir> [--strict]

Run it with the connector's requirements and the SDK installed, for example:

    uv run --no-project --with sdk/python --with-requirements <dir>/requirements.txt \\
        python sdk/python/scripts/annotation_report.py check <dir>
"""

import argparse
import collections
import importlib
import json
import re
import sys
from pathlib import Path

EFFECTS = ("read", "write", "destructive")
SCOPE_WORD = re.compile(
    r"^(owner|repo|repository|org|organization|workspace|team|project|account|"
    r"calendar|folder|drive|channel|zone|site|board|base|space|bucket|domain|"
    r"database|namespace|environment|store|shop|mailbox|server|guild|tenant|"
    r"username|user|login)(_?(id|name|slug|key|gid))?$"
)


def load(connector_dir):
    path = Path(connector_dir).resolve()
    sys.path.insert(0, str(path))
    caps = importlib.import_module("capabilities").CAPABILITIES
    try:
        roles = importlib.import_module("annotations").SCOPE_ROLES
    except (ModuleNotFoundError, AttributeError):
        roles = []
    return caps, roles


def describe(prop):
    kind = prop.get("type", "?")
    kind = "|".join(kind) if isinstance(kind, list) else str(kind)
    if "enum" in prop:
        kind += "|enum"
    text = prop.get("description", "")
    return kind + (": " + text[:80] if text else "")


def summarize(args):
    caps, _ = load(args.dir)
    out = []
    for cap in caps[args.start : args.end]:
        schema = cap.get("parameter_schema", {})
        out.append(
            {
                "id": cap["capability_id"],
                "d": cap.get("description", "")[:160],
                "destructive": bool(cap.get("destructive")),
                "params": {
                    k: describe(v) for k, v in schema.get("properties", {}).items()
                },
                "required": schema.get("required", []),
            }
        )
    json.dump(out, sys.stdout, indent=1)
    print()


def check(args):
    caps, roles = load(args.dir)
    role_names = {r["name"] for r in roles}
    problems, effects = [], collections.Counter()
    unscoped, no_scope, unmapped = [], [], []
    for cap in caps:
        cid = cap["capability_id"]
        effect = cap.get("effect")
        if effect is None and cap.get("destructive") is True:
            effect = "destructive"
        if effect not in EFFECTS:
            problems.append(f"{cid}: no effect")
        effects[effect] += 1
        if cap.get("destructive") is True and effect != "destructive":
            problems.append(f"{cid}: legacy destructive flag with effect {effect}")
        props = cap.get("parameter_schema", {}).get("properties", {})
        scoped = {k: v["x-scope"] for k, v in props.items() if "x-scope" in v}
        for arg, role in scoped.items():
            if role not in role_names:
                problems.append(f"{cid}: {arg} names undeclared role {role!r}")
        if cap.get("unscoped"):
            unscoped.append(cid)
            if scoped:
                problems.append(f"{cid}: unscoped but has scope arguments")
        elif not scoped:
            no_scope.append(cid)
        for arg, prop in props.items():
            if (
                arg not in scoped
                and prop.get("type") == "string"
                and SCOPE_WORD.match(arg)
            ):
                unmapped.append(f"{cid}.{arg}")

    print(f"capabilities: {len(caps)}")
    print(
        "effects: " + ", ".join(f"{k}={v}" for k, v in sorted(effects.items(), key=str))
    )
    print(f"roles: {', '.join(sorted(role_names)) or '(none)'}")
    print(f"unscoped: {len(unscoped)}")
    print(
        f"no scope argument and not unscoped (left out when a role is limited): {len(no_scope)}"
    )
    if args.verbose:
        for cid in no_scope:
            print(f"  {cid}")
    print(
        f"scope-looking arguments without x-scope (review; targets are fine): {len(unmapped)}"
    )
    if args.verbose:
        for name in unmapped:
            print(f"  {name}")
    for p in problems:
        print(f"PROBLEM {p}")
    if problems or (args.strict and unmapped):
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summarize")
    s.add_argument("dir")
    s.add_argument("--start", type=int, default=0)
    s.add_argument("--end", type=int, default=None)
    s.set_defaults(func=summarize)
    c = sub.add_parser("check")
    c.add_argument("dir")
    c.add_argument(
        "--strict",
        action="store_true",
        help="fail on scope-looking arguments without x-scope",
    )
    c.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="list tools and arguments, not just counts",
    )
    c.set_defaults(func=check)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
