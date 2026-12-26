"""One test for each defect that a fresh reviewer found, with the reviewer's own steps."""

from __future__ import annotations

import hashlib
import json
import socket
import sqlite3

import pytest
from helpers import running

from meridian import paths
from meridian.core import ledger
from meridian.core.approvals import SeparationViolation
from meridian.stages import s25_export, s25_pipeline, s25_rights
from meridian.stages.s25_capacity import work_out
from meridian.stages.s25_config import InvalidRequest, NotAllowedNow, defaults, identify
from meridian.stages.s25_plan import Planner
from meridian.web import snapshot
from meridian.web.pages25 import WorkforceSite
from meridian.web.stage25 import render

DIRECTOR, CFO, CTO, HR, OPS = (identify(f"u-etec-{r}") for r in ("director", "cfo", "cto", "hr", "ops"))
ACTING, INTEGRATION, ENGINEER = (identify(u) for u in ("u-etec-cto-2", "u-etec-integration", "u-etec-engineer"))
WHY = "Checked against the plan"


def variant(p, **changes):
    return p.what_if(DIRECTOR, changes)["scenario_id"]


def on(p, day):
    return Planner(p.db, start=f"{day}T09:00:00Z")


# Money ----------------------------------------------------------------------------------------------------------


def test_a_freeze_does_not_hide_a_plan_over_the_ceiling(planner):
    with pytest.raises(NotAllowedNow, match=r"without a freeze it costs \$9,560,000"):
        planner.adopt(DIRECTOR, "k", variant(planner, positions_funded=40, freeze_from=2), True)


@pytest.mark.parametrize(
    "change",
    [
        {"positions_funded": 40, "reserve_bp": 0},
        {"positions_funded": 40, "loaded_comp_minor": 12_000_000},
        {"training_minor": 0},
        {"freeze_from": 2, "standby_pct": 0},
    ],
)
def test_a_plan_cannot_change_the_rules_that_limit_it(planner, change):
    with pytest.raises(NotAllowedNow, match="in a what-if, not in the plan"):
        planner.adopt(DIRECTOR, "k", variant(planner, **change), True)


def test_cost_lines_are_written_for_a_forty_seat_plan_adopted_later(planner):
    planner.new_figure(CFO, "v", "vendor_minor", 170_000_000, WHY)
    planner.adopt(DIRECTOR, "a", variant(planner, positions_funded=39))
    forty = variant(planner, positions_funded=40)
    planner.adopt(DIRECTOR, "b", forty)
    kinds = [e["cost_category"] for e in ledger.entries(planner.db, forty)]
    assert {"compensation", "training", "vendor"} <= set(kinds)


# Who decides ----------------------------------------------------------------------------------------------------


def test_a_handover_keeps_another_pending_handover(adopted):
    adopted.hand_over(CTO, "a", "DEC-250004", "approver", ACTING.user_id, "2027-02-01", WHY)
    adopted.hand_over(HR, "b", "DEC-250004", "appeal_owner", CFO.user_id, "2027-02-10", WHY)
    r = s25_rights.at(adopted.db, "DEC-250004", "2027-02-10")
    assert (r["approver"], r["appeal_owner"]) == (ACTING.user_id, CFO.user_id)


def test_a_right_already_passed_on_cannot_be_passed_again(adopted):
    adopted.hand_over(CTO, "a", "DEC-250004", "approver", ACTING.user_id, "2027-02-01", WHY)
    with pytest.raises(SeparationViolation, match="on that day"):
        adopted.hand_over(CTO, "b", "DEC-250004", "approver", CFO.user_id, "2027-02-10", WHY)


