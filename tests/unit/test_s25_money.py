"""The expected values come from the approved plan, sections 6 and 8. They were fixed before this code existed."""

from __future__ import annotations

import pytest

from meridian.stages import s25_acquisition as acquisition
from meridian.stages import s25_sensitivity as sensitivity
from meridian.stages.s25_budget import costs, most_seats, starter_verdict
from meridian.stages.s25_config import InvalidRequest, check_inputs, config, defaults


def usd(x):
    return x * 100


def money(**changes):
    c = costs({**defaults(), **changes})
    return c["full_year"]["total_minor"], c["this_year"]["total_minor"], c["ceiling_minor"], c["fits"]


def test_budget_40_vs_ceiling():
    assert money(positions_funded=40) == (usd(9_560_000), usd(6_852_500), usd(9_500_000), False)
    assert costs({**defaults(), "positions_funded": 40})["full_year"]["left_minor"] == usd(-60_000)


def test_budget_39_fits():
    assert money() == (usd(9_366_000), usd(6_801_000), usd(9_500_000), True)
    c = costs(defaults())
    assert (c["full_year"]["left_minor"], c["most_seats"]) == (usd(134_000), 39)


@pytest.mark.parametrize(
    ("changes", "full", "year"),
    [
        ({"freeze_from": 2}, 4_128_000, 4_128_000),
        ({"two_departures": 1}, 9_366_000, 6_714_000),
        ({"freeze_from": 2, "two_departures": 1}, 3_740_000, 3_843_000),
        ({"positions_funded": 37, "vendor_minor": usd(2_250_000)}, 9_428_000, 7_148_000),
        ({"positions_funded": 32, "vendor_minor": usd(3_150_000)}, 9_358_000, 7_790_500),
    ],
)
def test_run_rate_vs_in_year(changes, full, year):
    assert money(**changes)[:2] == (usd(full), usd(year))


def test_the_two_costs_are_never_added():
    c = costs(defaults())
    both = c["full_year"]["total_minor"] + c["this_year"]["total_minor"]
    assert both not in [v for part in (c, c["full_year"], c["this_year"]) for v in part.values()]


@pytest.mark.parametrize(("allocation", "fits"), [(985_895 * 1000, 39), (985_894 * 1000, 38)])
def test_the_ceiling_is_exact_at_the_figure_itself(allocation, fits):
    """39 seats cost $9,366,000. An allocation whose ceiling is a few dollars above fits them; a few below does not."""
    assert most_seats({**defaults(), "allocation_minor": allocation}) == fits


def test_acquisition_100_day_plan():
    a = acquisition.plan(defaults())
    assert [v["total_minor"] for v in a["integration"].values()] == [usd(414_000), usd(1_167_000), usd(2_334_000)]
    assert [v["tools_minor"] for v in a["integration"].values()] == [usd(225_000), usd(675_000), usd(1_350_000)]
    assert [v["retention_minor"] for v in a["integration"].values()] == [usd(114_000), usd(342_000), usd(684_000)]
    assert a["cost"] == {
        "full_year_minor": usd(11_640_000),
        "this_year_minor": usd(5_940_000),
        "training_included_minor": usd(240_000),
    }
    ours = a["with_our_plan"]
    assert (ours["full_year_minor"], ours["this_year_minor"]) == (usd(21_006_000), usd(12_741_000))
    assert list(ours["this_year_with_integration_minor"].values()) == [
        usd(13_155_000),
        usd(13_908_000),
        usd(15_075_000),
    ]
    assert a["knowledge_transfer"]["engineer_weeks"] == 120
    assert round(a["knowledge_transfer"]["worth_minor"] / 100) == 438_462
    assert (a["day_one"], a["day_100"], a["fits_current_budget"]) == ("2027-07-01", "2027-10-08", False)
    seen = {(m["by"], m["workstream"]) for m in a["milestones"]}
    assert seen == {
        (d, w)
        for d in ("Day 1", "Day 30", "Day 60", "Day 100")
        for w in ("Continuity", "Knowledge transfer", "Organization", "Cost")
    }
    assert all(m["owner"] and m["exit_check"] for m in a["milestones"])


@pytest.mark.parametrize("n", [0, -1, 501, 2.5, "60", True])
def test_acquisition_size_is_checked(n):
    with pytest.raises(InvalidRequest):
        acquisition.plan(defaults(), n)


def test_training_is_counted_once():
    a = acquisition.plan(defaults())
    parts = a["integration"]["low"]
    assert parts["total_minor"] == parts["tools_minor"] + parts["retention_minor"] + parts["advice_minor"]
    assert not any("training" in k for k in parts)


@pytest.mark.parametrize(
    ("args", "answer"),
    [
        ((40, 190_000, 4_000, 10_000_000, 5, 1_800_000), "Revise the plan"),
        ((30, 190_000, 4_000, 10_000_000, 5, 1_800_000), "Fund hiring in waves"),
        ((30, 190_000, 4_000, 10_000_000, 5, 1_800_000, "hiring freeze"), "Revise the plan"),
        ((30, 190_000, 4_000, 3_000_000, 5, 1_800_000, "hiring freeze"), "Escalate the funding gap"),
    ],
)
def test_starter_verdicts_reproduced(args, answer):
    assert starter_verdict(*args) == answer


def test_every_assumption_is_labelled():
    for name, x in config()["inputs"].items():
        assert (x["origin"], x["status"], x["note"]) == ("synthetic", "unverified", "assumption"), name
        assert x["source"] in ("brief", "chosen for this stage"), name
        assert x["why"] and x["unit"], name
        assert x["range"][0] <= x["value"] <= x["range"][1], name
    for part in ("seats", "services", "objectives", "learning", "organization", "acquisition", "exercises_passed"):
        assert config()[part]["label"] == {"origin": "synthetic", "status": "unverified", "note": "assumption"}
    for result in (costs(defaults()), acquisition.plan(defaults()), sensitivity.table(defaults())):
        assert result["label"] == "synthetic · projected"


@pytest.mark.parametrize(
    "changes",
    [
        {"positions_funded": 39.0},
        {"positions_funded": True},
        {"positions_funded": "39"},
        {"positions_funded": 41},
        {"positions_funded": 11},
        {"vendor_minor": -1},
        {"salary_of_jane": 1},
        {"weeks_x100": None},
    ],
)
def test_bad_inputs_are_refused(changes):
    with pytest.raises(InvalidRequest):
        check_inputs(changes)
