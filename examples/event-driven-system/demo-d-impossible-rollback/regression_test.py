import sys
import unittest
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "skills" / "rollback-plan" / "scripts"))

from analyze_rollback import analyze_rollback  # noqa: E402


class TestDemoDImpossibleRollback(unittest.TestCase):
    def test_detects_irreversible_drop_and_worker_breakage(self) -> None:
        res = analyze_rollback(DEMO_DIR / "after")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["reversibilityVerdict"], "IRREVERSIBLE_REQUIRES_ROLL_FORWARD_OR_BACKUP")
        self.assertEqual(res["findingCount"], 1)
        f = res["findings"][0]
        self.assertEqual(f["severity"], "critical")
        self.assertIn("workers/invoiceWorker.py", f["affectedComponents"])

    def test_fixed_expand_phase_is_safe(self) -> None:
        res = analyze_rollback(DEMO_DIR / "fixed")
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(res["reversibilityVerdict"], "SAFE_TO_REVERT")


if __name__ == "__main__":
    unittest.main()
