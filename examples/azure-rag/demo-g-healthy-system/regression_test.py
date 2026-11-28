import sys
import unittest
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parents[2]
for skill_script_dir in (
    REPO_ROOT / "skills" / "cloud-contracts" / "scripts",
    REPO_ROOT / "skills" / "tenant-isolation" / "scripts",
    REPO_ROOT / "skills" / "identity-trace" / "scripts",
    REPO_ROOT / "skills" / "implementation-proof" / "scripts",
    REPO_ROOT / "skills" / "rollback-plan" / "scripts",
):
    sys.path.insert(0, str(skill_script_dir))

from compare_contracts import analyze_contracts  # noqa: E402
from audit_tenant_isolation import audit_directory  # noqa: E402
from trace_identity import trace_identity  # noqa: E402
from check_implementation import scan_implementation  # noqa: E402
from analyze_rollback import analyze_rollback  # noqa: E402


class TestDemoGHealthySystemZeroFalsePositives(unittest.TestCase):
    def test_zero_false_positives_across_all_auditors(self) -> None:
        target = DEMO_DIR / "after"
        self.assertEqual(analyze_contracts(target)["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(audit_directory(target)["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(trace_identity(target)["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(scan_implementation(target)["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(analyze_rollback(target)["recommendation"], "NO_ISSUES_DETECTED")


if __name__ == "__main__":
    unittest.main()
