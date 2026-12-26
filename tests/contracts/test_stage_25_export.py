from __future__ import annotations

import copy
import json
import re
import shutil

import jsonschema
import pytest
import stand_in_readers as readers

from meridian import paths
from meridian.stages.s25_export import RECORDS

NAMES = (*RECORDS, "manifest")


def schema(name):
    return json.loads((paths.CONTRACTS / f"stage-25-{name.replace('_', '-')}.schema.json").read_text(encoding="utf-8"))


@pytest.fixture
def folder(demo25_run):
    return demo25_run[1] / "exports" / "stage-25"


@pytest.mark.parametrize("name", NAMES)
def test_stage25_export_schema(folder, name):
    s = schema(name)
    jsonschema.Draft202012Validator.check_schema(s)
    jsonschema.validate(
        json.loads((folder / f"{name}.json").read_text(encoding="utf-8")), s, jsonschema.Draft202012Validator
    )


def test_the_schema_refuses_a_name_or_a_rating(folder):
    body = json.loads((folder / "capacity_plan.json").read_text(encoding="utf-8"))
    for field in ("person_name", "rating"):
        bad = copy.deepcopy(body)
        bad["records"][0]["critical_services"][0][field] = "x"
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, schema("capacity_plan"))


def test_consumer_26_a_freeze_moves_the_waves_and_keeps_the_parity_tests(folder):
    data = readers.load(folder)
    plans = {p["name"]: readers.stage_26(p) for p in data["capacity_plan"]}
    calm, freeze = plans["The adopted plan"], plans["Hiring freeze at 12"]
    assert calm["tests"] == freeze["tests"] == {"OBJ-03": (2, 10)}
    assert calm["waves"] == {"OBJ-05": 2, "OBJ-06": 3}
    assert freeze["waves"] == {"OBJ-05": 3, "OBJ-06": "after FY2027"}
    assert freeze["agree_in_advance"] == {"OBJ-03": {"qa": 2.4}}
    assert plans["Two senior seats leave in a freeze"]["help_needed"] == {"OBJ-03": {"backend": 2}}
    assert {p["tests"]["OBJ-03"] for p in plans.values()} == {(2, 10)}, "whole and on time in every plan"


@pytest.mark.parametrize("name", RECORDS)
def test_consumer_26_refuses_a_changed_file(folder, tmp_path, name):
    shutil.copytree(folder, tmp_path / "x")
    f = tmp_path / "x" / f"{name}.json"
    f.write_bytes(f.read_bytes().replace(b"synthetic", b"Synthetic", 1) + b" ")
    with pytest.raises(readers.Refused):
        readers.load(tmp_path / "x")


def test_consumer_30_builds_the_board_pack(folder):
    pack = readers.stage_30(readers.load(folder))
    assert [p["decision"] for p in pack] == ["DEC-250001", "DEC-250002", "DEC-250003", "DEC-250004"]
    assert [p["status"] for p in pack] == ["proposed", "proposed", "approved", "proposed"]
    for p in pack:
        assert p["approver"].endswith("(simulated)")
        assert all((folder.parents[1] / a).exists() for a in p["evidence"])


def test_every_deferred_item_can_be_picked_up_again(folder):
    rows = readers.load(folder)["deferred_work"]
    assert rows
    for r in rows:
        assert r["reason"] and r["owner_seat"]
        assert bool(r["restart_condition"]) == r["after_fiscal_year"]


def test_the_ceiling_never_stands_alone_in_a_file(demo25_run):
    """Any object with a ceiling also carries both costs. Any decision text with the ceiling names both costs."""
    seen = 0

    def text(x):
        return json.dumps(x, ensure_ascii=False)

    def walk(x, where):
        nonlocal seen
        if isinstance(x, dict):
            if any(k.startswith("ceiling_") and k != "ceiling_applies_to" for k in x):
                seen += 1
                assert "full_year" in text(x) and "this_year" in text(x), where
            for v in x.values():
                walk(v, where)
        elif isinstance(x, list):
            [walk(v, where) for v in x]

    for f in [*demo25_run[1].glob("exports/stage-25/*.json"), *demo25_run[1].glob("reports/stage-25/*.json")]:
        walk(json.loads(f.read_text(encoding="utf-8")), f.name)
    assert seen > 10
    head = (demo25_run[1] / "reports/stage-25/workforce_forecast.csv").read_text(encoding="utf-8").splitlines()[0]
    assert {"full_year_usd", "this_year_usd", "ceiling_usd"} <= set(head.split(","))
    for d in json.loads((demo25_run[1] / "exports/stage-25/decisions.json").read_text(encoding="utf-8"))["records"]:
        for a in d["alternatives"]:
            if "ceiling" in a["reason"]:
                assert "full year" in a["reason"] and "this year" in a["reason"], a["reason"]
    for e in json.loads((demo25_run[1] / "exports/stage-25/evidence.json").read_text(encoding="utf-8"))["records"]:
        if "ceiling" in e["unit"]:
            assert re.search(r"[Tt]his year's cost (?:is|would be) \$[\d,]+", e["limitations"]), e["evidence_id"]
