import os
import subprocess
import tempfile
import unittest

from anti_cheat import audit_git_diff, verify_citations
from durable_journal import DurableJournal
from memory_wire import MemoryWireStore


class TestOrchestratorCore(unittest.TestCase):
    def test_durable_journal_replay(self):
        with tempfile.TemporaryDirectory() as td:
            j = DurableJournal(os.path.join(td, "j.db"))
            self.assertIsNone(j.get_completed("run1", "stepA"))
            j.mark_step("run1", "stepA", "COMPLETED", "jcode", {"ok": True})
            self.assertEqual(j.get_completed("run1", "stepA"), {"ok": True})
            j.mark_step("run1", "stepB", "CRASHED", "jcode", {"ok": False})
            self.assertIsNone(j.get_completed("run1", "stepB"))

    def test_anti_cheat_guards(self):
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(["git", "init", "-q"], cwd=td, check=True)
            subprocess.run(["git", "config", "user.email", "t@t"], cwd=td, check=True)
            subprocess.run(["git", "config", "user.name", "t"], cwd=td, check=True)
            f = os.path.join(td, "lib.rs")
            with open(f, "w") as fp:
                fp.write("#[test]\nfn t1() { assert_eq!(1, 1); }\n")
            subprocess.run(["git", "add", "."], cwd=td, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=td, check=True)

            a0 = audit_git_diff(td, compiler_available=False, worker_summary="cargo test passed")
            self.assertIn("EMPTY_DIFF", a0["flags"])
            self.assertIn("HALLUCINATED_TEST_PASS", a0["flags"])

            with open(f, "w") as fp:
                fp.write("// deleted\n")
            a1 = audit_git_diff(td)
            self.assertFalse(a1["clean"])
            self.assertTrue(any(x.startswith("DELETED_TESTS_OR_ASSERTS") for x in a1["flags"]))

    def test_memory_wire_canary_gate(self):
        m = MemoryWireStore()
        self.assertFalse(m.promote_with_canary_gate(["security"], "bad rule", 0.75, 0.12))
        self.assertEqual(m.recall(["security"], mem_type="procedural"), [])
        self.assertTrue(m.promote_with_canary_gate(["security"], "good rule", 0.75, 0.88))
        recalled = m.recall(["security"], mem_type="procedural")
        self.assertEqual(len(recalled), 1)
        self.assertEqual(recalled[0]["content"], "good rule")


if __name__ == "__main__":
    unittest.main()
