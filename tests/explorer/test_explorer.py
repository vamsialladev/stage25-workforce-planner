"""The figures match the saved reports, and the page opens and works. Synthetic data only."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import pytest

from explorer import figures as fx

APP = str(Path(__file__).resolve().parents[2] / "explorer" / "streamlit_app.py")


def test_every_figure_reads_what_is_published():
    assert fx.problems() == []


def test_the_exports_are_the_ones_in_the_manifest():
    assert fx.changed_exports() == []


def test_a_wrong_figure_is_caught():
    good = fx.load()[0]
    assert any("expects '41'" in p for p in fx.problems([dataclasses.replace(good, expect="41")]))
    assert any("cannot read" in p for p in fx.problems([dataclasses.replace(good, fields=["plans.none"])]))


def test_the_explorer_only_reads():
    for name in ("streamlit_app.py", "figures.py"):
        code = (fx.ROOT / "explorer" / name).read_text(encoding="utf-8")
        assert not re.search(r"write_|open\(|\brequests\b|urllib|sqlite|environ|secrets|subprocess|\bmeridian\b", code), name


@pytest.fixture
def page():
    testing = pytest.importorskip("streamlit.testing.v1")
    at = testing.AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    return at


def test_it_opens_on_the_decision_and_says_what_it_is(page):
    assert "Fund up to 39 positions" in page.warning[0].value
    assert "not evidence that Vamsi managed an organization" in page.info[0].value
    assert [m.value.replace("\\", "") for m in page.metric] == ["39", "20", "-$60,000", "$5,372,000"]


def test_every_plan_opens_and_keeps_the_critical_tests(page):
    for k in ("fund", "freeze", "two_leave", "two_leave_in_a_freeze"):
        page.selectbox(key="plan").set_value(k).run()
        assert not page.exception
        work = fx.data("reports/stage-25/quarterly_plan.json")["plans"][k]["objectives"]
        assert all(o["quarter"] == o["planned_quarter"] for o in work if o["protected"])


def test_dollar_signs_never_turn_into_formulas(page):
    for x in (*page.markdown, *page.warning, *page.info):
        assert "$" not in x.value.replace("\\$", ""), x.value[:80]