def test_a_proposer_cannot_reach_their_own_proposal_through_a_handover(adopted):
    d = "DEC-250003"
    adopted.hand_over(OPS, "a", d, "recommender", INTEGRATION.user_id, "2027-01-05", WHY)
    on(adopted, "2027-01-05").hand_over(CTO, "b", d, "approver", OPS.user_id, "2027-01-07", WHY)
    with pytest.raises(SeparationViolation, match="you recommended this"):
        on(adopted, "2027-01-07").decide(OPS, "c", d, "approved", WHY)


def test_a_proposer_cannot_hear_an_appeal_through_a_handover(adopted):
    d = "DEC-250003"
    adopted.decide(CTO, "a", d, "approved", WHY)
    adopted.appeal(ENGINEER, "b", d, WHY)
    adopted.hand_over(OPS, "c", d, "recommender", INTEGRATION.user_id, "2027-01-05", WHY)
    on(adopted, "2027-01-05").hand_over(HR, "d", d, "appeal_owner", OPS.user_id, "2027-01-07", WHY)
    with pytest.raises(SeparationViolation, match="took part"):
        on(adopted, "2027-01-07").hear_appeal(OPS, "e", d, "upheld", WHY)


def test_the_record_keeps_the_original_recommender(adopted):
    d = "DEC-250003"
    adopted.hand_over(OPS, "a", d, "recommender", INTEGRATION.user_id, "2027-01-05", WHY)
    later = on(adopted, "2027-01-06")
    later.decide(CTO, "b", d, "approved", WHY)
    assert later.decision(d)["recommender"] == "Engineering operations lead (simulated)"


def test_an_open_appeal_is_heard_before_a_new_plan(adopted):
    adopted.decide(CTO, "a", "DEC-250003", "approved", WHY)
    adopted.appeal(ENGINEER, "b", "DEC-250003", WHY)
    with pytest.raises(NotAllowedNow, match="appeal is open on DEC-250003"):
        adopted.adopt(DIRECTOR, "c", adopted.base_id())
    adopted.hear_appeal(HR, "d", "DEC-250003", "upheld", WHY)
    assert adopted.adopt(DIRECTOR, "c", adopted.base_id())["state"] == "plan_adopted"


@pytest.mark.parametrize("day", ["2027-02-31", "9999-99-99", "２０２７-02-01", "2028-01-01", None])
def test_an_impossible_handover_day_is_refused(adopted, day):
    with pytest.raises((InvalidRequest, NotAllowedNow)):
        adopted.hand_over(CTO, "a", "DEC-250004", "approver", ACTING.user_id, day, WHY)
    if day != "2028-01-01":
        with pytest.raises((InvalidRequest, TypeError)):
            s25_rights.at(adopted.db, "DEC-250004", day)


def test_replace_cannot_rewrite_a_right(adopted):
    row = tuple(adopted.db.one("SELECT * FROM decision_rights LIMIT 1"))
    marks = ",".join("?" * len(row))
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        adopted.db.conn.execute(f"INSERT OR REPLACE INTO decision_rights VALUES ({marks})", row)


# Export and upstream --------------------------------------------------------------------------------------------


def stage_27(rows):
    folder = paths.exports(27)
    folder.mkdir(parents=True, exist_ok=True)
    raw = json.dumps({"schema_version": "1.0", "records": rows}).encode()
    (folder / "cost_assumptions.json").write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    (folder / "manifest.json").write_text(json.dumps({"files": [{"name": "cost_assumptions.json", "sha256": digest}]}))


def vendor(minor, line="cloud and vendors"):
    return {"division": "Enterprise Technology", "line": line, "vendor_minor": minor}


def test_the_export_does_not_name_a_file_the_plan_never_used(adopted):
    stage_27([vendor(300_000_000)])
    with pytest.raises(NotAllowedNow, match="Stage 27 has a new cloud and vendors"):
        s25_export.write(adopted, s25_pipeline.load_upstream())


