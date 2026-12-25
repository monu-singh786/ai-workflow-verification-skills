import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def sha(data):
    return hashlib.sha256(data.encode()).hexdigest()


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


class Recovery(Case):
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

    def test_invalid_manifest(self):
        self.plan = []
        self.check("verify", "plan.json", code=2)

    def test_lost_verified_file_never_enters_retry_queue(self):
        self.plan["steps"][0]["outputs"] = {"lost.txt": sha("old")}
        result = self.check("verify", "plan.json", code=1)
        self.assertEqual(result["ready_for_review"], [])
        self.assertEqual(result["steps"]["extract"]["state"], "uncertain")
