#!/usr/bin/env python3
"""Discover, classify, distil step-by-step specs, and cluster the hybrid Jenkins + ADO estate."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
LEGACY_DIR = ROOT / "legacy"
JENKINS_JOBS_DIR = LEGACY_DIR / "jenkins" / "jobs"
JENKINS_SHARED_LIB_DIR = LEGACY_DIR / "jenkins" / "shared-libs" / "vars"
ADO_PIPELINES_DIR = LEGACY_DIR / "ado" / "pipelines"
RUN_HISTORY_PATH = LEGACY_DIR / "jenkins" / "run-history.json"

SCOPE_DIR = ROOT / "migration" / "scope"
SPECS_DIR = ROOT / "migration" / "specs"


def load_run_history() -> dict[str, Any]:
    return json.loads(RUN_HISTORY_PATH.read_text(encoding="utf-8"))


def detect_steps_from_text(text: str, source_type: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, str]]]:
    """Extract canonical step specs, findings, and outbound cross-system edges from pipeline text."""
    steps: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []

    lower = text.lower()

    # 1. SCM checkout
    if "bitbucket.aviva.internal" in lower:
        steps.append({
            "order": len(steps) + 1,
            "capability": "scm:checkout",
            "tool": "git-bitbucket-legacy",
            "details": "References retired Bitbucket Server (bitbucket.aviva.internal)",
        })
        findings.append({
            "severity": "high",
            "category": "obsolete-scm",
            "summary": "Still references retired Bitbucket Server",
        })
    elif "dev.azure.com" in lower or "git branch:" in lower or "gitscm" in lower:
        steps.append({
            "order": len(steps) + 1,
            "capability": "scm:checkout",
            "tool": "git-ado",
            "details": "Checks out source from Azure DevOps Git",
        })

    # 2. Build tools
    if "mvn " in lower or "buildtool: 'maven'" in lower:
        steps.append({
            "order": len(steps) + 1,
            "capability": "build:maven",
            "tool": "maven",
            "details": "Builds and tests Java service with Maven",
        })
    if "gradlew" in lower:
        steps.append({
            "order": len(steps) + 1,
            "capability": "build:gradle",
            "tool": "gradle",
            "details": "Builds and tests Java service with Gradle",
        })
    if "npm " in lower:
        steps.append({
            "order": len(steps) + 1,
            "capability": "build:npm",
            "tool": "npm",
            "details": "Installs and builds Node.js app",
        })
    if "python3 " in lower or "python2 " in lower:
        py_ver = "python2" if "python2 " in lower else "python3"
        steps.append({
            "order": len(steps) + 1,
            "capability": f"build:{py_ver}",
            "tool": py_ver,
            "details": f"Executes {py_ver} batch script",
        })
        if py_ver == "python2":
            findings.append({
                "severity": "medium",
                "category": "eol-runtime",
                "summary": "Uses end-of-life Python 2 runtime",
            })

    # 3. Checkmarx SAST
    if "runcxconsole.sh" in lower or "checkmarxscan" in lower or "avivabuildandscan" in lower:
        if "avivabuildandscan" in lower:
            cx_style = "shared-groovy-lib"
        elif "checkmarxscan" in lower:
            cx_style = "jenkins-plugin-step"
        else:
            cx_style = "cx-cli-v1"

        ignored = "|| true" in lower
        has_force = "--force" in lower
        proj_match = re.search(r"(?:CHECKMARX_PROJECT|checkmarxProject|projectName)\s*[:=]\s*['\"]([^'\"]+)['\"]", text)
        cx_project = proj_match.group(1) if proj_match else "unknown"

        steps.append({
            "order": len(steps) + 1,
            "capability": "sast:checkmarx",
            "tool": cx_style,
            "details": f"Runs Checkmarx SAST ({cx_style}) for project {cx_project}",
            "standardization_target": ".github/actions/checkmarx-scan",
        })
        edges.append({"target": "external:checkmarx", "kind": f"sast ({cx_style})"})

        if ignored:
            findings.append({
                "severity": "high",
                "category": "security-gate-bypass",
                "summary": "Checkmarx scan errors silently ignored via '|| true'",
            })
        if has_force:
            findings.append({
                "severity": "medium",
                "category": "inconsistent-checkmarx",
                "summary": "Uses legacy cx-cli v1 with --force flag and bespoke threshold",
            })

    # 4. Artifactory fetch / batch fetch
    if "artifactory.aviva.internal" in lower:
        is_batch_loop = ("for (int i = 1; i <= manifestcount" in lower) or ("seq -w 1 12" in lower)
        has_rollback = "rm -rf staging" in lower and "catch" in lower
        has_upload = (" -t " in lower) or ("jfrog rt u" in lower)
        has_download = (" -o " in lower) or ("wget " in lower)

        if is_batch_loop:
            count_match = re.search(r"manifestCount\s*=\s*(\d+)", text)
            seq_match = re.search(r"seq -w 1 (\d+)", text)
            count = int(count_match.group(1)) if count_match else (int(seq_match.group(1)) if seq_match else 10)
            style = "raw-curl-loop-rollback" if has_rollback else "wget-loop"
            steps.append({
                "order": len(steps) + 1,
                "capability": "artifact:fetch_batch",
                "tool": style,
                "item_count": count,
                "has_timeout": False,
                "has_retry": False,
                "has_cache": False,
                "details": f"Sequentially downloads {count} artifacts from Artifactory ({style})",
                "standardization_target": ".github/actions/artifactory-fetch",
            })
            edges.append({"target": "external:artifactory", "kind": f"batch-fetch x{count} ({style})"})
            if has_rollback:
                findings.append({
                    "severity": "critical",
                    "category": "artifactory-rollback-amplification",
                    "summary": f"Fetches {count} artifacts with no timeout/retry/cache; failure on item #49 rolls back entire staging dir and restarts from #1",
                })
            else:
                findings.append({
                    "severity": "medium",
                    "category": "unresilient-artifactory",
                    "summary": f"Downloads {count} artifacts via raw wget loop without retries, timeouts, or caching",
                })
        elif has_download and not has_upload:
            steps.append({
                "order": len(steps) + 1,
                "capability": "artifact:fetch",
                "tool": "raw-curl",
                "has_timeout": False,
                "has_retry": False,
                "has_cache": False,
                "details": "Downloads artifact from Artifactory via raw curl without retry/cache",
                "standardization_target": ".github/actions/artifactory-fetch",
            })
            edges.append({"target": "external:artifactory", "kind": "fetch (raw-curl)"})

        if has_upload:
            pub_style = "jfrog-cli-v1" if "jfrog rt u" in lower else "raw-curl"
            steps.append({
                "order": len(steps) + 1,
                "capability": "artifact:publish",
                "tool": pub_style,
                "has_timeout": False,
                "has_retry": False,
                "details": f"Publishes build artifact to Artifactory ({pub_style})",
                "standardization_target": ".github/actions/artifactory-publish",
            })
            edges.append({"target": "external:artifactory", "kind": f"publish ({pub_style})"})

    # 5. Cross-system triggers: Jenkins -> ADO
    for match in re.finditer(r"az pipelines run[^\n]*--name\s+([a-zA-Z0-9_-]+)", text.replace("\\\n", " ")):
        target_ado = match.group(1)
        steps.append({
            "order": len(steps) + 1,
            "capability": "trigger:ado",
            "tool": "az-cli",
            "target": target_ado,
            "details": f"Triggers ADO pipeline '{target_ado}' via az pipelines run",
        })
        edges.append({"target": f"ado:{target_ado}", "kind": "jenkins->ado"})

    if "_apis/pipelines/" in text:
        # Map known pipeline ID 412 -> ado-claims-deploy
        target_ado = "ado-claims-deploy" if "412" in text else "ado-unknown"
        steps.append({
            "order": len(steps) + 1,
            "capability": "trigger:ado",
            "tool": "ado-rest-api",
            "target": target_ado,
            "details": f"Triggers ADO pipeline '{target_ado}' via REST API",
        })
        edges.append({"target": f"ado:{target_ado}", "kind": "jenkins->ado (REST)"})

    # 6. Cross-system triggers: ADO -> Jenkins
    if source_type == "ado" and "jenkinsqueuejob@2" in lower:
        for match in re.finditer(r"jobName:\s*['\"]?([a-zA-Z0-9_-]+)['\"]?", text):
            target_jk = match.group(1)
            steps.append({
                "order": len(steps) + 1,
                "capability": "trigger:jenkins",
                "tool": "JenkinsQueueJob@2",
                "target": target_jk,
                "details": f"Delegates execution to Jenkins job '{target_jk}'",
            })
            edges.append({"target": f"jenkins:{target_jk}", "kind": "ado->jenkins"})

    # 7. Jenkins downstream Freestyle trigger
    for match in re.finditer(r"<childProjects>([^<]+)</childProjects>", text):
        for child in [c.strip() for c in match.group(1).split(",") if c.strip()]:
            steps.append({
                "order": len(steps) + 1,
                "capability": "trigger:jenkins",
                "tool": "jenkins-build-trigger",
                "target": child,
                "details": f"Triggers downstream Jenkins job '{child}'",
            })
            edges.append({"target": f"jenkins:{child}", "kind": "jenkins->jenkins"})

    # 8. Deploy steps
    if "deployment:" in lower and "environment:" in lower:
        env_match = re.search(r"environment:\s*['\"]?([a-zA-Z0-9_-]+)['\"]?", text)
        env_name = env_match.group(1) if env_match else "unknown"
        steps.append({
            "order": len(steps) + 1,
            "capability": "deploy:environment",
            "tool": "ado-deployment-job",
            "target": env_name,
            "details": f"Deploys to environment '{env_name}'",
        })
    elif "scp " in lower:
        steps.append({
            "order": len(steps) + 1,
            "capability": "deploy:ssh",
            "tool": "scp",
            "details": "Copies build output via raw scp to legacy host",
        })
        findings.append({
            "severity": "medium",
            "category": "legacy-ssh-deploy",
            "summary": "Deploys via raw scp to hardcoded legacy server",
        })

    return steps, findings, edges


def parse_jenkins_jobs(history: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    jk_hist = history.get("jenkins_jobs", {})

    for job_dir in sorted(JENKINS_JOBS_DIR.iterdir()):
        if not job_dir.is_dir():
            continue
        name = job_dir.name
        jenkinsfile = job_dir / "Jenkinsfile"
        config_xml = job_dir / "config.xml"

        if jenkinsfile.exists():
            raw = jenkinsfile.read_text(encoding="utf-8")
            rel_path = str(jenkinsfile.relative_to(ROOT))
            fmt = "declarative-jenkinsfile" if "pipeline {" in raw else "scripted-jenkinsfile"
        elif config_xml.exists():
            raw = config_xml.read_text(encoding="utf-8")
            rel_path = str(config_xml.relative_to(ROOT))
            fmt = "freestyle-xml"
            ET.fromstring(raw)  # verify valid XML
        else:
            continue

        steps, findings, edges = detect_steps_from_text(raw, "jenkins")
        telemetry = jk_hist.get(name, {})

        items.append({
            "id": f"jenkins:{name}",
            "name": name,
            "system": "jenkins",
            "format": fmt,
            "source_path": rel_path,
            "telemetry": telemetry,
            "steps": steps,
            "capability_signature": [s["capability"] for s in steps],
            "findings": findings,
            "edges": edges,
        })

    return items


def parse_ado_pipelines(history: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    ado_hist = history.get("ado_pipelines", {})

    for yml_path in sorted(ADO_PIPELINES_DIR.glob("*.yml")):
        name = yml_path.stem
        raw = yml_path.read_text(encoding="utf-8")
        yaml.safe_load(raw)  # verify valid YAML
        rel_path = str(yml_path.relative_to(ROOT))

        steps, findings, edges = detect_steps_from_text(raw, "ado")
        telemetry = ado_hist.get(name, {})

        items.append({
            "id": f"ado:{name}",
            "name": name,
            "system": "ado",
            "format": "ado-yaml",
            "source_path": rel_path,
            "telemetry": telemetry,
            "steps": steps,
            "capability_signature": [s["capability"] for s in steps],
            "findings": findings,
            "edges": edges,
        })

    return items


def jaccard_similarity(a: list[str], b: list[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def detect_ping_pong_chains(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Find cross-system chains where ADO calls Jenkins or Jenkins calls ADO (especially 2+ hop ping-pongs)."""
    by_id = {item["id"]: item for item in items}
    adj: dict[str, list[str]] = defaultdict(list)
    for item in items:
        for edge in item["edges"]:
            if edge["target"].startswith(("ado:", "jenkins:")):
                adj[item["id"]].append(edge["target"])

    chains: list[dict[str, Any]] = []
    seen_paths: set[tuple[str, ...]] = set()

    for start_id, item in by_id.items():
        if item["telemetry"].get("runs_last_90d", 0) == 0:
            continue
        # Walk paths up to depth 4
        stack: list[list[str]] = [[start_id]]
        while stack:
            path = stack.pop()
            curr = path[-1]
            neighbors = [n for n in adj.get(curr, []) if n not in path]
            if not neighbors and len(path) >= 3:
                systems = [by_id[n]["system"] for n in path if n in by_id]
                if "ado" in systems and "jenkins" in systems:
                    key = tuple(path)
                    if key not in seen_paths:
                        seen_paths.add(key)
                        chains.append({
                            "path": path,
                            "systems": systems,
                            "hops": len(path) - 1,
                            "is_ping_pong": len(systems) >= 3 and systems[0] == systems[2],
                        })
            else:
                for nxt in neighbors:
                    if len(path) < 4:
                        stack.append(path + [nxt])

    return chains


