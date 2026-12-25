"""Offline verifier. Run with --help for arguments."""

import argparse
import csv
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


def verify(row):
    require(
        isinstance(row, dict)
        and not set(row)
        - {"id", "claim", "source", "sha256", "page", "quote", "assessment", "reason"},
        "invalid ledger row",
    )
    require(label(row["id"]) and label(row["claim"]), "missing claim or id")
    decision = row.get("assessment", "not_assessed")
    require(
        decision in ("supported", "partial", "unsupported", "not_assessed"),
        "unknown assessment",
    )
    require(
        label(row.get("reason"))
        or (decision == "not_assessed" and "reason" not in row),
        "review reason required",
    )
    status = "uncited"
    actual = ""
    if any(field in row for field in ("source", "sha256", "page", "quote")):
        path = local(row["source"])
        page = row["page"]
        require(
            type(page) is int
            and page >= 1
            and label(row["quote"])
            and valid_hash(row["sha256"]),
            "invalid page, passage or digest",
        )
        if not path.exists():
            status = "missing_source"
        else:
            raw = path.read_bytes()
            actual = hashlib.sha256(raw).hexdigest()
            if actual != row["sha256"]:
                status = "source_changed"
            else:
                pages = raw.decode("utf-8-sig").split("\f")
                status = (
                    "matched"
                    if page <= len(pages) and row["quote"] in pages[page - 1]
                    else "passage_missing"
                )
    return {
        **row,
        "assessment": decision,
        "actual_hash": actual,
        "citation": status,
        "effective": decision if status == "matched" else "not_assessed",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Check page citations and preserve human judgments"
    )
    parser.add_argument("ledger", nargs="?")
    parser.add_argument("--fingerprint")
    parser.add_argument("--csv")
    args = parser.parse_args()
    if args.fingerprint:
        require(not args.ledger and not args.csv, "use fingerprint separately")
        return {"sha256": digest(local(args.fingerprint))}, False
    data = read(local(args.ledger))
    require(isinstance(data, list) and data, "empty ledger")
    rows = [verify(item) for item in data]
    require(len({r["id"] for r in rows}) == len(rows), "repeated id")
    if args.csv:
        columns = [
            "id",
            "claim",
            "source",
            "sha256",
            "actual_hash",
            "page",
            "quote",
            "citation",
            "assessment",
            "reason",
            "effective",
        ]
        with local(args.csv).open("x", encoding="utf-8", newline="") as output:
            writer = csv.writer(output, quoting=csv.QUOTE_ALL)
            writer.writerow(columns)
            for row in rows:
                writer.writerow(
                    [
                        "'" + v if isinstance(v, str) and v else v
                        for v in (row.get(k, "") for k in columns)
                    ]
                )
    return rows, any(r["effective"] != "supported" for r in rows)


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
