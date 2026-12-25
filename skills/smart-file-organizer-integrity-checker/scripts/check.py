"""Offline verifier. Run with --help for arguments."""

import argparse
import hashlib
import json
import shutil
import sys
import unicodedata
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


def normalized(name):
    return unicodedata.normalize("NFC", name).casefold()


def inspect(plan):
    require(isinstance(plan, list) and plan, "expected nonempty list")
    sources = set()
    targets = set()
    rows = []
    for item in plan:
        require(
            isinstance(item, dict)
            and set(item) == {"source", "target", "sha256"}
            and valid_hash(item["sha256"]),
            "invalid copy entry",
        )
        src, dst = local(item["source"]), local(item["target"])
        key = normalized(str(dst))
        require(key not in targets, "target collision")
        targets.add(key)
        sources.add(normalized(str(src)))
        require(
            all(not p.exists() or p.is_dir() for p in dst.parents),
            "blocked destination directory",
        )
        a = digest(src) if src.exists() else None
        b = digest(dst) if dst.exists() else None
        status = (
            "source_missing"
            if a is None
            else "source_changed"
            if a != item["sha256"]
            else "missing"
            if b is None
            else "match"
            if a == b
            else "conflict"
        )
        rows.append({**item, "source_hash": a, "target_hash": b, "status": status})
    require(not sources.intersection(targets), "target also used as source")
    for name in targets | sources:
        require(
            not any(str(p) in targets for p in Path(name).parents),
            "target blocks another path",
        )
    return rows


def main():
    parser = argparse.ArgumentParser(
        description="Preview or verify an explicit file copy plan"
    )
    sub = parser.add_subparsers(dest="action", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("folder")
    plan.add_argument("sources", nargs="+")
    for action in ("check", "copy"):
        sub.add_parser(action).add_argument("manifest")
    args = parser.parse_args()
    if args.action == "plan":
        items = []
        for name in args.sources:
            src = local(name)
            group = src.suffix[1:].lower() or "other"
            dst = Path(args.folder) / group / src.name
            items.append({"source": name, "target": str(dst), "sha256": digest(src)})
        inspect(items)
        return items, False
    items = read(local(args.manifest))
    rows = inspect(items)
    created = []
    if args.action == "copy" and all(r["status"] in ("match", "missing") for r in rows):
        for row in rows:
            if row["status"] == "match":
                continue
            src, dst = local(row["source"]), local(row["target"])
            require(digest(src) == row["sha256"], "source drift, recheck manifest")
            dst.parent.mkdir(parents=True, exist_ok=True)
            with src.open("rb") as source, dst.open("xb") as target:
                shutil.copyfileobj(source, target)
            require(
                digest(dst) == row["sha256"] == digest(src),
                "copy mismatch, preserve both files and recheck",
            )
            created.append(str(dst))
        rows = inspect(items)
    return {"entries": rows, "created": created}, any(
        row["status"] != "match" for row in rows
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
