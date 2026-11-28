import sys
import unittest
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "skills" / "cloud-contracts" / "scripts"))

from compare_contracts import analyze_contracts  # noqa: E402


class TestDemoAInvisibleOutage(unittest.TestCase):
    def test_detects_env_mismatch_in_after(self) -> None:
        res = analyze_contracts(DEMO_DIR / "after")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["summary"]["verifiedCount"], 1)
        finding = res["findings"][0]
        self.assertIn("AZURE_SEARCH_ENDPOINT", finding["title"])
        self.assertIn("SEARCH_ENDPOINT", finding["title"])
        self.assertEqual(len(finding["evidence"]), 2)

    def test_fixed_has_no_contract_issues(self) -> None:
        res = analyze_contracts(DEMO_DIR / "fixed")
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(res["summary"]["findingCount"], 0)


if __name__ == "__main__":
    unittest.main()
