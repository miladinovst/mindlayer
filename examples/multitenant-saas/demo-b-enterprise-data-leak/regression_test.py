import sys
import unittest
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "skills" / "tenant-isolation" / "scripts"))

from audit_tenant_isolation import audit_directory  # noqa: E402


class TestDemoBEnterpriseDataLeak(unittest.TestCase):
    def test_detects_missing_tenant_filter_in_after(self) -> None:
        res = audit_directory(DEMO_DIR / "after")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["verifiedCount"], 1)
        self.assertEqual(res["findings"][0]["type"], "missing-tenant-search-filter")

    def test_fixed_enforces_tenant_filter(self) -> None:
        res = audit_directory(DEMO_DIR / "fixed")
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(res["findingCount"], 0)


if __name__ == "__main__":
    unittest.main()
