"""Offline verifier. Run with --help for arguments."""

import argparse
import hashlib
import json
import sys
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON field")
    return obj


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def label(value):
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


def local(name):
    require(label(name) and "\\" not in name, "expected a relative path")
    p = Path(name)
    require(
        not p.anchor
        and p.parts
        and ".." not in p.parts
        and p.as_posix() == name
        and ":" not in name,
        "unsafe path",
    )
    require(not any(x.is_symlink() for x in [p, *p.parents]), "symlink in path")
    require(not p.exists() or p.is_file(), "expected regular file")
    return p


def valid_hash(value):
    return (
        label(value)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(
        description="Fingerprint reviewed files or reconcile a checkpoint"
    )
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("fingerprint").add_argument("paths", nargs="+")
    commands.add_parser("verify").add_argument("checkpoint")
    args = parser.parse_args()
    if args.action == "fingerprint":
        return {name: digest(local(name)) for name in args.paths}, False
    plan = read(local(args.checkpoint))
    require(
        isinstance(plan, dict)
        and set(plan) == {"version", "steps"}
        and type(plan["version"]) is int
        and plan["version"] == 1,
        "expected checkpoint version 1",
    )
    steps = plan["steps"]
    require(isinstance(steps, list) and steps, "empty task list")
    results = {}
    seen = set()
    ready = []
    for step in steps:
        require(
            isinstance(step, dict)
            and not set(step) - {"id", "needs", "kind", "outputs", "check"},
            "unexpected step field",
        )
        key, needs, outputs, kind = (
            step[k] for k in ("id", "needs", "outputs", "kind")
        )
        require(
            label(key) and key not in results and kind in ("local", "external"),
            "bad id or kind",
        )
        require(
            isinstance(needs, list) and all(n in results for n in needs),
            "dependency missing, cyclic or out of order",
        )
        require(
            isinstance(outputs, dict) and bool(outputs) == (kind == "local"),
            "local steps require outputs, external steps must have none",
        )
        blocked = [n for n in needs if results[n]["state"] != "completed"]
        files = {}
        for name, expected in outputs.items():
            path = local(name)
            require(name not in seen and name != args.checkpoint, "reused output")
            seen.add(name)
            require(expected is None or valid_hash(expected), "invalid digest")
            actual = digest(path) if path.exists() else None
            status = (
                "previously_verified_missing"
                if actual is None and expected is not None
                else "missing"
                if actual is None
                else "unreviewed"
                if expected is None
                else "matched"
                if actual == expected
                else "changed"
            )
            files[name] = {"status": status, "actual": actual, "expected": expected}
        statuses = {item["status"] for item in files.values()}
        state = "uncertain"
        if not blocked and kind == "local":
            if statuses == {"matched"}:
                state = "completed"
            elif statuses == {"missing"} and all(
                value is None for value in outputs.values()
            ):
                state = "pending"
                ready.append(key)
        results[key] = {
            "state": state,
            "files": files,
            "blocked_by": blocked,
            "manual_reconciliation": kind == "external",
        }
    return {"steps": results, "ready_for_review": ready}, any(
        s["state"] != "completed" for s in results.values()
    )


if __name__ == "__main__":
    try:
        report, review = main()
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
        sys.exit(int(bool(review)))
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        OverflowError,
        RecursionError,
    ) as error:
        print(
            "Check failed",
            str(error) if type(error) is ValueError else type(error).__name__,
            file=sys.stderr,
        )
        sys.exit(2)
