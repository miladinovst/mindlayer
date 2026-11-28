import sys
import unittest
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "skills" / "cost-impact" / "scripts"))

from estimate_cost import analyze_cost_impact  # noqa: E402


class TestDemoCUnexpectedCloudBill(unittest.TestCase):
    def test_detects_loop_amplification_symbolic_without_invented_pricing(self) -> None:
        res = analyze_cost_impact(DEMO_DIR / "before", DEMO_DIR / "after", loop_multiplier=5)
        self.assertEqual(res["pricingBasis"], "symbolic-only")
        self.assertEqual(res["consumption"]["delta"]["chatCalls"], 5)
        self.assertEqual(res["consumption"]["delta"]["embeddingCalls"], 5)
        self.assertEqual(len(res["missingPricingInputs"]), 3)
        self.assertEqual(len(res["findings"]), 1)

    def test_computes_scenarios_when_pricing_supplied(self) -> None:
        res = analyze_cost_impact(
            DEMO_DIR / "before",
            DEMO_DIR / "after",
            price_in_1m=2.50,
            price_out_1m=10.00,
            price_embed_1m=0.13,
            region="eastus2",
            currency="USD",
        )
        self.assertEqual(res["pricingBasis"], "user-supplied")
        self.assertGreater(res["scenarios"]["expected"]["monthlyDelta"], 0)
        self.assertGreater(res["scenarios"]["high"]["monthlyDelta"], res["scenarios"]["low"]["monthlyDelta"])

    def test_fixed_eliminates_amplification(self) -> None:
        res = analyze_cost_impact(DEMO_DIR / "before", DEMO_DIR / "fixed", loop_multiplier=5)
        self.assertEqual(res["consumption"]["delta"]["chatCalls"], 0)
        self.assertEqual(res["consumption"]["delta"]["embeddingCalls"], 0)
        self.assertEqual(res["recommendation"], "NO_ISSUES_DETECTED")


if __name__ == "__main__":
    unittest.main()
