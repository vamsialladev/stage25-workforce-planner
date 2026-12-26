"""Writes the four documents that are mostly tables, from the saved reports. Run after `python -m meridian demo`."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))  # so it runs without an install
from meridian import paths  # noqa: E402
from meridian.stages.s25_config import ASSUMPTION, LATER, PROJECTED, config  # noqa: E402

OUT = paths.ROOT / "docs" / "stages" / "25"
NOTE = (
    "Meridian Global Group is fictional and every role is simulated. A seat is a position, not a person. "
    "**This simulation is not evidence that Vamsi managed an organization.**"
)


def report(name):
    return json.loads((paths.reports(25) / f"{name}.json").read_text(encoding="utf-8"))


def table(head, rows):
    lines = [head, ["---"] * len(head), *rows]
    return "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in lines)


def usd(minor):
    return f"${minor // 100:,}"


def when(q):
    return q if q == LATER else f"Q{q}"


def write(name, title, text):
    source = "Built by `tools/build_stage25_docs.py` from the saved reports. Edit the data, not this page."
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(f"# {title}\n\n{NOTE}\n\n{text}\n\n{source}\n", encoding="utf-8", newline="\n")


def org_chart():
    teams, seats = config()["teams"], config()["seats"]["records"]
    lines = ["flowchart TB", '  cto["CTO"] --> director["Director of AI Engineering"]']
    for n, t in enumerate(teams):
        now = [s["position_id"] for s in seats if s["skill"] == t["skill"] and s["starts"] == 1]
        all_ = sum(s["skill"] == t["skill"] for s in seats[:39])
        lines.append(
            f'  director --> t{n}["{t["name"]} team<br/>lead: {t["lead"]}<br/>now: {len(now)}, limit: {all_}"]'
        )
    for n, (name, _) in enumerate(config()["partners"]):
        lines.append(f'  p{n}["{name}"] -.- director')
    services = report("critical_services")["services"]
    write(
        "ORG_CHART.md",
        "Organization chart",
        "```mermaid\n" + "\n".join(lines) + "\n```\n\n"
        "Solid lines are reporting lines. Dotted lines are partner teams. The five leads are among the seats. The "
        "Director is not.\n\n## Critical services\n\n"
        + table(
            ["Service", "Owner", "Backup", "Backup state"],
            [[f"{s['service_id']} {s['name']}", s["owner"], s["backup"], s["backup_state"]] for s in services],
        )
        + f"\n\nSeats and exercises are {ASSUMPTION}. *Named* means nobody has tested the backup yet.\n\n"
        "## Which model\n\n"
        + table(
            [
                "Model",
                "Seats",
                "Skills on one seat",
                "Divisions with engineers",
                "Leads who must agree a shared change",
            ],
            [
                [
                    m["name"],
                    m["seats"],
                    m["skills_that_rest_on_one_seat"],
                    m["divisions_with_their_own_engineers"],
                    m["unit_leads_who_must_agree_a_shared_change"],
                ]
                for m in report("organization")["models"]
            ],
        )
        + f"\n\nCounted from an assumed placement of the seats ({PROJECTED}). Start centralized. Move to hub-and-spoke "
        "as the team grows. The counts were made at 12 and 39 seats, so the moment to change is a judgement. All three "
        "models can back up every service, so that measure does not choose between them.",
    )


def skills():
    with (paths.reports(25) / "skills_matrix.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    write(
        "SKILLS_MATRIX.md",
        "Skills matrix",
        table(
            [
                "Team",
                "Lead seat",
                "Seats now",
                "Senior or staff now",
                "Seats at 39",
                "Senior or staff at 39",
                "Services they can hold",
                "Acquired seats",
            ],
            [
                [
                    r["team"],
                    r["lead_seat"],
                    r["seats_now"],
                    r["senior_or_staff_now"],
                    r["seats_at_39"],
                    r["senior_or_staff_at_39"],
                    r["services_they_can_hold"],
                    r["acquired_seats"],
                ]
                for r in rows
            ],
        )
        + f"\n\nCounts by team ({ASSUMPTION}). No person is listed, scored or compared. The machine-readable copy is "
        "`reports/stage-25/skills_matrix.csv`.",
    )


def forecast():
    with (paths.reports(25) / "workforce_forecast.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    s = report("sensitivity")
    write(
        "WORKFORCE_FORECAST.md",
        "Workforce forecast, FY2027",
        "## Seats and cost\n\n"
        + table(
            ["Plan", "Q1", "Q2", "Q3", "Q4", "Full year", "This year", "Ceiling, full year"],
            [
                [
                    r["plan"],
                    *(r[f"q{q}_seats"] for q in (1, 2, 3, 4)),
                    *(f"${int(r[k]):,}" for k in ("full_year_usd", "this_year_usd", "ceiling_usd")),
                ]
                for r in rows
            ],
        )
        + f"\n\nAll {PROJECTED}. The full-year and this-year costs answer different questions and are never added. The "
        "ceiling limits the full year.\n\n## If one thing changes\n\n"
        + table(
            ["What changes", "Fewest seats that do as well as 39"],
            [[r["change"], r["fewest_seats"]] for r in s["objectives"]],
        )
        + "\n\nIn some of these cases, 39 seats miss the planned dates too.\n\n"
        "**39 is the most the ceiling allows, not what the listed work needs.** So each wave after the first needs "
        "named work before it is released.\n\n"
        + table(
            ["Cost case", "Seats", "Full year", "This year", "Ceiling, full year"],
            [
                [r["change"], r["seats"], usd(r["full_year_minor"]), usd(r["this_year_minor"]), usd(r["ceiling_minor"])]
                for r in s["costs"]
            ],
        ),
    )


def quarterly():
    plans = report("quarterly_plan")["plans"]
    names = {
        "fund": "39 seats",
        "freeze": "Freeze at 12",
        "freeze_taught": "Freeze, one data seat proficient in backend",
        "two_leave": "Two leave, replaced",
        "two_leave_in_a_freeze": "Two leave in a freeze",
    }
    rows = []
    for n, o in enumerate(plans["fund"]["objectives"]):
        test = " (critical test)" if o["protected"] else ""
        rows.append(
            [
                f"{o['objective_id']} {o['name']}{test}",
                o["owner_seat"],
                o["quality_measure"],
                *(when(plans[k]["objectives"][n]["quarter"]) for k in names),
            ]
        )
    why = [
        [o["objective_id"], when(o["quarter"]), o["reason"], o["restart_condition"] or "Goes ahead in that quarter"]
        for o in plans["freeze"]["objectives"]
        if o["reason"]
    ]
    safety = "Needed if work takes 20% longer, a margin that is unverified (assumption)"
    help_ = [
        [
            names[k],
            ", ".join(
                f"{o}: " + ", ".join(f"{w:g} {config()['skills'][s]} weeks" for s, w in v.items())
                for o, v in plans[k][what].items()
            )
            or "None",
            label,
        ]
        for k in names
        for what, label in (("cover_needed", "Needed as planned"), ("standby", safety))
    ]
    write(
        "QUARTERLY_PLAN.md",
        "Quarterly plan, FY2027",
        table(["Objective", "Owner seat", "Done when", *names.values()], rows)
        + f"\n\nThe objectives are {ASSUMPTION}. The quarters are {PROJECTED}. A critical test never moves.\n\n"
        "## Why work moves in a freeze\n\n"
        + table(["Objective", "Moves to", "Reason", "Restart"], why)
        + "\n\n## Outside help for the critical tests\n\n"
        + table(["Plan", "Help", "When"], help_)
        + "\n\nThis help has no price yet.",
    )


if __name__ == "__main__":
    org_chart()
    skills()
    forecast()
    quarterly()
    print("4 documents written to docs/stages/25/")
