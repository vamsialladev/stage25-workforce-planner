from __future__ import annotations

import hashlib
import json
import sqlite3
import threading

import pytest

from meridian import paths
from meridian.core import decisions, evidence, ledger, scenario
from meridian.core.approvals import RoleViolation, SeparationViolation, TenantViolation
from meridian.core.db import NotSynthetic, reset
from meridian.core.events import ActionKeyConflict
from meridian.stages import s25_export, s25_pipeline, s25_rights, s25_scenarios
from meridian.stages.s25_config import InvalidRequest, NotAllowedNow, NotFound, config, identify
from meridian.stages.s25_plan import Planner
from meridian.stages.s25_store import open_store
from meridian.stages.shared import fixture

DIRECTOR, CFO, CTO, HR, OPS = (identify(f"u-etec-{r}") for r in ("director", "cfo", "cto", "hr", "ops"))
ACTING, INTEGRATION, ENGINEER = (identify(u) for u in ("u-etec-cto-2", "u-etec-integration", "u-etec-engineer"))
WHY = "Checked against the plan"


def variant(p, **changes):
    return p.what_if(DIRECTOR, changes)["scenario_id"]


# Adoption ----------------------------------------------------------------------------------------------------------


def test_forty_seats_cannot_be_adopted(planner):
    with pytest.raises(NotAllowedNow, match=r"\$9,560,000 in a full year and \$6,852,500 this year.*\$60,000 over"):
        planner.adopt(DIRECTOR, "k", variant(planner, positions_funded=40))
    assert planner.active() is None


def test_two_departures_require_backup_for_every_critical_service(planner):
    gone = variant(planner, two_departures=1)
    with pytest.raises(NotAllowedNow, match="SVC-01.*SVC-05"):
        planner.adopt(DIRECTOR, "k1", gone)
    names = {k: list(v) for k, v in config()["cover_after_departures"].items()}
    for service in names:  # leave any one of the five with one name too few, and adoption is refused
        broken = {**names, service: [names[service][0], names[service][0]]}
        with pytest.raises(NotAllowedNow, match=service):
            planner.cover_after_departures(OPS, f"bad:{service}", broken, gone)
    planner.cover_after_departures(OPS, "good", names, gone)
    planner.adopt(DIRECTOR, "k2", gone)
    rows = planner.critical_services()
    assert len(rows) == 5
    assert all(r["owner"] and r["backup"] and r["owner"] != r["backup"] and not r["problems"] for r in rows)
    assert not {"POS-01", "POS-09"} & {s for r in rows for s in (r["owner"], r["backup"])}


def test_a_refused_change_of_cover_leaves_nothing_behind(planner):
    before = planner.cover()
    with pytest.raises(NotAllowedNow):
        planner.name_cover(OPS, "k", "SVC-05", "POS-10", "POS-10")
    assert planner.cover() == before


def test_a_freeze_needs_qa_help_agreed_first(planner):
    freeze = variant(planner, freeze_from=2)
    with pytest.raises(NotAllowedNow, match="Agree outside help first"):
        planner.adopt(DIRECTOR, "k", freeze)
    planner.adopt(DIRECTOR, "k", freeze, cover_agreed=True)
    assert planner.active()["cover_agreed"] == 1


def test_only_the_director_adopts_and_only_operations_names_cover(planner):
    for who in (CFO, CTO, HR, OPS, ENGINEER):
        with pytest.raises(RoleViolation):
            planner.adopt(who, "k", planner.base_id())
    with pytest.raises(RoleViolation):
        planner.name_cover(DIRECTOR, "k", "SVC-05", "POS-10", "POS-04")
    with pytest.raises(TenantViolation):
        planner.what_if(identify("u-analyst-1"), {"positions_funded": 30})


def test_a_named_backup_is_ready_only_after_the_exercise(planner):
    def state():
        return next(s for s in planner.critical_services() if s["service_id"] == "SVC-05")["backup_state"]

    assert state() == "named"
    with pytest.raises(NotAllowedNow, match="only the named backup"):
        planner.record_exercise(OPS, "k0", "SVC-05", "POS-10", True)
    planner.record_exercise(OPS, "k1", "SVC-05", "POS-04", False)
    assert state() == "named"
    planner.record_exercise(OPS, "k2", "SVC-05", "POS-04", True)
    assert state() == "ready"


