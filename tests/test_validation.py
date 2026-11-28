"""Deterministic validation tests for Agent Skills compliance, schemas, packages, and Bench."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "evals"))

from validate_skills import validate_skill_dir  # noqa: E402
from validate_schemas import validate_all_schemas  # noqa: E402
from generate_catalog import build_catalog  # noqa: E402
from build_skill_packages import verify_standalone  # noqa: E402
from run_deterministic_bench import run_bench  # noqa: E402


class TestRepositoryValidation(unittest.TestCase):
    def test_all_twelve_skills_comply_with_agent_skills_spec(self) -> None:
        skills_dir = REPO_ROOT / "skills"
        skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
        self.assertEqual(len(skill_dirs), 12)
        for sd in skill_dirs:
            res = validate_skill_dir(sd)
            self.assertTrue(res["valid"], f"{sd.name} failed validation: {res['errors']}")

    def test_all_schemas_and_demo_expected_findings_valid(self) -> None:
        ok, errors = validate_all_schemas(REPO_ROOT / "schemas")
        self.assertTrue(ok, f"Schema validation errors: {errors}")

    def test_catalog_contains_all_twelve_skills(self) -> None:
        cat = build_catalog(REPO_ROOT / "skills")
        self.assertEqual(cat["skillCount"], 12)
        names = {s["name"] for s in cat["skills"]}
        self.assertIn("change-review", names)
        self.assertIn("cloud-contracts", names)
        self.assertIn("tenant-isolation", names)

    def test_all_skills_are_standalone_installable(self) -> None:
        self.assertTrue(verify_standalone(REPO_ROOT / "skills"))

    def test_mindlayer_bench_has_50_plus_valid_cases(self) -> None:
        summary = run_bench()
        self.assertTrue(summary["valid"], f"Bench errors: {summary['errors']}")
        self.assertGreaterEqual(summary["totalCases"], 50)
        self.assertEqual(summary["deterministicChecksPassed"], summary["deterministicChecksTotal"])
        self.assertGreater(summary["deterministicChecksTotal"], 10)


if __name__ == "__main__":
    unittest.main()
