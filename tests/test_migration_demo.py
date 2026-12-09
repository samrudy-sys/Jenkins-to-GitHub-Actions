"""End-to-end verification tests for the Aviva Jenkins/ADO -> GitHub Actions demo."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import discover  # noqa: E402
import prove_artifactory  # noqa: E402
import validate  # noqa: E402


class TestAvivaMigrationDemo(unittest.TestCase):
    def test_discovery_classifies_estate_and_clusters_duplicates(self) -> None:
        history = discover.load_run_history()
        items = discover.parse_jenkins_jobs(history) + discover.parse_ado_pipelines(history)
        chains = discover.detect_ping_pong_chains(items)
        items, clusters = discover.classify_and_cluster(items, chains)
        inv = discover.write_outputs(history, items, clusters, chains)

        s = inv["summary"]
        self.assertEqual(s["total_legacy_items"], 17)
        self.assertEqual(s["jenkins_jobs"], 12)
        self.assertEqual(s["ado_pipelines"], 5)
        self.assertEqual(s["retired_items"], 5)
        self.assertEqual(s["consolidated_items"], 5)
        self.assertGreaterEqual(s["ping_pong_chains"], 2)
        self.assertEqual(len(inv["clusters"]), 1)
        self.assertEqual(inv["clusters"][0]["member_count"], 5)

        # Verify Artifactory #49 rollback bug was detected
        packager = next(i for i in items if i["name"] == "claims-bundle-packager")
        cats = {f["category"] for f in packager["findings"]}
        self.assertIn("artifactory-rollback-amplification", cats)

        # Verify Checkmarx silent bypass was detected
        pet = next(i for i in items if i["name"] == "pet-quotes-build")
        self.assertIn("security-gate-bypass", {f["category"] for f in pet["findings"]})

    def test_artifactory_49_failure_proof(self) -> None:
        ev = prove_artifactory.run_proof()
        leg = ev["legacy_jenkins_rollback"]
        cold = ev["target_gha_cold_run"]
        warm = ev["target_gha_warm_cache"]

        self.assertTrue(leg["succeeded"])
        self.assertEqual(leg["rollbacks"], 2)
        self.assertEqual(leg["total_http_requests"], 148)
        self.assertEqual(leg["wasted_downloads"], 96)

        self.assertTrue(cold["succeeded"])
        self.assertEqual(cold["rollbacks"], 0)
        self.assertEqual(cold["total_http_requests"], 52)
        self.assertIn("claims-module-49-2.4.0.tar.gz", cold["retried_items"])

        self.assertTrue(warm["succeeded"])
        self.assertEqual(warm["total_http_requests"], 0)
        self.assertEqual(warm["cache_hits"], 50)

    def test_github_actions_guardrails_pass(self) -> None:
        errors = validate.validate_workflows()
        self.assertEqual(errors, [])

    def test_specs_written_for_every_legacy_item(self) -> None:
        inv = json.loads((ROOT / "migration" / "scope" / "inventory.json").read_text(encoding="utf-8"))
        for item in inv["items"]:
            spec_path = ROOT / "migration" / "specs" / (item["id"].replace(":", "_") + ".json")
            self.assertTrue(spec_path.exists(), f"Missing spec file {spec_path}")


if __name__ == "__main__":
    unittest.main()
