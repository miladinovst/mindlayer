"""Deterministic tests for Evidence Protocol, Reports, Specialized Skills, and Security Guards."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = REPO_ROOT / "tests" / "fixtures"

for p in (
    REPO_ROOT / "scripts",
    REPO_ROOT / "skills" / "tenant-isolation" / "scripts",
    REPO_ROOT / "skills" / "identity-trace" / "scripts",
    REPO_ROOT / "skills" / "ai-regression" / "scripts",
    REPO_ROOT / "skills" / "implementation-proof" / "scripts",
    REPO_ROOT / "skills" / "deployment-proof" / "scripts",
    REPO_ROOT / "skills" / "incident-replay" / "scripts",
    REPO_ROOT / "skills" / "rollback-plan" / "scripts",
    REPO_ROOT / "skills" / "system-memory" / "scripts",
    REPO_ROOT / "skills" / "change-review" / "scripts",
):
    sys.path.insert(0, str(p))

from validate_schemas import load_schemas, validate_instance  # noqa: E402
from audit_tenant_isolation import audit_directory  # noqa: E402
from trace_identity import trace_identity  # noqa: E402
from diff_ai_surface import diff_surfaces  # noqa: E402
from check_implementation import scan_implementation  # noqa: E402
from verify_release import verify_release  # noqa: E402
from build_timeline import build_timeline  # noqa: E402
from analyze_rollback import analyze_rollback  # noqa: E402
from memory_store import add_invariant, check_stale, init_store  # noqa: E402
from route_review import route_files  # noqa: E402


class TestReportsAndSpecializedSkills(unittest.TestCase):
    def setUp(self) -> None:
        self.schemas = load_schemas(REPO_ROOT / "schemas")

    def test_emitted_findings_conform_to_finding_schema(self) -> None:
        res = audit_directory(FIXTURES / "prompt_injection_code")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        for finding in res["findings"]:
            errs = validate_instance(finding, self.schemas["finding.schema.json"], self.schemas)
            self.assertEqual(errs, [], f"Finding schema mismatch: {errs}")

    def test_report_schema_validation(self) -> None:
        sample_report = {
            "schemaVersion": "0.1.0",
            "skill": "change-review",
            "scope": "PR #42",
            "generatedAt": "2026-11-28T12:00:00Z",
            "analysisMode": "local-repository-only",
            "recommendation": "READY_FOR_REVIEW",
            "summary": "No verified blockers found within local repository scope.",
            "findings": [],
            "unknowns": ["External Azure Portal overrides were not queried."],
            "verificationActions": ["Run staging smoke test after deployment."],
            "skillsInvoked": ["cloud-contracts", "blast-radius"],
        }
        errs = validate_instance(sample_report, self.schemas["report.schema.json"], self.schemas)
        self.assertEqual(errs, [])

    def test_unscoped_cache_detected(self) -> None:
        res = audit_directory(FIXTURES / "unscoped_cache")
        self.assertEqual(res["findings"][0]["type"], "unscoped-cache-key")

    def test_identity_apikey_only_and_uami_client_id(self) -> None:
        r1 = trace_identity(FIXTURES / "search_apikey_only")
        self.assertEqual(r1["findings"][0]["type"], "entra-auth-disabled-on-target")
        r2 = trace_identity(FIXTURES / "user_assigned_mi_missing_client_id")
        self.assertEqual(r2["findings"][0]["type"], "missing-user-assigned-identity-client-id")
        r3 = trace_identity(FIXTURES / "keyvault_rbac_conflict")
        self.assertEqual(r3["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        self.assertEqual(r3["findings"][0]["type"], "keyvault-rbac-mode-conflict")

    def test_ai_regression_diff_detects_embedding_and_guardrail_drop(self) -> None:
        res = diff_surfaces(FIXTURES / "ai_regression_before", FIXTURES / "ai_regression_after")
        self.assertFalse(res["runtimeEvaluationExecuted"])
        types = {f["type"] for f in res["findings"]}
        self.assertIn("embedding-model-change", types)
        self.assertIn("prompt-guardrail-removed", types)

    def test_undeclared_sdk_detected(self) -> None:
        res = scan_implementation(FIXTURES / "undeclared_sdk")
        self.assertEqual(res["findings"][0]["type"], "undeclared-package-import")

    def test_deployment_proof_detects_secret_ref_and_probe_mismatch(self) -> None:
        res = verify_release(FIXTURES / "deploy_broken_prereqs")
        self.assertEqual(res["recommendation"], "BLOCKED_BY_VERIFIED_ISSUES")
        types = {f["type"] for f in res["findings"]}
        self.assertIn("undeclared-secret-reference", types)
        self.assertIn("health-probe-mismatch", types)

    def test_incident_replay_redacts_secrets_and_orders_utc_timeline(self) -> None:
        res = build_timeline(FIXTURES / "incident_logs")
        self.assertEqual(res["eventCount"], 4)
        joined = json.dumps(res)
        self.assertNotIn("eyJhbGciOiJIUzI1NiJ9", joined)
        self.assertNotIn("supersecret123", joined)
        self.assertIn("[REDACTED]", joined)
        # First symptom (13:58:12Z) occurred BEFORE deploy v2.4 (14:05:00Z)
        self.assertEqual(res["firstSymptom"]["timestampUtc"], "2026-11-27T13:58:12Z")
        self.assertEqual(len(res["precedingCandidateChanges"]), 1)
        self.assertIn("RoleAssignment deleted", res["precedingCandidateChanges"][0]["message"])

    def test_system_memory_requires_consent_rejects_secrets_and_detects_staleness(self) -> None:
        stale = check_stale(FIXTURES / "stale_memory")
        self.assertEqual(stale["staleCount"], 1)
        self.assertEqual(stale["staleItems"][0]["reason"], "content-hash-changed")

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "app.ts").write_text("export const x = 1;\n", encoding="utf-8")
            with self.assertRaises(PermissionError):
                init_store(root, authorize_write=False)
            init_store(root, authorize_write=True)
            with self.assertRaises(ValueError):
                add_invariant(
                    root, "INV-001", "Never leak sk-12345678901234567890123456",
                    "auth", "app.ts", 1, 1, "secret test", "critical", authorize_write=True,
                )
            add_invariant(
                root, "INV-001", "All queries enforce tenant isolation.",
                "search", "app.ts", 1, 1, "checked", "critical", authorize_write=True,
            )
            self.assertEqual(check_stale(root)["staleCount"], 0)
            (root / "app.ts").write_text("export const x = 2;\n", encoding="utf-8")
            self.assertEqual(check_stale(root)["staleCount"], 1)

    def test_change_review_router_skips_css_and_routes_migrations(self) -> None:
        css_res = route_files(["src/styles/app.css", "docs/notes.md"])
        self.assertTrue(css_res["triviallySafeOnly"])
        self.assertEqual(css_res["routedSkills"], [])

        mig_res = route_files(["migrations/002_drop.sql"])
        routed = {x["skill"] for x in mig_res["routedSkills"]}
        self.assertIn("rollback-plan", routed)
        self.assertIn("blast-radius", routed)
        self.assertIn("deployment-proof", routed)
        self.assertIn("ai-regression", mig_res["notApplicableSkills"])


if __name__ == "__main__":
    unittest.main()
