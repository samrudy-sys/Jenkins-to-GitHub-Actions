#!/usr/bin/env python3
"""Local ThreadingHTTPServer simulating Artifactory with deterministic transient failures
(e.g., HTTP 503 on artifact #49 for the first N attempts) and request telemetry."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class MockArtifactoryState:
    def __init__(self, fail_artifact: str = "claims-module-49-2.4.0.tar.gz", fail_times: int = 2) -> None:
        self.fail_artifact = fail_artifact
        self.fail_times = fail_times
        self.lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self.lock:
            self.total_requests = 0
            self.failed_requests = 0
            self.bytes_served = 0
            self.per_artifact_requests: dict[str, int] = {}

    def record_and_decide(self, artifact: str) -> tuple[int, bytes]:
        with self.lock:
            self.total_requests += 1
            count = self.per_artifact_requests.get(artifact, 0) + 1
            self.per_artifact_requests[artifact] = count

            if artifact == self.fail_artifact and count <= self.fail_times:
                self.failed_requests += 1
                return 503, b"Service Unavailable: transient Artifactory upstream timeout"

            payload = (f"AVIVA-ARTIFACT-PAYLOAD:{artifact}:v2.4.0\n" * 64).encode("utf-8")
            self.bytes_served += len(payload)
            return 200, payload

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return {
                "total_requests": self.total_requests,
                "failed_requests": self.failed_requests,
                "bytes_served": self.bytes_served,
                "distinct_artifacts_requested": len(self.per_artifact_requests),
                "fail_artifact_attempts": self.per_artifact_requests.get(self.fail_artifact, 0),
            }


def start_mock_artifactory(
    fail_artifact: str = "claims-module-49-2.4.0.tar.gz",
    fail_times: int = 2,
) -> tuple[ThreadingHTTPServer, MockArtifactoryState, str]:
    state = MockArtifactoryState(fail_artifact=fail_artifact, fail_times=fail_times)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            artifact = self.path.rsplit("/", 1)[-1]
            status, body = state.record_and_decide(artifact)
            self.send_response(status)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return  # keep test output clean

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, state, f"http://127.0.0.1:{port}/artifactory/gi-claims-bundles"
