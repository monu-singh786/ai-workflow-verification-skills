import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(
    os.environ.get("SKILL_ROOT", Path(__file__).resolve().parents[1] / "skills")
).resolve()


def sha(data):
    return hashlib.sha256(data.encode()).hexdigest()


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.skill = ROOT / self.slug
        self.plan = json.loads((self.skill / "assets/example.json").read_text())
        self.put("ready.txt", "ready\n")

    def put(self, name, text):
        (self.root / name).write_bytes(text.encode())

    def check(self, *args, code=0):
        self.put("plan.json", json.dumps(self.plan))
        result = subprocess.run(
            [sys.executable, "-B", str(self.skill / "scripts/check.py"), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return
        return json.loads(result.stdout)


class Recovery(Case):
    slug = "ai-task-recovery-progress-verifier"

    def test_resume(self):
        self.assertEqual(
            self.check("fingerprint", "ready.txt"), {"ready.txt": sha("ready\n")}
        )
        result = self.check("verify", "plan.json", code=1)
        self.assertEqual(result["ready_for_review"], ["render"])
        self.assertTrue(result["steps"]["send"]["manual_reconciliation"])
        self.assertEqual(result, self.check("verify", "plan.json", code=1))
        self.assertFalse((self.root / "report.txt").exists())
        self.put("report.txt", "partial")
        result = self.check("verify", "plan.json", code=1)
        self.assertEqual(result["steps"]["render"]["state"], "uncertain")
        self.assertEqual(result["ready_for_review"], [])

    def test_drift_blocks_dependent(self):
        self.plan["steps"].pop()
        self.plan["steps"][1]["outputs"]["report.txt"] = sha("ok")
        self.put("report.txt", "ok")
        self.check("verify", "plan.json")
        self.put("ready.txt", "changed")
        result = self.check("verify", "plan.json", code=1)
        self.assertEqual(result["steps"]["render"]["blocked_by"], ["extract"])

    def test_invalid(self):
        self.plan["steps"][0]["needs"] = ["send"]
        self.check("verify", "plan.json", code=2)
        self.put("bad.json", '{"version":1,"version":1,"steps":[]}')
        self.check("verify", "bad.json", code=2)
        self.check("fingerprint", "../escape", code=2)


class Organizer(Case):
    slug = "smart-file-organizer-integrity-checker"

    def test_copy_and_resume(self):
        self.assertEqual(self.check("plan", "sorted", "ready.txt"), self.plan)
        self.check("check", "plan.json", code=1)
        self.assertFalse((self.root / "sorted").exists())
        name = self.plan[0]["target"]
        self.assertEqual(self.check("copy", "plan.json")["created"], [name])
        self.assertEqual(self.check("copy", "plan.json")["created"], [])
        self.put(name, "part")
        self.assertEqual(
            self.check("copy", "plan.json", code=1)["entries"][0]["status"], "conflict"
        )
        self.assertEqual((self.root / name).read_text(), "part")
        self.assertEqual((self.root / "ready.txt").read_text(), "ready\n")

    def test_preflight_and_collision(self):
        self.plan.append({**self.plan[0], "target": "sorted/TXT/READY.txt"})
        self.check("copy", "plan.json", code=2)
        self.plan[1]["target"] = "other.txt"
        self.put("other.txt", "old")
        self.check("copy", "plan.json", code=1)
        self.assertFalse((self.root / "sorted").exists())
        self.put("ready.txt", "changed")
        self.assertEqual(
            self.check("check", "plan.json", code=1)["entries"][0]["status"],
            "source_changed",
        )

    def test_link_and_escape(self):
        (self.root / "sorted").symlink_to(self.root, target_is_directory=True)
        self.check("copy", "plan.json", code=2)
        self.plan[0]["target"] = "../oops"
        self.check("copy", "plan.json", code=2)


class Reconciliation(Case):
    slug = "csv-data-reconciliation-audit"

    def test_literal_rows(self):
        self.plan = {"before": "a", "after": "b"}
        self.put("a", "id,x\n001,0\n001,0\n1,\n")
        self.put("b", "id,x\n1,\n001,0\n001,0\n")
        self.check("plan.json")
        self.put("b", "id,x\n1,0\n001,\n1,\n")
        result = self.check("plan.json", "--out", "new.json", code=1)
        self.assertEqual(result["missing"], [{"row": ["001", "0"], "count": 2}])
        self.assertEqual(json.loads((self.root / "new.json").read_text()), result)
        self.check("plan.json", "--out", "new.json", code=2)

    def test_left_join(self):
        self.put("before.csv", "id\n01\n01\n")
        self.put("lookup.csv", "id,x\n01,=1\n")
        self.put("after.csv", "id,x\n01,=1\n01,=1\n")
        self.check("plan.json")
        self.put("lookup.csv", "id,x\n1,a\n")
        self.put("after.csv", "id,x\n01,\n01,\n")
        self.assertEqual(self.check("plan.json", code=1)["unmatched_keys"], {"01": 2})
        self.put("lookup.csv", "id,x\n1,a\n1,b\n")
        self.check("plan.json", code=2)

    def test_malformed_and_schema(self):
        self.plan = {"before": "a", "after": "b"}
        self.put("a", "id,x\n1,y\n")
        for bad in ["id,x\n1\n", "id,id\na,b\n", 'id,x\n1,"a\n', "id,x\n", ""]:
            self.put("b", bad)
            self.check("plan.json", code=2)
        self.put("b", "x,id\n1,y\n")
        self.assertFalse(self.check("plan.json", code=1)["rows_compared"])


class Deadline(Case):
    slug = "document-deadline-change-tracker"

    def snapshots(self):
        for version in self.plan.values():
            self.put(
                version["source"],
                "".join(
                    "# " + i["section"] + "\n" + i["quote"] + "\n"
                    for i in version["items"]
                ),
            )

    def test_versions(self):
        self.snapshots()
        c = self.check("plan.json", code=1)["changes"]
        self.assertEqual(c["poster"]["change"], "superseded_by_declared_replacement")
        self.assertEqual(c["abstract"]["change"], "added")
        self.assertIsNone(c["abstract"]["precise_current"])
        self.plan["current"]["items"].pop()
        self.snapshots()
        self.check("plan.json")
        self.plan["current"]["items"][0].pop("replaces")
        self.assertEqual(
            self.check("plan.json", code=1)["changes"]["poster"]["change"],
            "changed_review",
        )

    def test_false_dates(self):
        self.plan["current"]["items"].pop()
        for text in [
            "Example: 2030-01-01T10:00Z",
            "Due: 2030-02-29T09:00Z",
            "Due: 2030-01-01T10:00",
            "Due: 2030-01-01T10:00-00:00",
            "Due: 2030-01-01T10:00+01:60",
        ]:
            self.plan["current"]["items"][0]["quote"] = text
            self.snapshots()
            self.assertIsNone(
                self.check("plan.json", code=1)["changes"]["poster"]["precise_current"]
            )

    def test_wrong_section_and_omission(self):
        self.snapshots()
        self.put("v1.md", "# Other\nDeadline: 2030-04-01T12:00Z\n")
        self.check("plan.json", code=2)
        self.snapshots()
        self.plan["current"]["items"] = []
        result = self.check("plan.json", code=1)
        self.assertEqual(result["changes"]["poster"]["change"], "omitted_review")
        self.assertEqual(result["current"]["uncatalogued_lines"], [2, 4])


class Evidence(Case):
    slug = "research-claim-evidence-tracker"

    def trial(self):
        self.put("trial.txt", "Trial A\fOf 10 seeds, 6 sprouted.\n")

    def test_citation_is_not_support(self):
        self.trial()
        self.assertEqual(
            self.check("--fingerprint", "trial.txt")["sha256"], self.plan[0]["sha256"]
        )
        result = self.check("plan.json", code=1)
        self.assertEqual(result[1]["citation"], "matched")
        self.assertEqual(result[1]["effective"], "not_assessed")
        self.plan.pop()
        self.check("plan.json")
        self.plan[0]["page"] = 1
        self.assertEqual(
            self.check("plan.json", code=1)[0]["effective"], "not_assessed"
        )

    def test_stale_and_missing(self):
        self.assertEqual(
            self.check("plan.json", code=1)[0]["citation"], "missing_source"
        )
        self.trial()
        self.put("trial.txt", "changed\fOf 10 seeds, 6 sprouted.\n")
        result = self.check("plan.json", code=1)[0]
        self.assertEqual(
            (result["citation"], result["effective"]),
            ("source_changed", "not_assessed"),
        )
        self.plan[0].pop("reason")
        self.check("plan.json", code=2)

    def test_export(self):
        self.trial()
        self.plan[0]["assessment"] = "partial"
        self.plan[1].update(assessment="unsupported", reason="Only six of ten.")
        self.plan.append({"id": "C3", "claim": " =1+2"})
        result = self.check("plan.json", "--csv", "report.csv", code=1)
        self.assertEqual(
            [r["effective"] for r in result], ["partial", "unsupported", "not_assessed"]
        )
        with (self.root / "report.csv").open(newline="") as stream:
            self.assertEqual(list(csv.DictReader(stream))[2]["claim"], "' =1+2")
        self.check("plan.json", "--csv", "report.csv", code=2)
