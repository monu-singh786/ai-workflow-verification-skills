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


class Deadline(Case):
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

    def test_invalid_manifest(self):
        self.plan = []
        self.check("plan.json", code=2)

    def test_unchanged_instant_needs_review(self):
        self.plan["current"]["items"].pop()
        self.plan["current"]["items"][0]["quote"] = "Deadline: 2030-04-01T13:00+01:00"
        self.snapshots()
        changes = self.check("plan.json", code=1)["changes"]
        self.assertEqual(changes["poster"]["change"], "changed_review")