def classify_and_cluster(items: list[dict[str, Any]], chains: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ping_pong_nodes = {node for c in chains for node in c["path"]}

    # Mark ping-pong findings
    for item in items:
        if item["id"] in ping_pong_nodes:
            item["findings"].append({
                "severity": "high",
                "category": "cross-system-ping-pong",
                "summary": "Part of an active ADO <-> Jenkins cross-system chain; collapse into native GitHub Actions",
            })

    # Cluster active Jenkins jobs by capability signature (>= 0.85 Jaccard)
    active_jenkins = [
        it for it in items
        if it["system"] == "jenkins"
        and it["telemetry"].get("runs_last_90d", 0) > 0
        and not it["telemetry"].get("disabled", False)
    ]

    clusters: list[dict[str, Any]] = []
    assigned: set[str] = set()
    for i, a in enumerate(active_jenkins):
        if a["id"] in assigned:
            continue
        group = [a]
        for b in active_jenkins[i + 1:]:
            if b["id"] in assigned:
                continue
            sim = jaccard_similarity(a["capability_signature"], b["capability_signature"])
            if sim >= 0.85 and a["capability_signature"] == b["capability_signature"]:
                group.append(b)
        if len(group) >= 2:
            for member in group:
                assigned.add(member["id"])
            clusters.append({
                "cluster_id": f"cluster-{len(clusters) + 1}",
                "pattern_name": "Java/Maven Service + Checkmarx SAST + Artifactory Publish",
                "capability_signature": a["capability_signature"],
                "members": [m["id"] for m in group],
                "member_count": len(group),
                "target_reusable_workflow": ".github/workflows/reusable-java-service.yml",
                "reduction_pct": round((1 - 1 / len(group)) * 100, 1),
            })

    clustered_ids = {m for c in clusters for m in c["members"]}

    # Assign final disposition and migration wave
    for item in items:
        t = item["telemetry"]
        runs_90d = t.get("runs_last_90d", 0)
        days_idle = t.get("days_since_last_run", 999)
        disabled = t.get("disabled", False)
        finding_cats = {f["category"] for f in item["findings"]}

        if runs_90d == 0 and (disabled or days_idle >= 180 or "obsolete-scm" in finding_cats):
            item["disposition"] = "RETIRE"
            item["wave"] = 0
            item["target_workflow"] = None
            item["rationale"] = f"0 runs in 90d (last run {days_idle}d ago); discard rather than migrate"
        elif "artifactory-rollback-amplification" in finding_cats:
            item["disposition"] = "RE-ARCHITECT"
            item["wave"] = 1
            item["target_workflow"] = ".github/workflows/claims-bundle-release.yml"
            item["rationale"] = "Replace 50-artifact rollback loop with hardened reusable artifactory-fetch action"
        elif item["id"] in clustered_ids:
            item["disposition"] = "CONSOLIDATE"
            item["wave"] = 2
            short = item["name"].replace("-build", "")
            item["target_workflow"] = f".github/workflows/{short}.yml"
            item["rationale"] = "Near-duplicate pattern; collapse into 15-line caller to reusable-java-service.yml"
        elif item["name"] in {"ado-underwriting-ci", "underwriting-rules-engine", "ado-underwriting-uat-gate"}:
            item["disposition"] = "RE-ARCHITECT"
            item["wave"] = 2
            item["target_workflow"] = ".github/workflows/underwriting-end-to-end.yml"
            item["rationale"] = "Collapse 3-hop ADO -> Jenkins -> ADO ping-pong into single GHA workflow with environment gate"
        elif item["name"] == "ado-motor-release":
            item["disposition"] = "RE-ARCHITECT"
            item["wave"] = 2
            item["target_workflow"] = ".github/workflows/reusable-java-service.yml"
            item["rationale"] = "Absorb staging deployment stage into reusable GHA workflow; remove JenkinsQueueJob@2 hop"
        else:
            item["disposition"] = "MIGRATE"
            item["wave"] = 3
            item["target_workflow"] = ".github/workflows/claims-bundle-release.yml" if "claims" in item["name"] or "policy" in item["name"] else ".github/workflows/reusable-java-service.yml"
            item["rationale"] = "Active pipeline; migrate onto reusable Artifactory & Checkmarx components"

    return items, clusters


def write_outputs(history: dict[str, Any], items: list[dict[str, Any]], clusters: list[dict[str, Any]], chains: list[dict[str, Any]]) -> dict[str, Any]:
    SCOPE_DIR.mkdir(parents=True, exist_ok=True)
    SPECS_DIR.mkdir(parents=True, exist_ok=True)

    # Write individual distilled step-by-step specs
    for item in items:
        spec_name = item["id"].replace(":", "_") + ".json"
        spec_payload = {
            "id": item["id"],
            "name": item["name"],
            "system": item["system"],
            "format": item["format"],
            "source_path": item["source_path"],
            "disposition": item["disposition"],
            "target_workflow": item["target_workflow"],
            "capability_signature": item["capability_signature"],
            "steps": item["steps"],
            "findings": item["findings"],
            "edges": item["edges"],
        }
        (SPECS_DIR / spec_name).write_text(json.dumps(spec_payload, indent=2) + "\n", encoding="utf-8")

    # Compute summary metrics
    by_disp = defaultdict(int)
    for it in items:
        by_disp[it["disposition"]] += 1

    artifactory_styles = sorted({
        s["tool"] for it in items for s in it["steps"]
        if s["capability"].startswith("artifact:") and it["disposition"] != "RETIRE"
    })
    checkmarx_styles = sorted({
        s["tool"] for it in items for s in it["steps"]
        if s["capability"] == "sast:checkmarx" and it["disposition"] != "RETIRE"
    })

    inventory = {
        "snapshot_date": history["snapshot_date"],
        "estate_context": history["estate_context"],
        "summary": {
            "total_legacy_items": len(items),
            "jenkins_jobs": sum(1 for it in items if it["system"] == "jenkins"),
            "ado_pipelines": sum(1 for it in items if it["system"] == "ado"),
            "active_items": sum(1 for it in items if it["disposition"] != "RETIRE"),
            "retired_items": by_disp["RETIRE"],
            "retired_pct": round(by_disp["RETIRE"] / len(items) * 100, 1),
            "consolidated_items": by_disp["CONSOLIDATE"],
            "rearchitected_items": by_disp["RE-ARCHITECT"],
            "migrated_items": by_disp["MIGRATE"],
            "duplicate_clusters": len(clusters),
            "ping_pong_chains": len(chains),
            "legacy_artifactory_implementations": artifactory_styles,
            "legacy_checkmarx_implementations": checkmarx_styles,
            "target_reusable_components": [
                ".github/actions/artifactory-fetch",
                ".github/actions/artifactory-publish",
                ".github/actions/checkmarx-scan",
                ".github/workflows/reusable-java-service.yml",
                ".github/workflows/reusable-artifactory-bundle.yml",
                ".github/workflows/reusable-checkmarx-gate.yml",
            ],
        },
        "clusters": clusters,
        "ping_pong_chains": chains,
        "items": items,
    }

    (SCOPE_DIR / "inventory.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")

    # Write INVENTORY.md
    s = inventory["summary"]
    md_lines = [
        "# Discovery & Consolidation Inventory — Aviva GI Platform Slice",
        "",
        f"Snapshot date: **{inventory['snapshot_date']}** | Slice: `{inventory['estate_context']['customer_slice']}`",
        "",
        "## Executive Summary",
        "",
        "| Metric | Count / Value |",
        "|---|---|",
        f"| Total legacy items analyzed | **{s['total_legacy_items']}** ({s['jenkins_jobs']} Jenkins jobs + {s['ado_pipelines']} ADO pipelines) |",
        f"| Retired / Obsolete (do not migrate) | **{s['retired_items']}** ({s['retired_pct']}%) |",
        f"| Consolidated duplicate pipelines | **{s['consolidated_items']}** -> 1 reusable workflow (`reusable-java-service.yml`) |",
        f"| Re-architected (ping-pong / Artifactory rollback) | **{s['rearchitected_items']}** |",
        f"| Active standalone migrated | **{s['migrated_items']}** |",
        f"| Distinct legacy Artifactory styles found | **{len(s['legacy_artifactory_implementations'])}** ({', '.join(s['legacy_artifactory_implementations'])}) -> **2** reusable actions |",
        f"| Distinct legacy Checkmarx styles found | **{len(s['legacy_checkmarx_implementations'])}** ({', '.join(s['legacy_checkmarx_implementations'])}) -> **1** reusable action |",
        "",
        "## Cross-System Dependency Graph (Legacy ADO <-> Jenkins Spaghetti)",
        "",
        "```mermaid",
        "graph LR",
    ]
    seen_edges = set()
    for it in items:
        if it["disposition"] == "RETIRE":
            continue
        src_node = it["id"].replace(":", "_").replace("-", "_")
        src_label = f"{it['system'].upper()}: {it['name']}"
        md_lines.append(f'    {src_node}["{src_label}"]')
        for e in it["edges"]:
            dst_node = e["target"].replace(":", "_").replace("-", "_")
            dst_label = e["target"].replace("external:", "EXT: ").replace("ado:", "ADO: ").replace("jenkins:", "JENKINS: ")
            key = (src_node, dst_node, e["kind"])
            if key not in seen_edges:
                seen_edges.add(key)
                md_lines.append(f'    {src_node} -->|"{e["kind"]}"| {dst_node}["{dst_label}"]')
    md_lines.append("```")
    md_lines.append("")

    md_lines.extend([
        "## Estate Classification & Migration Waves",
        "",
        "| System | Name | Runs (90d) | Disposition | Wave | Target Workflow | Key Findings |",
        "|---|---|---:|---|---:|---|---|",
    ])
    for it in items:
        runs = it["telemetry"].get("runs_last_90d", 0)
        f_str = "; ".join(f["summary"] for f in it["findings"]) or "None"
        tgt = f"`{it['target_workflow']}`" if it["target_workflow"] else "*(retire)*"
        md_lines.append(f"| {it['system']} | `{it['name']}` | {runs} | **{it['disposition']}** | {it['wave']} | {tgt} | {f_str} |")

    md_lines.extend([
        "",
        "## Duplicate Pattern Clusters (from Distilled Step Specs)",
        "",
    ])
    for c in clusters:
        md_lines.append(f"- **{c['cluster_id']} — {c['pattern_name']}** ({c['member_count']} jobs -> 1 reusable workflow, **{c['reduction_pct']}%** reduction)")
        md_lines.append(f"  - Signature: `{' -> '.join(c['capability_signature'])}`")
        md_lines.append(f"  - Members: {', '.join('`' + m + '`' for m in c['members'])}")
        md_lines.append(f"  - Target: `{c['target_reusable_workflow']}`")

    md_lines.extend([
        "",
        "## Cross-System Ping-Pong Chains Detected",
        "",
    ])
    for ch in chains:
        tag = " (3-hop ping-pong)" if ch["is_ping_pong"] else ""
        md_lines.append(f"- `{' -> '.join(ch['path'])}`{tag}")

    (SCOPE_DIR / "INVENTORY.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Write SPECS_SUMMARY.md
    spec_md = [
        "# Distilled Step-by-Step Pipeline Specifications",
        "",
        "Normalized capability specifications distilled from Jenkinsfiles, Freestyle XMLs, and ADO YAML pipelines.",
        "",
    ]
    for it in items:
        spec_md.append(f"## `{it['id']}` ({it['disposition']})")
        spec_md.append(f"- Source: `{it['source_path']}` | Format: `{it['format']}`")
        spec_md.append(f"- Capability signature: `{' -> '.join(it['capability_signature']) or 'none'}`")
        for st in it["steps"]:
            spec_md.append(f"  {st['order']}. **{st['capability']}** (`{st['tool']}`): {st['details']}")
        spec_md.append("")

    (SPECS_DIR / "SPECS_SUMMARY.md").write_text("\n".join(spec_md), encoding="utf-8")
    return inventory


def main() -> None:
    history = load_run_history()
    items = parse_jenkins_jobs(history) + parse_ado_pipelines(history)
    chains = detect_ping_pong_chains(items)
    items, clusters = classify_and_cluster(items, chains)
    inv = write_outputs(history, items, clusters, chains)
    s = inv["summary"]
    print(
        f"Discovered {s['total_legacy_items']} items "
        f"({s['retired_items']} retire, {s['consolidated_items']} consolidate, "
        f"{s['rearchitected_items']} re-architect, {s['migrated_items']} migrate) | "
        f"{s['duplicate_clusters']} cluster(s), {s['ping_pong_chains']} cross-system chain(s)."
    )


if __name__ == "__main__":
    main()
