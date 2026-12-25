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


class Organizer(Case):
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

    def test_invalid_manifest(self):
        self.plan = []
        self.check("check", "plan.json", code=2)

    def test_partial_batch_never_claims_existing_target(self):
        self.put("existing.txt", "ready\n")
        self.plan.append({**self.plan[0], "target": "existing.txt"})
        result = self.check("copy", "plan.json")
        self.assertEqual(result["created"], [self.plan[0]["target"]])
        self.assertEqual([e["status"] for e in result["entries"]], ["match", "match"])
