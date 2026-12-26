from __future__ import annotations

from itertools import combinations, permutations

import pytest

from meridian.stages import s25_cover as cover
from meridian.stages import s25_org as org
from meridian.stages import s25_sensitivity as sensitivity
from meridian.stages.s25_budget import in_seat, roster
from meridian.stages.s25_capacity import work_out
from meridian.stages.s25_config import LATER as L
from meridian.stages.s25_config import config, defaults, objectives, services

FREEZE, GONE = {"freeze_from": 2}, {"two_departures": 1}


def run(**changes):
    return work_out({**defaults(), **changes})


def moves(q5=None, q6=None, q7=None, q8=None, q4=None):
    return {k: v for k, v in (("OBJ-04", q4), ("OBJ-05", q5), ("OBJ-06", q6), ("OBJ-07", q7), ("OBJ-08", q8)) if v}


def test_freeze_at_12_delays_commitments():
    r = run(**FREEZE)
    assert r["moved"] == moves(3, L, L, L)
    for o in r["objectives"]:
        if o["quarter"] != o["planned_quarter"]:
            assert o["reason"] and o["owner_seat"]
        if o["quarter"] == L:
            assert o["restart_condition"]


def test_nothing_moves_at_39_or_40():
    assert run()["moved"] == run(positions_funded=40)["moved"] == {}


@pytest.mark.parametrize(
    "changes",
    [
        {**base, **change}
        for base in ({}, FREEZE, GONE, {**FREEZE, **GONE}, {**FREEZE, "reskill": 1}, {**FREEZE, "reskill": 2})
        for _, change in sensitivity.ROWS
    ],
)
def test_freeze_preserves_critical_tests(changes):
    """In every plan and every sensitivity row. A shortage becomes cover to agree, never a smaller or later test."""
    r = run(**changes)
    effort = {**defaults(), **changes}["effort_pct"]
    want = {o["objective_id"]: o for o in objectives() if o["protected"]}
    got = {o["objective_id"]: o for o in r["objectives"] if o["protected"]}
    assert set(got) == set(want) == {"OBJ-01", "OBJ-02", "OBJ-03"}
    for k, o in got.items():
        assert o["quarter"] == want[k]["quarter"]
        assert o["weeks_by_skill"] == {s: pytest.approx(w * effort / 100) for s, w in want[k]["weeks"].items()}


def test_the_qa_cover_condition():
    """In a freeze, Q2 needs 12 QA weeks and has exactly 12. So help must be agreed in advance."""
    qa = run(**FREEZE)["quarters"][1]["skills"]["qa"]
    assert (qa["gross_weeks"] - qa["run_weeks"], qa["protected_test_weeks"], qa["free_weeks"]) == (12, 12, 0)
    assert run(**FREEZE)["cover_needed"] == {}
    assert run(**FREEZE)["standby"] == {"OBJ-03": {"qa": 2.4}}
    assert run(**FREEZE, weeks_x100=900, first_quarter_x100=450)["cover_needed"] == {"OBJ-03": {"qa": 2}}
    assert run(**FREEZE, effort_pct=110)["cover_needed"] == {"OBJ-03": {"qa": 1.2}}
    assert run()["standby"] == {}, "with 39 seats no help is needed"


def test_two_departures():
    assert run(**GONE)["moved"] == moves(3, 4)
    r = run(**GONE, **FREEZE)
    assert r["moved"] == moves(L, L, L, L)
    assert r["cover_needed"] == {"OBJ-03": {"backend": 2}}


def test_leavers_not_restored_during_freeze():
    rows = roster({**defaults(), **FREEZE, **GONE})
    assert [len(in_seat(rows, q)) for q in (1, 2, 3, 4)] == [12, 10, 10, 10]
    assert not {"POS-01", "POS-09"} & {r["position_id"] for r in in_seat(rows, 4)}


def test_completion_is_not_proficiency():
    assert run(**FREEZE, reskill=2)["moved"] == moves(3, 4, L, L)
    assert run(**FREEZE, reskill=1)["moved"] == moves(3, L, L, L)
    q4 = [run(**FREEZE, reskill=n)["quarters"][3]["skills"]["backend"]["gross_weeks"] for n in (0, 1, 2)]
    assert q4 == [20, 20, 30]


def test_weeks_always_add_up():
    for _, change in sensitivity.ROWS:
        for plan in sensitivity.PLANS.values():
            for q in run(**{**change, **plan})["quarters"]:
                for s in q["skills"].values():
                    used = s["run_weeks"] + s["protected_test_weeks"] + s["committed_weeks"] + s["free_weeks"]
                    assert used - s["service_shortfall_weeks"] == pytest.approx(s["gross_weeks"])


def test_a_service_that_cannot_be_run_is_reported():
    r = run(**FREEZE, **GONE, weeks_x100=500, first_quarter_x100=250)
    assert {(s["quarter"], s["skill"], s["weeks"]) for s in r["services_short"]} >= {(2, "backend", 1)}


