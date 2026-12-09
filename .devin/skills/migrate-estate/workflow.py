"""Sample Dynamic Workflow (Run phase): fans out parallel Devin sessions per migration wave
from migration/scope/inventory.json, skipping RETIRE items and opening validated PRs."""

from __future__ import annotations

import json
from pathlib import Path

INVENTORY_PATH = Path("migration/scope/inventory.json")


def build_wave_plan() -> dict[int, list[dict]]:
    inv = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    waves: dict[int, list[dict]] = {}
    for item in inv["items"]:
        if item["disposition"] == "RETIRE":
            continue
        waves.setdefault(item["wave"], []).append({
            "id": item["id"],
            "disposition": item["disposition"],
            "target_workflow": item["target_workflow"],
            "spec_path": f"migration/specs/{item['id'].replace(':', '_')}.json",
        })
    return dict(sorted(waves.items()))


if __name__ == "__main__":
    plan = build_wave_plan()
    for wave_num, units in plan.items():
        print(f"Wave {wave_num} ({len(units)} units):")
        for u in units:
            print(f"  - {u['id']} [{u['disposition']}] -> {u['target_workflow']} (spec: {u['spec_path']})")
