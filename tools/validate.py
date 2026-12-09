#!/usr/bin/env python3
"""Validate all target GitHub Actions workflows and composite actions against Aviva guardrails."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = ROOT / ".github" / "workflows"
ACTIONS_DIR = ROOT / ".github" / "actions"
INVENTORY_PATH = ROOT / "migration" / "scope" / "inventory.json"


def validate_workflows() -> list[str]:
    errors: list[str] = []
    workflows: dict[str, dict[str, Any]] = {}

    for yml_path in sorted(WORKFLOWS_DIR.glob("*.yml")):
        data = yaml.safe_load(yml_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            errors.append(f"{yml_path.name}: invalid YAML root")
            continue
        workflows[yml_path.name] = data

        # Note: PyYAML parses bare `on:` as boolean True
        triggers = data.get("on") if "on" in data else data.get(True)
        if not triggers:
            errors.append(f"{yml_path.name}: missing 'on:' trigger block")

        if "permissions" not in data:
            errors.append(f"{yml_path.name}: missing least-privilege 'permissions' block")

        jobs = data.get("jobs", {})
        if not jobs:
            errors.append(f"{yml_path.name}: no jobs defined")
            continue

        for job_id, job in jobs.items():
            # Reusable workflow caller check
            uses = job.get("uses")
            if uses and uses.startswith("./.github/workflows/"):
                target_file = ROOT / uses.removeprefix("./")
                if not target_file.exists():
                    errors.append(f"{yml_path.name} job '{job_id}': references missing workflow {uses}")
            else:
                # Non-caller jobs must enforce timeout-minutes
                if "timeout-minutes" not in job:
                    errors.append(f"{yml_path.name} job '{job_id}': missing timeout-minutes guardrail")
                for step in job.get("steps", []):
                    step_uses = step.get("uses", "")
                    if step_uses.startswith("./.github/actions/"):
                        action_yml = ROOT / step_uses.removeprefix("./") / "action.yml"
                        if not action_yml.exists():
                            errors.append(f"{yml_path.name} job '{job_id}': missing composite action {step_uses}")
                    step_run = step.get("run", "")
                    if "|| true" in step_run and "checkmarx" in step_run.lower():
                        errors.append(f"{yml_path.name} job '{job_id}': Checkmarx gate bypass '|| true' is forbidden")

    # Verify every composite action
    for action_yml in sorted(ACTIONS_DIR.glob("*/action.yml")):
        data = yaml.safe_load(action_yml.read_text(encoding="utf-8"))
        if data.get("runs", {}).get("using") != "composite":
            errors.append(f"{action_yml}: must be a composite action")
        inputs = data.get("inputs", {})
        if "timeout-seconds" not in inputs or "max-retries" not in inputs:
            errors.append(f"{action_yml}: must expose timeout-seconds and max-retries guardrails")

    # Verify every active inventory item maps to an existing target workflow
    if INVENTORY_PATH.exists():
        inv = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
        for item in inv["items"]:
            tgt = item.get("target_workflow")
            if item["disposition"] != "RETIRE":
                if not tgt or not (ROOT / tgt).exists():
                    errors.append(f"Inventory item {item['id']} maps to missing target workflow: {tgt}")

    return errors


def main() -> None:
    errors = validate_workflows()
    if errors:
        print("VALIDATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    wf_count = len(list(WORKFLOWS_DIR.glob("*.yml")))
    act_count = len(list(ACTIONS_DIR.glob("*/action.yml")))
    print(f"Validation passed: {wf_count} GitHub Actions workflows and {act_count} composite actions comply with all guardrails.")


if __name__ == "__main__":
    main()