B2, Q2 = {"OBJ-03": {"backend": 2}}, {"OBJ-03": {"qa": 2}}
AS_FREEZE, AS_BOTH = (moves(3, L, L, L), {}), (moves(L, L, L, L), B2)
EXPECTED = {  # rows and columns of the approved sensitivity table: 39 seats, freeze, two leave, two leave in a freeze
    "As planned": (({}, {}), AS_FREEZE, (moves(3, 4), {}), AS_BOTH),
    "Waves and replacements one quarter late": ((moves(3, 4, 4, L), {}), AS_FREEZE, (moves(3, 4, 4, L), B2), AS_BOTH),
    "Two quarters late": ((moves(3, L, L, L), {}), AS_FREEZE, (moves(4, L, L, L), B2), AS_BOTH),
    "All 27 hires on 1 April": (({}, {}), AS_FREEZE, ({}, {}), AS_BOTH),
    "New hires give nothing in their first quarter": ((moves(3, 4), {}), AS_FREEZE, (moves(3, 4), B2), AS_BOTH),
    "11 weeks per seat, not 10": (({}, {}), AS_FREEZE, (moves(3, 4), {}), (AS_BOTH[0], {"OBJ-03": {"backend": 1}})),
    "9 weeks per seat": (
        ({}, {}),
        (AS_FREEZE[0], Q2),
        (moves(3, 4), {}),
        (AS_BOTH[0], {"OBJ-03": {"backend": 3, "qa": 2}}),
    ),
    "8 weeks per seat": (
        (moves(3, 4, q4=2), {"OBJ-01": {"qa": 2}}),
        (moves(L, L, L, L, L), {"qa": 6}),
        (moves(3, 4, q4=3), {"qa": 2}),
        (moves(L, L, L, L, L), {"backend": 4, "qa": 6}),
    ),
    "Objectives take 20% less work": (
        ({}, {}),
        AS_FREEZE,
        (moves(3, 4), {}),
        (AS_BOTH[0], {"OBJ-03": {"backend": 0.8}}),
    ),
    "Objectives take 10% more": (
        ({}, {}),
        (AS_FREEZE[0], {"OBJ-03": {"qa": 1.2}}),
        (moves(3, 4), {}),
        (AS_BOTH[0], {"OBJ-03": {"backend": 2.6, "qa": 1.2}}),
    ),
    "Objectives take 20% more": (
        (moves(3, 4, q4=2), {}),
        (moves(3, L, L, L, L), {"OBJ-03": {"qa": 2.4}}),
        (moves(3, 4, q4=3), {}),
        (moves(L, L, L, L, L), {"OBJ-03": {"backend": 3.2, "qa": 2.4}}),
    ),
    "Migration waves planned one quarter later": ((moves(3, 4), {}), AS_FREEZE, (moves(3, 4), {}), AS_BOTH),
}


def _sum(c):
    """The approved table gives cover per skill. Some rows spread it over two tests."""
    if c and all(not isinstance(v, dict) for v in c.values()):
        return c
    out = {}
    for v in c.values():
        for s, w in v.items():
            out[s] = round(out.get(s, 0) + w, 2)
    return out


