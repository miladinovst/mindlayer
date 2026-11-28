import sys
import unittest
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "skills" / "identity-trace" / "scripts"))

from trace_identity import trace_identity  # noqa: E402


class TestDemoFIdentityFailure(unittest.TestCase):
    def test_detects_control_plane_only_role_in_after(self) -> None:
        res = trace_identity(DEMO_DIR / "after")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["verifiedCount"], 1)
        self.assertEqual(res["findings"][0]["type"], "missing-data-plane-rbac-role")

    def test_fixed_has_data_plane_role(self) -> None:
        res = trace_identity(DEMO_DIR / "fixed")
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(res["findingCount"], 0)


if __name__ == "__main__":
    unittest.main()
