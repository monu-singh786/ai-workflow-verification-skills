"""Build explicit standalone archives and exercise only the extracted copies."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0-rc.1"
SKILLS = {
    "ai-task-recovery-progress-verifier": [
        ["ready.txt"],
        ["verify", "example.json"],
        1,
    ],
    "smart-file-organizer-integrity-checker": [
        ["ready.txt"],
        ["check", "example.json"],
        1,
    ],
    "csv-data-reconciliation-audit": [
        ["before.csv", "after.csv", "lookup.csv"],
        ["example.json"],
        0,
    ],
    "document-deadline-change-tracker": [["v1.md", "v2.md"], ["example.json"], 1],
    "research-claim-evidence-tracker": [["trial.txt"], ["example.json"], 1],
}
COMMON = [
    "SKILL.md",
    "LICENSE",
    "agents/openai.yaml",
    "assets/example.json",
    "scripts/check.py",
    "references/quick-start.md",
    "tests/test_cli.py",
]


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def content(slug):
    root = ROOT / "skills" / slug
    expected = set(COMMON) | {"assets/" + name for name in SKILLS[slug][0]}
    check(not root.is_symlink(), "linked skill")
    for path in root.rglob("*"):
        check(not path.is_symlink(), "symlink in skill")
        if (
            not path.is_dir()
            and "__pycache__" not in path.parts
            and path.name != ".DS_Store"
        ):
            check(
                path.relative_to(root).as_posix() in expected,
                f"unlisted file {path.name}",
            )
    files = {name: (root / name).read_bytes() for name in sorted(expected)}
    check(files["LICENSE"] == (ROOT / "LICENSE").read_bytes(), "license drift")
    text = files["SKILL.md"].decode()
    check(
        text.startswith(f"---\nname: {slug}\ndescription: ")
        and f'version: "{VERSION}"' in text,
        "metadata mismatch",
    )
    check(
        VERSION in files["references/quick-start.md"].decode(),
        "quick start version mismatch",
    )
    return files


def exercise(root, slug):
    _, args, code = SKILLS[slug]
    cli = [sys.executable, "-B"]
    subprocess.run(
        cli + ["-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=root,
        check=True,
        timeout=90,
    )
    result = subprocess.run(
        cli + ["../scripts/check.py", *args],
        cwd=root / "assets",
        capture_output=True,
        text=True,
        timeout=15,
    )
    check(
        result.returncode == code and json.loads(result.stdout),
        f"example failed for {slug}: {result.stderr}",
    )
    print(f"{slug} example exit {code}", flush=True)


def build(out):
    out.mkdir(parents=True, exist_ok=False)
    sums = []
    for slug in sorted(SKILLS):
        files = content(slug)
        archive = out / f"{slug}-{VERSION}.zip"
        with zipfile.ZipFile(archive, "x") as z:
            for name, data in files.items():
                info = zipfile.ZipInfo(f"{slug}/{name}")
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data)
        with tempfile.TemporaryDirectory(dir=out) as work:
            with zipfile.ZipFile(archive) as z:
                check(
                    z.namelist() == [f"{slug}/{p}" for p in files]
                    and z.testzip() is None,
                    "bad archive",
                )
                z.extractall(work)
            root = Path(work) / slug
            check(
                all((root / name).read_bytes() == data for name, data in files.items()),
                "archive drift",
            )
            exercise(root, slug)
        sums.append(
            hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name
        )
    with (out / "SHA256SUMS").open("x", encoding="ascii", newline="\n") as report:
        report.write("\n".join(sums) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    build(parser.parse_args().new_directory.resolve())