def test_sensitivity_table():
    t = sensitivity.table(defaults())
    assert [r["change"] for r in t["objectives"]] == list(EXPECTED)
    for r in t["objectives"]:
        for (plan, got), (moved, need) in zip(r["plans"].items(), EXPECTED[r["change"]], strict=True):
            assert (got["moved"], _sum(got["cover_needed"])) == (moved, _sum(need)), (r["change"], plan)
    assert [(c["seats"], c["full_year_minor"] // 100, c["this_year_minor"] // 100) for c in t["costs"]] == [
        (39, 9_366_000, 6_801_000),
        (39, 9_366_000, 5_482_500),
        (39, 9_366_000, 4_591_500),
        (39, 9_366_000, 8_083_500),
        (37, 9_428_000, 7_148_000),
        (32, 9_358_000, 7_790_500),
    ]
    assert all(c["ceiling_minor"] == 950_000_000 and c["fits"] for c in t["costs"])
    assert t["rows_where_seat_40_changes_an_objective"] == 0


# Owners and backups ------------------------------------------------------------------------------------------------

BEFORE = {
    "SVC-01": ("POS-01", "POS-02"),
    "SVC-02": ("POS-02", "POS-03"),
    "SVC-03": ("POS-07", "POS-08"),
    "SVC-04": ("POS-11", "POS-12"),
    "SVC-05": ("POS-09", None),
}


def steady(**changes):
    return cover.steady_seats(roster({**defaults(), **changes}))


def test_the_missing_backup_shows_before_anybody_leaves():
    bad = {k: v for k, v in cover.problems(cover.first_names(), steady()).items() if v}
    assert cover.first_names() == BEFORE
    assert bad == {"SVC-05": ["no backup"]}


def test_reassignment_after_two_departures():
    lost = {k for k, v in cover.problems(BEFORE, steady(**GONE)).items() if any("owner" in x for x in v)}
    assert lost == {"SVC-01", "SVC-05"}
    after = {k: tuple(v) for k, v in config()["cover_after_departures"].items()}
    assert not any(cover.problems(after, steady(**GONE)).values())


@pytest.mark.parametrize(
    ("service", "names", "why"),
    [
        ("SVC-05", ("POS-10", "POS-10"), "same seat"),
        ("SVC-05", ("POS-10", "POS-05"), "does not have the skill"),
        ("SVC-05", ("POS-02", "POS-10"), "already owner"),
        ("SVC-05", ("POS-99", "POS-10"), "not filled all year"),
        ("SVC-05", ("POS-10", "POS-13"), "not filled all year"),
        ("SVC-05", (None, "POS-10"), "no owner"),
    ],
)
def test_bad_cover_is_named(service, names, why):
    found = cover.problems({**BEFORE, service: names}, steady())[service]
    assert any(why in x for x in found), found


def test_a_seat_backs_up_at_most_two():
    names = {**BEFORE, "SVC-01": ("POS-01", "POS-04"), "SVC-02": ("POS-02", "POS-04"), "SVC-05": ("POS-09", "POS-04")}
    assert any("already backup" in x for x in cover.problems(names, steady())["SVC-05"])


def _some_valid_cover(seats):
    """A search that exists only in this test. The app never proposes names."""
    ids = [s["service_id"] for s in services()]
    fits = {s["service_id"]: [p for p, skill in seats.items() if skill in s["skills"]] for s in services()}

    def backups(i, owners, load):
        if i == len(ids):
            return ()
        for p in fits[ids[i]]:
            if p != owners[i] and load.get(p, 0) < 2:
                rest = backups(i + 1, owners, {**load, p: load.get(p, 0) + 1})
                if rest is not None:
                    return (p, *rest)
        return None

    for owners in permutations(seats, len(ids)):
        if all(o in fits[i] for o, i in zip(owners, ids, strict=True)):
            found = backups(0, owners, {})
            if found is not None:
                return dict(zip(ids, zip(owners, found, strict=True), strict=True))
    return None


def test_any_two_of_the_twelve_can_leave():
    everyone = steady()
    pairs = list(combinations([p for p in everyone if int(p[4:]) <= 12], 2))
    assert len(pairs) == 66
    for pair in pairs:
        left = {p: s for p, s in everyone.items() if p not in pair}
        names = _some_valid_cover(left)
        assert names and not any(cover.problems(names, left).values()), pair


# Organization ------------------------------------------------------------------------------------------------------


def test_organization_models_are_counted():
    rows = {(r["model"], r["seats"]): r for r in org.compare()}
    assert {k: r["skills_that_rest_on_one_seat"] for k, r in rows.items()} == {
        ("central", 12): 0,
        ("federated", 12): 3,
        ("hub", 12): 2,
        ("central", 39): 0,
        ("federated", 39): 3,
        ("hub", 39): 0,
    }
    assert {k: r["divisions_with_their_own_engineers"] for k, r in rows.items() if k[1] == 39} == {
        ("central", 39): 0,
        ("federated", 39): 4,
        ("hub", 39): 4,
    }
    for r in rows.values():
        assert r["services_with_a_backup_in_the_unit"] == 5, "backups do not separate the models: say so"


def test_skills_matrix_is_counts_only():
    rows = org.skills_matrix()
    assert sum(r["seats_now"] for r in rows) == 12
    assert sum(r["seats_at_39"] for r in rows) == 39
    assert sum(r["acquired_seats"] for r in rows) == 60


def test_39_is_a_limit_and_not_what_the_work_needs():
    """Found while looking at the finished pages: the listed work needs far fewer seats than the ceiling allows."""
    assert run(positions_funded=20)["moved"] == {}
    assert run(positions_funded=19)["moved"] != {}
    q4 = run()["quarters"][3]["skills"].values()
    assert (sum(s["free_weeks"] for s in q4), sum(s["gross_weeks"] for s in q4)) == (259, 345)
    fewest = {r["change"]: r["fewest_seats"] for r in sensitivity.table(defaults())["objectives"]}
    assert list(fewest.values()) == [20, 19, 12, 20, 29, 19, 24, 38, 19, 24, 37, 29]
    for name, change in sensitivity.ROWS:  # one seat fewer must change a date or need more help
        n, full = fewest[name], run(**change)
        if n > 12:
            less = run(**change, positions_funded=n - 1)
            assert (less["moved"], less["cover_needed"]) != (full["moved"], full["cover_needed"]), name
