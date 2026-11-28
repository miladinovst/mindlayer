import sys
import unittest
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "skills" / "implementation-proof" / "scripts"))

from check_implementation import scan_implementation  # noqa: E402


class TestDemoEFakeImplementation(unittest.TestCase):
    def test_detects_fake_upload_endpoint_in_after(self) -> None:
        res = scan_implementation(DEMO_DIR / "after")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["verifiedCount"], 1)
        self.assertEqual(res["findings"][0]["type"], "fake-mutating-endpoint")

    def test_fixed_endpoint_passes_proof(self) -> None:
        res = scan_implementation(DEMO_DIR / "fixed")
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(res["findingCount"], 0)


if __name__ == "__main__":
    unittest.main()
