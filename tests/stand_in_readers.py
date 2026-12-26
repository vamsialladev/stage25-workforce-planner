"""SIMULATED ONLY. Small stand-ins for Stages 26 and 30, which do not exist yet. They read only the exported files."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


class Refused(ValueError):
    pass


def load(folder: Path) -> dict[str, list[dict]]:
    """Refuse anything that is missing, changed or in another format, before looking at a single number."""
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if (manifest["stage"], manifest["schema_version"]) != (25, "1.0"):
        raise Refused("not a Stage 25 export in schema 1.0")
    out = {}
    for f in manifest["files"]:
        raw = (folder / f["name"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != f["sha256"]:
            raise Refused(f"{f['name']} does not match its checksum")
        out[f["record_type"]] = json.loads(raw)["records"]
    current = {e["evidence_id"] for e in out["evidence"] if e["validity"] == "current"}
    for p in out["capacity_plan"]:
        if set(p["evidence_ids"]) - current:
            raise Refused(f"{p['plan_id']} rests on evidence that is not current")
    if sum(p["active"] for p in out["capacity_plan"]) != 1:
        raise Refused("exactly one plan must be active")
    return out


def stage_26(plan: dict) -> dict:
    """Place Stage 26's work. The parity tests stay whole and in their quarter; a wave moves if it does not fit."""
    free = {
        (q["quarter"], s["skill"]): s["free_weeks"] + s["committed_weeks"]
        for q in plan["quarters"]
        for s in q["skills"]
    }
    mine = [o for o in plan["objectives"] if o["stage"] == 26]
    tests = [o for o in mine if o["protected"]]
    waves = [o for o in mine if not o["protected"]]
    for o in waves:
        if isinstance(o["quarter"], int):
            for skill, w in o["weeks_by_skill"].items():
                if w > free[o["quarter"], skill]:
                    raise Refused(f"{o['objective_id']} does not fit the weeks Stage 25 reserved")
    return {
        "tests": {o["objective_id"]: (o["quarter"], sum(o["weeks_by_skill"].values())) for o in tests},
        "waves": {o["objective_id"]: o["quarter"] for o in waves},
        "help_needed": {o["objective_id"]: o["cover_needed"] for o in tests if o["cover_needed"]},
        "agree_in_advance": {k: v for k, v in plan["standby_cover"].items() if k in {o["objective_id"] for o in tests}},
    }


def stage_30(data: dict[str, list[dict]]) -> list[dict]:
    """The board pack: each decision with its owner, its state and evidence that can be opened."""
    known = {e["evidence_id"]: e for e in data["evidence"]}
    return [
        {
            "decision": d["decision_id"],
            "approver": d["approver"],
            "status": d["status"],
            "review": d["review_date"],
            "evidence": [known[i]["artifact"] for i in d["evidence_ids"]],
        }
        for d in data["decisions"]
    ]
