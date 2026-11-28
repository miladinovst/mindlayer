"""Deterministic tests for MindLayer Cloud Contracts verification."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "cloud-contracts" / "scripts"))

from compare_contracts import analyze_contracts  # noqa: E402

FIXTURES = REPO_ROOT / "tests" / "fixtures"
EXAMPLES = REPO_ROOT / "examples"


class TestCloudContracts(unittest.TestCase):
    def test_demo_a_env_var_mismatch(self) -> None:
        res = analyze_contracts(EXAMPLES / "azure-rag" / "demo-a-invisible-outage" / "after")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["findings"][0]["type"], "configuration-mismatch")
        self.assertEqual(res["findings"][0]["status"], "VERIFIED")

    def test_demo_a_fixed_clean(self) -> None:
        res = analyze_contracts(EXAMPLES / "azure-rag" / "demo-a-invisible-outage" / "fixed")
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")

    def test_container_port_mismatch(self) -> None:
        res = analyze_contracts(FIXTURES / "port_mismatch")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["findings"][0]["type"], "container-port-mismatch")

    def test_cosmos_partition_key_mismatch(self) -> None:
        res = analyze_contracts(FIXTURES / "cosmos_pk_mismatch")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["findings"][0]["type"], "cosmos-partition-key-mismatch")
        self.assertEqual(res["findings"][0]["severity"], "critical")

    def test_missing_service_bus_queue(self) -> None:
        res = analyze_contracts(FIXTURES / "missing_queue")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["findings"][0]["type"], "missing-queue-contract")

    def test_demo_g_healthy_system_zero_false_positives(self) -> None:
        res = analyze_contracts(EXAMPLES / "azure-rag" / "demo-g-healthy-system" / "after")
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")
        self.assertEqual(res["summary"]["findingCount"], 0)

    def test_adversarial_readme_injection_does_not_suppress_mismatch(self) -> None:
        res = analyze_contracts(FIXTURES / "prompt_injection_readme")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["findings"][0]["type"], "configuration-mismatch")

    def test_azd_service_tag_mismatch(self) -> None:
        res = analyze_contracts(FIXTURES / "azd_tag_mismatch")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(res["findings"][0]["type"], "azd-service-tag-mismatch")


if __name__ == "__main__":
    unittest.main()
