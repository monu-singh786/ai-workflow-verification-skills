"""Offline verifier. Run with --help for arguments."""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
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


def timestamp(line):
    match = re.fullmatch(
        r"(?:Due|Deadline): ([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?:Z|[+-](?:0[0-9]|1[0-3]):[0-5][0-9]|[+-]14:00))",
        line,
        re.I,
    )
    if not match or line.endswith("-00:00"):
        return None
    try:
        return datetime.fromisoformat(match[1].upper().replace("Z", "+00:00"))
    except ValueError:
        return None


def snapshot(data, prior=None):
    require(
        isinstance(data, dict)
        and set(data) == {"source", "items"}
        and isinstance(data["items"], list),
        "invalid snapshot",
    )
    raw = local(data["source"]).read_bytes()
    lines = raw.decode("utf-8-sig").splitlines()
    sections = {}
    heading = None
    for n, line in enumerate(lines, 1):
        title = re.fullmatch(r"#{1,6} +(.+)", line)
        if title:
            heading = title[1].strip()
        elif line.strip():
            sections[n] = heading
    ledger = {}
    cited = set()
    for item in data["items"]:
        require(
            isinstance(item, dict)
            and not set(item) - {"id", "line", "section", "quote", "replaces"},
            "invalid item",
        )
        key, n, section, quote = (item[k] for k in ("id", "line", "section", "quote"))
        require(
            label(key) and key not in ledger and label(section) and label(quote),
            "duplicate id or empty field",
        )
        require(
            type(n) is int
            and n not in cited
            and sections.get(n) == section
            and lines[n - 1] == quote,
            "line or section mismatch",
        )
        if "replaces" in item:
            require(
                prior is not None
                and key in prior
                and item["replaces"] == key
                and prior[key]["section"] == section,
                "unverified replacement link",
            )
        cited.add(n)
        ledger[key] = item
    return ledger, {
        "source": data["source"],
        "sha256": hashlib.sha256(raw).hexdigest(),
        "uncatalogued_lines": sorted(set(sections) - cited),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Compare cited Markdown lines in two ordered versions"
    )
    parser.add_argument("versions")
    config = read(local(parser.parse_args().versions))
    require(
        isinstance(config, dict) and set(config) == {"previous", "current"},
        "provide two snapshots",
    )
    old, a = snapshot(config["previous"])
    new, b = snapshot(config["current"], old)
    require(
        not local(a["source"]).samefile(local(b["source"])) and (old or new),
        "need distinct versions and at least one entry",
    )
    changes = {}
    review = bool(a["uncatalogued_lines"] or b["uncatalogued_lines"])
    for key in sorted(old.keys() | new.keys()):
        before, after = old.get(key), new.get(key)
        t1 = timestamp(before["quote"]) if before else None
        t2 = timestamp(after["quote"]) if after else None
        if not after:
            state = "omitted_review"
        elif not before:
            state = "added"
        elif (
            before["section"] == after["section"] and before["quote"] == after["quote"]
        ):
            state = "unchanged"
        elif "replaces" in after and t1 and t2 and t1 != t2:
            state = "superseded_by_declared_replacement"
        else:
            state = "changed_review"
        uncertain = state.endswith("review") or t2 is None
        review = review or uncertain
        changes[key] = {
            "previous": before,
            "current": after,
            "change": state,
            "precise_current": t2.isoformat() if t2 else None,
            "requires_review": uncertain,
        }
    return {"previous": a, "current": b, "changes": changes}, review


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
