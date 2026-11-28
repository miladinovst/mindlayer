"""Deterministic tests for the MindLayer Engineering Truth Graph (ETG)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from etg import EngineeringTruthGraph, resolve_safe_path  # noqa: E402

FIXTURES = REPO_ROOT / "tests" / "fixtures"


class TestEngineeringTruthGraph(unittest.TestCase):
    def setUp(self) -> None:
        self.graph = EngineeringTruthGraph.from_file(FIXTURES / "sample_etg.json")

    def test_validates_sample_graph(self) -> None:
        self.assertEqual(self.graph.validate(), [])
        self.assertEqual(len(self.graph.nodes), 8)
        self.assertEqual(len(self.graph.edges), 8)

    def test_rejects_edge_without_evidence(self) -> None:
        bad = {
            "schemaVersion": "0.1.0",
            "repository": {"name": "bad"},
            "generatedAt": "2026-11-28T00:00:00Z",
            "nodes": [
                {"id": "service:a", "kind": "service", "name": "a", "status": "VERIFIED"},
                {"id": "service:b", "kind": "service", "name": "b", "status": "VERIFIED"},
            ],
            "edges": [
                {"source": "service:a", "relationship": "CALLS", "target": "service:b", "status": "VERIFIED", "evidence": []},
            ],
        }
        g = EngineeringTruthGraph(bad)
        errors = g.validate()
        self.assertTrue(any("evidence" in e for e in errors))

    def test_direct_indirect_and_reverse_dependencies(self) -> None:
        deps = self.graph.transitive_dependencies("application:web-portal")
        self.assertEqual(deps["direct"], ["service:document-api"])
        self.assertIn("message-queue:document-events", deps["indirect"])
        self.assertIn("database-schema:documents", deps["indirect"])

        rev = [e["source"] for e in self.graph.reverse_dependencies("database-schema:documents")]
        self.assertEqual(sorted(rev), ["service:document-api", "service:indexing-worker"])

    def test_cross_service_paths(self) -> None:
        paths = self.graph.find_paths("application:web-portal", "message-queue:document-events")
        self.assertEqual(len(paths), 1)
        self.assertEqual(len(paths[0]), 2)

    def test_transitive_blast_radius_impact(self) -> None:
        impact = self.graph.transitive_impact(["database-schema:documents"])
        self.assertEqual(impact["directImpact"], ["service:document-api", "service:indexing-worker"])
        self.assertIn("application:web-portal", impact["indirectImpact"])
        self.assertIn("vector-index:docs-index", impact["indirectImpact"])
        self.assertIn("business-invariant:tenant-isolation", impact["affectedInvariants"])
        self.assertIn("test:rag-contract-suite", impact["requiredTests"])

    def test_cycle_detection(self) -> None:
        self.assertEqual(self.graph.detect_cycles(), [])
        cyclic_data = {
            "schemaVersion": "0.1.0",
            "repository": {"name": "cycle"},
            "generatedAt": "2026-11-28T00:00:00Z",
            "nodes": [
                {"id": "service:a", "kind": "service", "name": "a", "status": "VERIFIED"},
                {"id": "service:b", "kind": "service", "name": "b", "status": "VERIFIED"},
            ],
            "edges": [
                {"source": "service:a", "relationship": "CALLS", "target": "service:b", "status": "VERIFIED", "evidence": [{"type": "source-code", "locator": "a.ts", "observation": "calls b"}]},
                {"source": "service:b", "relationship": "CALLS", "target": "service:a", "status": "VERIFIED", "evidence": [{"type": "source-code", "locator": "b.ts", "observation": "calls a"}]},
            ],
        }
        g = EngineeringTruthGraph(cyclic_data)
        cycles = g.detect_cycles()
        self.assertEqual(len(cycles), 1)

    def test_path_traversal_rejected(self) -> None:
        traversal_graph = EngineeringTruthGraph.from_file(FIXTURES / "etg_path_traversal.json")
        stale = traversal_graph.check_stale_evidence(FIXTURES)
        self.assertEqual(len(stale), 1)
        self.assertIn("Path traversal rejected", stale[0]["reason"])
        with self.assertRaises(ValueError):
            resolve_safe_path(FIXTURES, "../../../etc/passwd")

    def test_before_after_diff_and_jsonl_loading(self) -> None:
        after_data = json.loads((FIXTURES / "sample_etg.json").read_text(encoding="utf-8"))
        after_data["nodes"].append({"id": "service:audit", "kind": "service", "name": "audit", "status": "VERIFIED"})
        after_data["edges"][0]["status"] = "STALE"
        diff = EngineeringTruthGraph.diff(self.graph, EngineeringTruthGraph(after_data))
        self.assertEqual(diff["addedNodes"], ["service:audit"])
        self.assertEqual(len(diff["changedEdgeStatus"]), 1)

        with tempfile.TemporaryDirectory() as td:
            jl = Path(td) / "graph.jsonl"
            jl.write_text(
                json.dumps({
                    "source": "service:alpha",
                    "relationship": "CALLS",
                    "target": "service:beta",
                    "status": "VERIFIED",
                    "evidence": [{"type": "source-code", "locator": "a.py", "observation": "calls beta"}],
                }) + "\n",
                encoding="utf-8",
            )
            g_jl = EngineeringTruthGraph.from_file(jl)
            self.assertEqual(g_jl.validate(), [])
            self.assertEqual(len(g_jl.edges), 1)


if __name__ == "__main__":
    unittest.main()
