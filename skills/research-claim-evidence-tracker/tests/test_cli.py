import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.skill = Path(__file__).resolve().parents[1]
        self.plan = json.loads((self.skill / "assets/example.json").read_text())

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


class Evidence(Case):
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

    def test_invalid_manifest(self):
        self.plan = []
        self.check("plan.json", code=2)

    def test_bad_page_and_duplicate_id(self):
        self.trial()
        self.plan[1]["id"] = "C1"
        self.check("plan.json", code=2)
        self.plan.pop()
        self.plan[0]["page"] = 0
        self.check("plan.json", code=2)