def test_a_figure_from_the_app_is_not_called_a_fixture(adopted):
    adopted.new_figure(CFO, "v", "vendor_minor", 225_000_000, WHY)
    adopted.adopt(DIRECTOR, "b", variant(adopted, positions_funded=37))
    m = s25_export.write(adopted, s25_pipeline.load_upstream())
    assert {i["stage"]: i["status"] for i in m["inputs"]} == {21: "SIMULATED ONLY", 27: "recorded in the app"}
    assert [f["replace_with_stage"] for f in m["fixture_inputs"]] == [21]


def test_exported_what_ifs_use_the_adopted_prices(adopted):
    adopted.new_figure(CFO, "v", "vendor_minor", 225_000_000, WHY)
    adopted.adopt(DIRECTOR, "b", variant(adopted, positions_funded=37))
    plans = {p["name"]: p for p in s25_export.build(adopted)["capacity_plan"]}
    assert plans["Hiring freeze at 12"]["full_year_minor"] == 457_800_000
    assert all(p["full_year_minor"] <= p["ceiling_minor"] for p in plans.values())


@pytest.mark.parametrize("bad", ["too_big", "nested", "wrong_line"])
def test_a_bad_upstream_file_falls_back_to_the_fixture(tmp_path, monkeypatch, bad):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    stage_27([vendor(5_000_000_000) if bad == "too_big" else vendor(30_000_000, "consulting")])
    if bad == "nested":
        (paths.exports(27) / "manifest.json").write_text("[" * 100_000)
    up = s25_pipeline.load_upstream()
    assert up["values"]["vendor_minor"] == 180_000_000
    assert 27 in [f["replace_with_stage"] for f in up["fixture_inputs"]]


def test_a_waiting_decision_exports_todays_approver(adopted):
    adopted.hand_over(CTO, "a", "DEC-250004", "approver", ACTING.user_id, "2027-02-01", WHY)
    rows = s25_export.build(on(adopted, "2027-02-02"))["decisions"]
    assert next(d for d in rows if d["decision_id"] == "DEC-250004")["approver"].startswith("Acting CTO")


# Cover and capacity ---------------------------------------------------------------------------------------------


def test_a_failed_exercise_makes_the_plan_stale_and_a_pass_does_not(adopted):
    adopted.record_exercise(OPS, "a", "SVC-05", "POS-04", True)
    assert adopted.stale() == []
    adopted.record_exercise(OPS, "b", "SVC-01", "POS-02", False)
    assert adopted.stale()


def test_a_new_owner_means_a_new_exercise(adopted):
    assert adopted.ready("SVC-04", "POS-12")
    adopted.name_cover(OPS, "a", "SVC-04", "POS-11", "POS-12")
    assert adopted.ready("SVC-04", "POS-12"), "the same two names change nothing"
    adopted.name_cover(OPS, "b", "SVC-04", "POS-05", "POS-12")
    assert not adopted.ready("SVC-04", "POS-12")


def test_help_is_never_more_than_the_work_and_an_empty_seat_owns_nothing():
    plan = work_out({**defaults(), "freeze_from": 2, "two_departures": 1, "weeks_x100": 500, "first_quarter_x100": 250})
    for o in plan["objectives"]:
        assert all(w <= o["weeks_by_skill"][s] for s, w in o["cover_needed"].items())
    gone = work_out({**defaults(), "freeze_from": 2, "two_departures": 1})
    assert not {"POS-01", "POS-09"} & {o["owner_seat"] for o in gone["objectives"] if o["quarter"] != 1}


# Pages and server -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "change",
    [
        {"single_wave": 1},
        {"first_quarter_x100": 1000},
        {"weeks_x100": 1300},
        {"effort_pct": 50},
        {"positions_funded": 12},
        {"positions_funded": 20},
    ],
)
def test_every_page_works_for_every_adopted_plan(adopted, change):
    adopted.adopt(DIRECTOR, "b", variant(adopted, **change), True)
    site = WorkforceSite()
    for name in ("", "/team", "/hiring", "/quarters", "/acquisition", "/decisions"):
        assert "<h1>" in render(adopted, site, f"/workforce{name}", {}, DIRECTOR)
    s25_pipeline.reports(adopted, [])
    s25_export.write(adopted, s25_pipeline.load_upstream())
    assert snapshot.write(adopted.db.path, 25) == []