def test_a_crash_during_adoption_leaves_the_old_plan(adopted, monkeypatch):
    before = (adopted.active(), evidence.all_records(adopted.db, "EV-25"), adopted.db.count("decisions"))
    monkeypatch.setattr(ledger, "entries", lambda *a: 1 / 0)
    other = variant(adopted, positions_funded=30)
    with pytest.raises(ZeroDivisionError):
        adopted.adopt(DIRECTOR, "k", other)
    monkeypatch.undo()
    assert before == (adopted.active(), evidence.all_records(adopted.db, "EV-25"), adopted.db.count("decisions"))
    assert adopted.adopt(DIRECTOR, "k", other)["replayed"] is False, "the same key can be tried again"


def test_the_same_key_has_one_effect(planner):
    first = planner.adopt(DIRECTOR, "k", planner.base_id())
    again = planner.adopt(DIRECTOR, "k", planner.base_id())
    assert (first["replayed"], again["replayed"]) == (False, True)
    assert {**first, "replayed": 0} == {**again, "replayed": 0}
    assert planner.db.count("workforce_plans") == 1
    with pytest.raises(ActionKeyConflict):
        planner.adopt(DIRECTOR, "k", variant(planner, positions_funded=30))


def test_forty_copies_at_once_have_one_effect(planner):
    answers = []

    def go():
        answers.append(planner.adopt(DIRECTOR, "same", planner.base_id())["replayed"])

    threads = [threading.Thread(target=go) for _ in range(40)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(answers) == [False] + [True] * 39
    assert planner.db.count("workforce_plans") == 1


# Stale results -----------------------------------------------------------------------------------------------------


def test_what_if_leaves_the_active_plan_current(adopted):
    for n in (12, 20, 38):
        variant(adopted, positions_funded=n)
    assert adopted.stale() == []
    assert not adopted.decision("DEC-250001")["needs_review"]


@pytest.mark.parametrize("change", ["cover", "allocation", "vendor", "adopt"])
def test_changed_input_invalidates_old_evidence(adopted, change):
    old = adopted.active()["evidence_ids"]
    if change == "cover":
        adopted.name_cover(OPS, "c", "SVC-05", "POS-10", "POS-04")
    elif change == "adopt":
        adopted.adopt(DIRECTOR, "c", variant(adopted, positions_funded=30))
    else:
        name, value = {"allocation": ("allocation_minor", 900_000_000), "vendor": ("vendor_minor", 225_000_000)}[change]
        adopted.new_figure(CFO, "c", name, value, "A new figure from finance")
    for i in old:
        e = evidence.get(adopted.db, i)
        assert e["validity"] == "invalidated"
        assert e["validity_reason"] and e["numerator"] is not None, "old evidence stays readable, with the reason"
    if change == "adopt":
        assert adopted.stale() == []
        assert not set(old) & set(adopted.active()["evidence_ids"]), "new results get new IDs"
    else:
        assert adopted.stale()
        assert adopted.decision("DEC-250001")["needs_review"]


def test_stale_evidence_blocks_approval_and_export(adopted):
    s25_export.build(adopted)
    adopted.new_figure(CFO, "v", "vendor_minor", 225_000_000, "The vendor raised its price")
    with pytest.raises(NotAllowedNow, match="needs review"):
        adopted.decide(CFO, "a", "DEC-250001", "approved", WHY)
    with pytest.raises(NotAllowedNow, match="nothing was exported"):
        s25_export.build(adopted)
    with pytest.raises(NotAllowedNow, match="Cloud and vendors is"):
        adopted.adopt(DIRECTOR, "old", adopted.base_id())
    adopted.adopt(DIRECTOR, "new", variant(adopted, vendor_minor=225_000_000, positions_funded=37))
    assert adopted.decide(CFO, "a", "DEC-250001", "approved", WHY)["state"] == "approved"
    s25_export.build(adopted)


def test_a_second_worker_cannot_change_an_input_between_check_and_write(adopted, monkeypatch):
    """Between the freshness check and the save, a second process tries to change the vendor cost."""
    other = Planner(open_store(adopted.db.path))
    other.db.conn.execute("PRAGMA busy_timeout = 50")
    seen, real = [], adopted.stale

    def stale_then_interrupt():
        why = real()
        if adopted.db.conn.in_transaction and not seen:
            try:
                other.new_figure(CFO, "race", "vendor_minor", 225_000_000, "A price rise in the gap")
                seen.append("changed")
            except sqlite3.OperationalError as exc:
                seen.append(str(exc))
        return why

    monkeypatch.setattr(adopted, "stale", stale_then_interrupt)
    adopted.decide(CFO, "a", "DEC-250001", "approved", WHY)
    assert seen == ["database is locked"]
    monkeypatch.undo()
    other.new_figure(CFO, "race", "vendor_minor", 225_000_000, "A price rise in the gap")
    assert adopted.decision("DEC-250001")["needs_review"], "an approval does not hide a later change"
    other.db.close()


def test_a_change_by_another_worker_is_seen_at_once(adopted):
    other = Planner(open_store(adopted.db.path))
    other.new_figure(CFO, "x", "vendor_minor", 225_000_000, "A price rise")
    with pytest.raises(NotAllowedNow):
        adopted.decide(CFO, "a", "DEC-250001", "approved", WHY)
    other.db.close()


def test_expired_evidence_is_not_current(adopted):
    later = Planner(adopted.db, start="2027-06-30T23:00:00Z")
    assert later.stale() == []
    assert Planner(adopted.db, start="2027-07-01T00:00:00Z").stale()


def test_evidence_with_other_ids_is_untouched(planner):
    body = {
        "source": "s",
        "method": "m",
        "numerator": 1,
        "denominator": 1,
        "unit": "u",
        "limitations": "l",
        "date": "2027-01-04",
        "permission": "public-safe",
        "artifact": "a",
        "origin": "synthetic",
        "status": "measured",
        "data_version": "other-1.0",
        "policy_version": "p",
        "code_version": "c",
        "model_version": None,
        "expires_at": "2027-12-31T00:00:00Z",
    }
    for i in ("EV-230001", "EV-240001"):
        evidence.store(planner.db, {**body, "evidence_id": i})
    planner.adopt(DIRECTOR, "a", planner.base_id())
    planner.name_cover(OPS, "b", "SVC-05", "POS-10", "POS-04")
    assert all(evidence.get(planner.db, i)["validity"] == "current" for i in ("EV-230001", "EV-240001"))


def test_the_shared_scenarios_never_change(adopted):
    base = scenario.get(adopted.db, scenario.BASELINE_ID)
    group = scenario.get(adopted.db, scenario.GROUP_ID)
    ours = adopted.scenario(adopted.base_id())
    assert base["division"] == "Financial Services"
    assert (ours["parent_id"], ours["division"], ours["seed"]) == (
        scenario.GROUP_ID,
        "Enterprise Technology",
        20270104,
    )
    assert group["assumptions"]["funded_seats"] == ours["assumptions"]["positions_funded"] == 39
    with pytest.raises(NotFound):
        adopted.scenario(scenario.BASELINE_ID)


# Decision rights ---------------------------------------------------------------------------------------------------


def test_recommender_cannot_approve(adopted):
    for d in ("DEC-250001", "DEC-250002", "DEC-250004"):
        with pytest.raises(SeparationViolation, match="you recommended this"):
            adopted.decide(DIRECTOR, f"k{d}", d, "approved", WHY)
    with pytest.raises(SeparationViolation, match="you recommended this"):
        adopted.decide(OPS, "k", "DEC-250003", "approved", WHY)


@pytest.mark.parametrize(
    ("decision", "holder"), [("DEC-250001", CFO), ("DEC-250002", CTO), ("DEC-250003", CTO), ("DEC-250004", CTO)]
)
def test_only_the_holder_decides(adopted, decision, holder):
    for who in (CFO, CTO, HR, INTEGRATION, ENGINEER, ACTING):
        if who != holder:
            with pytest.raises(SeparationViolation):
                adopted.decide(who, f"k:{who.user_id}", decision, "approved", WHY)
    assert adopted.decide(holder, "ok", decision, "approved", WHY)["state"] == "approved"
    with pytest.raises(NotAllowedNow, match="already approved"):
        adopted.decide(holder, "again", decision, "declined", WHY)


def test_decision_rights_can_be_reconstructed(adopted):
    """From the stored rows alone, by a reader that has never seen the config."""
    adopted.hand_over(CTO, "h", "DEC-250004", "approver", "u-etec-cto-2", "2027-02-01", "The CTO is away in February")
    want = {"recommender": DIRECTOR.user_id, "operator": INTEGRATION.user_id, "appeal_owner": HR.user_id}
    for day, approver in (("2027-01-04", CTO), ("2027-01-31", CTO), ("2027-02-01", ACTING), ("2027-06-30", ACTING)):
        r = s25_rights.at(adopted.db, "DEC-250004", day)
        assert {k: r[k] for k in s25_rights.RIGHTS} == {**want, "approver": approver.user_id}, day
    with pytest.raises(NotFound):
        s25_rights.at(adopted.db, "DEC-250004", "2026-12-31")
    assert [r["valid_until"] for r in s25_rights.history(adopted.db, "DEC-250004")] == ["2027-02-01T00:00:00Z", None]


def test_a_handover_moves_the_power_to_approve(adopted):
    adopted.hand_over(CTO, "h", "DEC-250004", "approver", "u-etec-cto-2", "2027-02-01", "The CTO is away in February")
    later = Planner(adopted.db, start="2027-02-02T09:00:00Z")
    with pytest.raises(SeparationViolation):
        adopted.decide(ACTING, "early", "DEC-250004", "approved", WHY)
    with pytest.raises(SeparationViolation):
        later.decide(CTO, "late", "DEC-250004", "approved", WHY)
    later.decide(ACTING, "right", "DEC-250004", "approved", WHY)
    assert decisions.latest(adopted.db, "DEC-250004")["approver"] == "Acting CTO (simulated)"


@pytest.mark.parametrize(
    ("who", "right", "to", "day", "error"),
    [
        (DIRECTOR, "approver", "u-etec-cto-2", "2027-02-01", SeparationViolation),
        (CTO, "approver", "u-etec-director", "2027-02-01", NotAllowedNow),
        (CTO, "approver", "u-etec-hr", "2027-02-01", NotAllowedNow),
        (CTO, "approver", "u-etec-cto-2", "2027-01-04", NotAllowedNow),
        (CTO, "approver", "u-analyst-1", "2027-02-01", InvalidRequest),
        (CTO, "approver", "u-etec-engineer", "2027-02-01", InvalidRequest),
    ],
)
def test_a_bad_handover_is_refused(adopted, who, right, to, day, error):
    with pytest.raises(error):
        adopted.hand_over(who, "h", "DEC-250004", right, to, day, WHY)


def test_the_database_itself_refuses_mixed_rights(adopted):
    with pytest.raises(sqlite3.IntegrityError):
        adopted.db.conn.execute(
            "INSERT INTO decision_rights (decision_id, recommender, approver, operator, appeal_owner, "
            "valid_from, reason, recorded_by, recorded_at) VALUES ('D','a','a','b','c','t','r','x','t')"
        )


def test_appeal_owner_is_independent(adopted):
    with pytest.raises(NotAllowedNow, match="only a decision that was"):
        adopted.appeal(ENGINEER, "a0", "DEC-250003", WHY)
    adopted.decide(CTO, "d", "DEC-250003", "approved", WHY)
    adopted.appeal(ENGINEER, "a", "DEC-250003", "POS-04 already carries on-call. Call me on 555 0100 200")
    assert "555" not in decisions.latest(adopted.db, "DEC-250003")["appeal_reason"]
    for who in (CTO, DIRECTOR, OPS, ENGINEER, CFO):
        with pytest.raises(SeparationViolation):
            adopted.hear_appeal(who, f"h:{who.user_id}", "DEC-250003", "upheld", WHY)
    assert adopted.hear_appeal(HR, "h", "DEC-250003", "sent_back", WHY)["state"] == "sent_back"


def test_the_appeal_owner_cannot_hear_their_own_appeal(adopted):
    adopted.decide(CTO, "d", "DEC-250003", "approved", WHY)
    adopted.appeal(HR, "a", "DEC-250003", WHY)
    with pytest.raises(SeparationViolation):
        adopted.hear_appeal(HR, "h", "DEC-250003", "upheld", WHY)


def test_an_appeal_works_when_evidence_is_stale(adopted):
    adopted.decide(CFO, "d", "DEC-250001", "declined", WHY)
    adopted.new_figure(CFO, "v", "vendor_minor", 225_000_000, "A price rise")
    assert adopted.appeal(ENGINEER, "a", "DEC-250001", WHY)["state"] == "appealed"
    assert adopted.hear_appeal(CTO, "h", "DEC-250001", "upheld", WHY)["state"] == "upheld"


def test_history_cannot_be_edited(adopted):
    for table in (
        "workforce_plans",
        "service_cover",
        "decision_rights",
        "workforce_events",
        "workforce_answers",
        "upstream_figures",
        "succession_exercises",
        "decisions",
    ):
        for sql in (f"DELETE FROM {table}", f"UPDATE {table} SET rowid = rowid + 100"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                adopted.db.conn.execute(sql)


# Money -------------------------------------------------------------------------------------------------------------


def test_duplicate_benefit_rejected(adopted):
    again = {
        "owner": "Finance partner",
        "initiative_id": "INI-250001",
        "type_": "cost_avoided",
        "process": "Hiring",
        "metric": "full-year cost of the 40th seat",
        "population": "Enterprise Technology",
        "period": "FY2027",
    }
    with pytest.raises(ledger.LedgerError, match="duplicate benefit"):
        ledger.add_benefit(adopted.db, benefit_id="BEN-250002", **again)
    with pytest.raises(ledger.LedgerError, match="exactly one owner"):
        ledger.add_benefit(adopted.db, benefit_id="BEN-250003", **{**again, "metric": "x", "owner": "Finance and HR"})


def test_forecast_and_observation_never_summed(adopted):
    base = adopted.base_id()
    assert ledger.total(adopted.db, kind="forecast", scenario_id=base) == 680_100_000, "this year's cost, once"
    assert ledger.total(adopted.db, kind="observation", scenario_id=base) == 0
    with pytest.raises(ledger.LedgerError):
        ledger.total(adopted.db, kind="both", scenario_id=base)
    benefit = [dict(r) for r in adopted.db.rows("SELECT * FROM financial_entries WHERE benefit_id IS NOT NULL")]
    assert [(b["amount_minor"], b["owner"]) for b in benefit] == [(19_400_000, "Finance partner")]
    adopted.adopt(DIRECTOR, "again", base)
    assert ledger.total(adopted.db, kind="forecast", scenario_id=base) == 680_100_000


# Privacy, inputs, repeat -------------------------------------------------------------------------------------------

BANNED = ("person_name", "employee", "rating", "rank", "score", "performance", "salary", "email", "gender", "age")


def test_no_individual_rankings(demo25_run):
    db = open_store(demo25_run[2])
    mine = [
        r["name"]
        for r in db.rows("SELECT name FROM sqlite_master WHERE type = 'table'")
        if r["name"].startswith(("workforce", "service_", "succession", "decision_rights", "upstream"))
    ]
    columns = {c["name"] for t in mine for c in db.rows(f"PRAGMA table_info({t})")}
    db.close()
    keys: set[str] = set()

    def walk(x):
        if isinstance(x, dict):
            keys.update(x)
            [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]

    for f in [
        *(demo25_run[1] / "exports" / "stage-25").glob("*.json"),
        *(demo25_run[1] / "reports" / "stage-25").glob("*.json"),
        paths.CONFIG / "stage25.json",
    ]:
        walk(json.loads(f.read_text(encoding="utf-8")))
    assert len(mine) == 7
    assert len(keys) > 100
    assert not {
        k for k in keys | columns if any(k == b or k.startswith(b + "_") or k.endswith("_" + b) for b in BANNED)
    }


@pytest.mark.parametrize("damage", ["checksum", "schema", "negative", "not_json"])
def test_invalid_input_and_failed_dependency(tmp_path, monkeypatch, damage):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    up = s25_pipeline.load_upstream()
    assert [f["replace_with_stage"] for f in up["fixture_inputs"]] == [21, 27]
    assert {i["status"] for i in up["inputs"]} == {"SIMULATED ONLY"}
    folder = paths.exports(21)
    folder.mkdir(parents=True)
    body = {
        "schema_version": "1.0",
        "records": [{"division": "Enterprise Technology", "allocation_minor": 900_000_000}],
    }
    if damage == "schema":
        body["schema_version"] = "2.0"
    if damage == "negative":
        body["records"][0]["allocation_minor"] = -1
    raw = b"{" if damage == "not_json" else json.dumps(body).encode()
    (folder / "funding_limits.json").write_bytes(raw)
    digest = "0" * 64 if damage == "checksum" else hashlib.sha256(raw).hexdigest()
    (folder / "manifest.json").write_text(json.dumps({"files": [{"name": "funding_limits.json", "sha256": digest}]}))
    up = s25_pipeline.load_upstream()
    assert up["values"]["allocation_minor"] == 1_000_000_000, "the damaged file is not used"
    assert "could not be used" in up["fixture_inputs"][0]["why"]


def test_a_real_upstream_file_is_used(tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    folder = paths.exports(21)
    folder.mkdir(parents=True)
    raw = json.dumps(
        {"schema_version": "1.0", "records": [{"division": "Enterprise Technology", "allocation_minor": 900_000_000}]}
    ).encode()
    (folder / "funding_limits.json").write_bytes(raw)
    (folder / "manifest.json").write_text(
        json.dumps({"files": [{"name": "funding_limits.json", "sha256": hashlib.sha256(raw).hexdigest()}]})
    )
    up = s25_pipeline.load_upstream()
    assert up["values"]["allocation_minor"] == 900_000_000
    assert [f["replace_with_stage"] for f in up["fixture_inputs"]] == [27]


@pytest.mark.parametrize("reason", ["", "    ", "abc", "x" * 501, None, 5])
def test_a_reason_is_required(adopted, reason):
    with pytest.raises(InvalidRequest):
        adopted.decide(CFO, "k", "DEC-250001", "approved", reason)


def test_the_demo_gives_the_same_files_twice(demo25_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    db = tmp_path / "again.db"
    s25_pipeline.demo(db)
    with pytest.raises(RuntimeError, match="already run"):
        s25_pipeline.demo(db)
    old, new = (
        {f.relative_to(r).as_posix(): f.read_bytes() for d in ("exports", "reports") for f in (r / d).rglob("*.*")}
        for r in (demo25_run[1], tmp_path)
    )
    assert len(old) == 17
    assert old == new


def test_reset_deletes_only_synthetic_files(tmp_path):
    f = tmp_path / "payroll.db"
    c = sqlite3.connect(f)
    c.execute("CREATE TABLE people (n)")
    c.commit()
    c.close()
    with pytest.raises(NotSynthetic):
        reset(f)
    assert f.exists()


def test_scenarios_13_14_15(demo25_run):
    body = json.loads((demo25_run[1] / "reports/stage-25/scenarios_observed.json").read_text(encoding="utf-8"))
    assert [s["scenario"] for s in body["results"]] == ["13", "14", "15"]
    assert body["passed"] == body["total"] == 3
    for s in body["results"]:
        f = fixture(s["scenario"])
        assert s["observed"] == f["expected"] and s["passed"] and not s["differences"], s["scenario"]
        assert all(f[k] for k in ("precondition", "changed_input", "recovery")) and s["evidence"]


def test_a_stage_25_scenario_difference_is_reported(monkeypatch):
    wrong = fixture("14")
    wrong["expected"]["year_end_seats"] = 13
    monkeypatch.setattr(s25_scenarios, "fixture", lambda n: wrong)
    r = s25_scenarios.run("14")
    assert not r["passed"] and r["differences"] == {"year_end_seats": {"expected": 13, "observed": 12}}


def test_acceptance_report(demo25_run):
    checks = json.loads((demo25_run[1] / "reports/stage-25/acceptance.json").read_text(encoding="utf-8"))["checks"]
    assert {c["acceptance"] for c in checks} == {"S25-A1", "S25-A2", "S25-A3"}
    assert all(c["passed"] for c in checks)


def test_contact_details_are_in_no_table(adopted):
    """The decision was clean, but the event log kept the original text. A fact-check found it."""
    why = "Ask jo@site.example.org or 555 0100 200 or 555-1234 about 2027-04-01 and the $9,366,000 plan"
    adopted.decide(CTO, "a", "DEC-250002", "approved", why)
    adopted.appeal(ENGINEER, "b", "DEC-250002", why)
    adopted.hand_over(CTO, "c", "DEC-250003", "approver", "u-etec-cto-2", "2027-02-01", why)
    adopted.new_figure(CFO, "d", "vendor_minor", 200000000, why)
    everything = dump(adopted.db)
    assert everything.count("[removed]") >= 4
    for secret in ("jo@", "example.org", "0100", "555-1234"):
        assert secret not in everything
    assert "about 2027-04-01 and the $9,366,000 plan" in everything


def dump(db):
    names = [r["name"] for r in db.rows("SELECT name FROM sqlite_master WHERE type = 'table'")]
    return "\n".join(str(tuple(r)) for n in names for r in db.rows(f"SELECT * FROM {n}"))
