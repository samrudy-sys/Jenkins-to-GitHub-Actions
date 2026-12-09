#!/usr/bin/env python3
"""Live proof comparing Aviva's legacy Jenkins 50-artifact Artifactory rollback behavior
against the hardened reusable GitHub Action (.github/actions/artifactory-fetch/fetch.py)."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "migration" / "evidence" / "claims-bundle-manifest.txt"
EVIDENCE_PATH = ROOT / "migration" / "evidence" / "artifactory_proof.json"
FETCH_PY_PATH = ROOT / ".github" / "actions" / "artifactory-fetch" / "fetch.py"

sys.path.insert(0, str(ROOT / "tools"))
from mock_services import start_mock_artifactory  # noqa: E402


def load_gha_fetch_module():
    spec = importlib.util.spec_from_file_location("gha_artifactory_fetch", FETCH_PY_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_legacy_jenkins_rollback(base_url: str, artifacts: list[str], staging_dir: Path, max_full_attempts: int = 3) -> dict[str, Any]:
    """Reproduces claims-bundle-packager/Jenkinsfile: sequential fetch, wipe staging on error, restart from #1."""
    t0 = time.perf_counter()
    rollbacks = 0
    wasted_downloads = 0

    for attempt in range(1, max_full_attempts + 1):
        if staging_dir.exists():
            shutil.rmtree(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        fetched_this_attempt = 0
        try:
            for artifact in artifacts:
                url = f"{base_url}/{artifact}"
                with urllib.request.urlopen(url, timeout=10) as resp:
                    (staging_dir / artifact).write_bytes(resp.read())
                fetched_this_attempt += 1
            return {
                "succeeded": True,
                "full_attempts": attempt,
                "rollbacks": rollbacks,
                "wasted_downloads": wasted_downloads,
                "elapsed_sec": round(time.perf_counter() - t0, 4),
            }
        except (urllib.error.HTTPError, urllib.error.URLError):
            rollbacks += 1
            wasted_downloads += fetched_this_attempt
            shutil.rmtree(staging_dir, ignore_errors=True)
            if attempt == max_full_attempts:
                return {
                    "succeeded": False,
                    "full_attempts": attempt,
                    "rollbacks": rollbacks,
                    "wasted_downloads": wasted_downloads,
                    "elapsed_sec": round(time.perf_counter() - t0, 4),
                }

    raise AssertionError("unreachable")


def run_proof() -> dict[str, Any]:
    artifacts = [line.strip() for line in MANIFEST_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    fail_artifact = "claims-module-49-2.4.0.tar.gz"
    fail_times = 2

    gha_fetch = load_gha_fetch_module()
    server, state, base_url = start_mock_artifactory(fail_artifact=fail_artifact, fail_times=fail_times)

    try:
        with tempfile.TemporaryDirectory(prefix="aviva-artifactory-proof-") as tmp:
            tmp_path = Path(tmp)

            # 1. Legacy Jenkins rollback loop
            state.reset()
            legacy_run = run_legacy_jenkins_rollback(base_url, artifacts, tmp_path / "legacy-staging")
            legacy_server = state.snapshot()

            # 2. Target GHA reusable action (cold cache, identical #49 fault)
            state.reset()
            cache_dir = tmp_path / "gha-cache"
            gha_cold = gha_fetch.fetch_manifest(
                base_url=base_url,
                artifacts=artifacts,
                output_dir=tmp_path / "gha-staging-cold",
                cache_dir=cache_dir,
                timeout_sec=5.0,
                max_retries=4,
                base_backoff_sec=0.01,
                concurrency=4,
            )
            gha_cold_server = state.snapshot()

            # 3. Target GHA reusable action (warm cache re-run)
            state.reset()
            gha_warm = gha_fetch.fetch_manifest(
                base_url=base_url,
                artifacts=artifacts,
                output_dir=tmp_path / "gha-staging-warm",
                cache_dir=cache_dir,
                timeout_sec=5.0,
                max_retries=4,
                base_backoff_sec=0.01,
                concurrency=4,
            )
            gha_warm_server = state.snapshot()
    finally:
        server.shutdown()
        server.server_close()

    cold_req_reduction_pct = round(
        (1 - gha_cold_server["total_requests"] / legacy_server["total_requests"]) * 100, 1
    )
    warm_req_reduction_pct = round(
        (1 - gha_warm_server["total_requests"] / legacy_server["total_requests"]) * 100, 1
    )

    evidence = {
        "scenario": {
            "artifact_count": len(artifacts),
            "injected_fault_artifact": fail_artifact,
            "transient_503_count": fail_times,
            "description": "Simulates Lee's Artifactory incident: 50-artifact fetch where #49 returns HTTP 503 twice before recovering.",
        },
        "legacy_jenkins_rollback": {
            "succeeded": legacy_run["succeeded"],
            "total_http_requests": legacy_server["total_requests"],
            "failed_requests": legacy_server["failed_requests"],
            "rollbacks": legacy_run["rollbacks"],
            "wasted_downloads": legacy_run["wasted_downloads"],
            "bytes_served": legacy_server["bytes_served"],
            "elapsed_sec": legacy_run["elapsed_sec"],
        },
        "target_gha_cold_run": {
            "succeeded": gha_cold["downloaded"] == len(artifacts),
            "total_http_requests": gha_cold_server["total_requests"],
            "failed_requests": gha_cold_server["failed_requests"],
            "rollbacks": gha_cold["rollbacks"],
            "wasted_downloads": 0,
            "cache_hits": gha_cold["cache_hits"],
            "retried_items": gha_cold["retried_items"],
            "bytes_served": gha_cold_server["bytes_served"],
            "elapsed_sec": gha_cold["elapsed_sec"],
        },
        "target_gha_warm_cache": {
            "succeeded": gha_warm["cache_hits"] == len(artifacts),
            "total_http_requests": gha_warm_server["total_requests"],
            "failed_requests": gha_warm_server["failed_requests"],
            "rollbacks": gha_warm["rollbacks"],
            "wasted_downloads": 0,
            "cache_hits": gha_warm["cache_hits"],
            "bytes_served": gha_warm_server["bytes_served"],
            "elapsed_sec": gha_warm["elapsed_sec"],
        },
        "improvement": {
            "cold_request_reduction_pct": cold_req_reduction_pct,
            "warm_request_reduction_pct": warm_req_reduction_pct,
            "rollbacks_eliminated": legacy_run["rollbacks"],
            "wasted_downloads_eliminated": legacy_run["wasted_downloads"],
        },
    }

    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return evidence


def main() -> None:
    ev = run_proof()
    leg = ev["legacy_jenkins_rollback"]
    cold = ev["target_gha_cold_run"]
    warm = ev["target_gha_warm_cache"]
    imp = ev["improvement"]

    print("=== Artifactory 50-Artifact #49 Failure Proof ===")
    print(f"Legacy Jenkins rollback : {leg['total_http_requests']:>3} HTTP reqs | {leg['rollbacks']} rollbacks | {leg['wasted_downloads']} wasted downloads")
    print(f"Target GHA (cold run)   : {cold['total_http_requests']:>3} HTTP reqs | {cold['rollbacks']} rollbacks | {cold['wasted_downloads']} wasted downloads (-{imp['cold_request_reduction_pct']}% load)")
    print(f"Target GHA (warm cache) : {warm['total_http_requests']:>3} HTTP reqs | {warm['rollbacks']} rollbacks | {warm['cache_hits']} cache hits (-{imp['warm_request_reduction_pct']}% load)")


if __name__ == "__main__":
    main()
