from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.browser
AXE = Path(os.environ.get("AXE_PATH", Path(__file__).parents[2] / "node_modules/axe-core/axe.min.js"))
PAGES = ("", "/team", "/hiring", "/quarters", "/acquisition", "/decisions")


@pytest.fixture
def go(workforce_site, open_page):
    return lambda path, user="director", *a, **kw: open_page(f"/workforce{path}", f"u-etec-{user}", *a, **kw)


@pytest.mark.parametrize(("width", "dark"), [(375, False), (1280, False), (1280, True)])
def test_workforce_pages_pass_axe_and_fit_the_screen(go, width, dark):
    if not AXE.exists():
        pytest.skip("axe-core is not installed; set AXE_PATH")
    for path in PAGES:
        for user in ("ops", "cto") if path in ("/team", "/decisions") else ("director",):
            page = go(path, user, width, dark)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{path} scrolls sideways"
            for d in page.locator("details").all():
                d.evaluate("e => e.open = true")
            page.evaluate(AXE.read_text(encoding="utf-8"))
            found = page.evaluate("axe.run().then(r => r.violations.map(v => v.id + v.nodes[0].html.slice(0, 120)))")
            assert found == [], f"{path} at {width}"
            assert page.locator("h1").count() == 1


def tab_to(page, selector):
    for _ in range(80):
        if page.evaluate("s => document.activeElement.matches(s)", selector):
            return
        page.keyboard.press("Tab")
    raise AssertionError(f"the keyboard never reached {selector}")


def test_a_freeze_from_what_if_to_approval_with_the_keyboard(go):
    page = go("/hiring")
    tab_to(page, "#w-freeze")
    page.keyboard.press("ArrowDown")
    tab_to(page, "form[data-kind=scenario] button")
    page.keyboard.press("Enter")
    page.wait_for_url("**scenario=SCN-FY27-V*")
    assert "This is a what-if" in page.inner_text("main")
    assert "$4,128,000" in page.inner_text(".lead")
    tab_to(page, "input[name=cover_agreed]")
    page.keyboard.press("Space")
    tab_to(page, "form[data-api$=adopt] button")
    page.keyboard.press("Enter")
    page.wait_for_selector("form[data-api$=adopt] a[data-reload]:not([hidden])")
    page.keyboard.press("Enter")
    page.wait_for_url("**/workforce")
    boss = go("/decisions", "cto")
    tab_to(boss, "#approve-DEC-250002")
    boss.keyboard.type("The critical tests are protected")
    tab_to(boss, "form[data-api$='DEC-250002/approve'] button")
    boss.keyboard.press("Enter")
    boss.wait_for_selector("form[data-api$='DEC-250002/approve'] a[data-reload]:not([hidden])")
    boss.reload()
    card = boss.locator("section", has=boss.locator("#DEC-250002")).inner_text()
    assert "Approved" in card and "The critical tests are protected" in card


def test_operations_changes_cover_on_the_team_page(go):
    page = go("/team", "ops", 375)
    page.locator("summary", has_text="SVC-05").focus()
    page.keyboard.press("Enter")
    page.select_option("#o-SVC-05", "POS-10")
    page.locator("form[data-api$='SVC-05/cover'] button").press("Enter")
    page.wait_for_selector("form[data-api$='SVC-05/cover'] a[data-reload]:not([hidden])")
    page = go("/decisions", "cfo", 375)
    assert "Every decision needs review" in page.inner_text("main")
    assert page.locator("form[data-api$=approve]").count() == 0, "nobody can approve on old evidence"


def test_a_refusal_is_said_in_words(go):
    page = go("/team", "ops", expect_errors=True)
    page.locator("summary", has_text="SVC-05").click()
    page.select_option("#o-SVC-05", "POS-04")
    page.locator("form[data-api$='SVC-05/cover'] button").click()
    page.wait_for_selector("form[data-api$='SVC-05/cover'] .is-error")
    assert "same seat" in page.inner_text("form[data-api$='SVC-05/cover'] [role=status]")


def test_rights_on_another_day(go):
    page = go("/decisions")
    assert "Acting CTO" not in page.inner_text("table:has-text('Hears appeals')")
    page.fill("#on", "2027-02-01")
    page.click("text=Show >> nth=-1")
    page.wait_for_url("**on=2027-02-01**")
    assert "Acting CTO" in page.inner_text("table:has-text('Hears appeals')")
