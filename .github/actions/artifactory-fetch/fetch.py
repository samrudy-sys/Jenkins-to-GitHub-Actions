#!/usr/bin/env python3
"""Hardened Artifactory batch fetcher with per-item timeouts, exponential backoff retries,
content-addressed caching, and partial-resume (never rolls back completed items on #49 failure)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any


def fetch_one(
    base_url: str,
    artifact: str,
    output_dir: Path,
    cache_dir: Path,
    token: str,
    timeout_sec: float,
    max_retries: int,
    base_backoff_sec: float,
) -> dict[str, Any]:
    """Fetch a single artifact with cache lookup, per-request timeout, and exponential backoff."""
    dest = output_dir / artifact
    cache_key = hashlib.sha256(f"{base_url}/{artifact}".encode("utf-8")).hexdigest()[:16]
    cached_path = cache_dir / f"{cache_key}_{artifact}"

    # 1. Cache hit — zero load on Artifactory
    if cached_path.exists() and cached_path.stat().st_size > 0:
        shutil.copy2(cached_path, dest)
        return {
            "artifact": artifact,
            "status": "cache_hit",
            "attempts": 0,
            "bytes": dest.stat().st_size,
        }

    # 2. Already fetched in staging (partial-resume checkpoint)
    if dest.exists() and dest.stat().st_size > 0:
        return {
            "artifact": artifact,
            "status": "resumed_from_staging",
            "attempts": 0,
            "bytes": dest.stat().st_size,
        }

    # 3. Network fetch with per-item timeout & exponential backoff retries
    url = f"{base_url.rstrip('/')}/{artifact}"
    headers = {"X-JFrog-Art-Api": token} if token else {}
    last_error = ""

    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                data = resp.read()
                tmp_path = dest.with_suffix(dest.suffix + ".part")
                tmp_path.write_bytes(data)
                tmp_path.replace(dest)
                # Populate cache atomically
                cache_dir.mkdir(parents=True, exist_ok=True)
                tmp_cache = cached_path.with_suffix(cached_path.suffix + ".part")
                tmp_cache.write_bytes(data)
                tmp_cache.replace(cached_path)
                return {
                    "artifact": artifact,
                    "status": "downloaded",
                    "attempts": attempt,
                    "bytes": len(data),
                }
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = str(exc)
            if attempt < max_retries:
                sleep_sec = base_backoff_sec * (2 ** (attempt - 1))
                time.sleep(sleep_sec)

    raise RuntimeError(f"Failed to fetch {artifact} after {max_retries} attempts: {last_error}")


def fetch_manifest(
    base_url: str,
    artifacts: list[str],
    output_dir: Path,
    cache_dir: Path,
    token: str = "",
    timeout_sec: float = 10.0,
    max_retries: int = 4,
    base_backoff_sec: float = 0.05,
    concurrency: int = 4,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        futures = {
            pool.submit(
                fetch_one,
                base_url,
                art,
                output_dir,
                cache_dir,
                token,
                timeout_sec,
                max_retries,
                base_backoff_sec,
            ): art
            for art in artifacts
        }
        for fut in as_completed(futures):
            results.append(fut.result())

    elapsed = round(time.perf_counter() - t0, 4)
    results.sort(key=lambda r: r["artifact"])
    total_http_attempts = sum(r["attempts"] for r in results)
    cache_hits = sum(1 for r in results if r["status"] == "cache_hit")
    retried_items = [r["artifact"] for r in results if r["attempts"] > 1]

    return {
        "total_artifacts": len(artifacts),
        "downloaded": sum(1 for r in results if r["status"] == "downloaded"),
        "cache_hits": cache_hits,
        "total_http_requests": total_http_attempts,
        "rollbacks": 0,
        "retried_items": retried_items,
        "elapsed_sec": elapsed,
        "items": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Hardened Artifactory batch fetcher")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--manifest", required=True, help="JSON list or newline-delimited file of artifact names")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--cache-dir", default=".artifactory-cache")
    parser.add_argument("--timeout-seconds", type=float, default=15.0)
    parser.add_argument("--max-retries", type=int, default=4)
    parser.add_argument("--backoff-seconds", type=float, default=0.25)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--report-out", default="")
    args = parser.parse_args()

    raw = Path(args.manifest).read_text(encoding="utf-8").strip()
    if raw.startswith("["):
        artifacts = json.loads(raw)
    else:
        artifacts = [line.strip() for line in raw.splitlines() if line.strip() and not line.strip().startswith("#")]

    token = os.environ.get("ARTIFACTORY_TOKEN", "")
    summary = fetch_manifest(
        base_url=args.base_url,
        artifacts=artifacts,
        output_dir=Path(args.output_dir),
        cache_dir=Path(args.cache_dir),
        token=token,
        timeout_sec=args.timeout_seconds,
        max_retries=args.max_retries,
        base_backoff_sec=args.backoff_seconds,
        concurrency=args.concurrency,
    )

    if args.report_out:
        Path(args.report_out).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "items"}))


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"ERROR: {err}", file=sys.stderr)
        sys.exit(1)