def test_the_words_follow_the_numbers(adopted):
    adopted.new_figure(CFO, "v", "vendor_minor", 225_000_000, WHY)
    adopted.adopt(DIRECTOR, "b", variant(adopted, positions_funded=37))
    home = render(adopted, WorkforceSite(), "/workforce", {}, DIRECTOR)
    assert "Fund up to 37 seats" in home
    assert "Fund up to 39" not in home
    twelve = variant(adopted, positions_funded=12)
    adopted.adopt(DIRECTOR, "c", twelve, True)
    names = [a["name"] for a in adopted.decision("DEC-250001")["alternatives"]]
    assert names[0] == "Fund 12 positions"
    assert "Stay at 12" not in names


def test_the_safety_margin_is_always_labelled(adopted):
    """D-94: nobody measured the 20%, so it never appears without its label."""
    label = "That 20% margin is unverified (assumption)."
    freeze = variant(adopted, freeze_from=2)
    for path, query in (("/workforce", {}), ("/workforce/quarters", {"scenario": freeze})):
        page = render(adopted, WorkforceSite(), path, query, DIRECTOR)
        shown = page.count("the outside help") + page.count("critical tests run short")
        assert shown and shown == page.count(label)
    assert label in adopted.decision("DEC-250002")["rationale"]
    lines = (paths.ROOT / "docs/stages/25/QUARTERLY_PLAN.md").read_text(encoding="utf-8").splitlines()
    margin = [x for x in lines if "20% longer" in x]
    assert margin and all("unverified (assumption)" in x for x in margin)


def test_a_what_if_starts_from_the_new_funding_limit(adopted):
    adopted.new_figure(CFO, "v", "allocation_minor", 1_100_000_000, WHY)
    assert adopted.adopt(DIRECTOR, "b", variant(adopted, positions_funded=39))["state"] == "plan_adopted"


@pytest.fixture
def raw(demo25_copy):
    with running(demo25_copy[1]) as s:
        yield sender(s)


def sender(s):
    host = f"127.0.0.1:{s.server_address[1]}"

    def send(method, path, body=b"", extra="Connection: close\r\n", length=None):
        head = (
            f"{method} {path} HTTP/1.1\r\nHost: {host}\r\nX-Meridian-User: u-etec-ops\r\n{extra}"
            f"Content-Type: application/json\r\nContent-Length: {len(body) if length is None else length}\r\n\r\n"
        )
        with socket.create_connection(s.server_address, timeout=10) as c:
            c.sendall(head.encode("latin-1") + body)
            c.settimeout(2)
            out = b""
            try:
                while chunk := c.recv(65536):
                    out += chunk
            except TimeoutError:
                pass
        return out

    return send


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("critical-services/SVC-05/exercise", b'{"action_key":"k","seat":null,"passed":true}'),
        ("critical-services", b'{"action_key":"k","names":{},"scenario_id":["x"]}'),
        ("acquisition-plan", b'{"engineers":' + b"9" * 5000 + b"}"),
        ("decisions/DEC-250003/appeal", b'{"action_key":"k","reason":"half a \\ud800 character"}'),
        ("decisions/DEC-250003/appeal", b'{"action_key":"k","\\ud800":"x"}'),
    ],
)
def test_malformed_input_is_400(raw, path, body):
    out = raw("POST", f"/api/v1/stage25/{path}", body)
    assert out.startswith(b"HTTP/1.1 400"), out[:200]


def test_the_planner_changes_nothing_on_a_method_it_does_not_know(raw):
    assert raw("PUT", "/api/v1/stage25/plan").startswith(b"HTTP/1.1 501")
