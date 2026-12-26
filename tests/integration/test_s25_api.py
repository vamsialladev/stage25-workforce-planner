from __future__ import annotations

import json
import re
import sqlite3
import urllib.error
import urllib.request
from html.parser import HTMLParser

import pytest
from helpers import running

from meridian.stages import s25_pipeline
from meridian.web import snapshot

V = "/api/v1/stage25"


@pytest.fixture
def app(demo25_copy):
    with running(demo25_copy[1]) as s:
        yield client(s)


def client(s):
    def call(path, body=None, user="u-etec-director", raw=None, headers=None):
        data = raw if raw is not None else None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{s.server_address[1]}{path}",
            data,
            {
                "X-Meridian-User": user,
                "Cookie": f"persona={user}",
                "Content-Type": "application/json",
                **(headers or {}),
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                status, text = r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            status, text = e.code, e.read().decode()
        return status, json.loads(text) if path.startswith("/api/") else text

    return call


def make(app, **changes):
    return app(f"{V}/scenarios", {"changes": changes})[1]["scenario_id"]


def test_the_whole_journey(app):
    status, plan = app(f"{V}/plan")
    assert (status, plan["active"], plan["stale"]) == (200, True, [])
    status, freeze = app(f"{V}/scenarios", {"changes": {"freeze_from": 2}})
    assert (status, freeze["active"]) == (201, False)
    adopt = f"{V}/plans/{freeze['scenario_id']}/adopt"
    assert app(adopt, {"action_key": "a"})[0] == 409
    assert app(adopt, {"action_key": "a", "cover_agreed": True})[0] == 200
    approve = f"{V}/decisions/DEC-250002/approve"
    body = {"action_key": "b", "reason": "The tests are protected"}
    assert app(approve, body)[0] == 403
    assert app(approve, body, "u-etec-cto")[1]["state"] == "approved"
    assert app(approve, body, "u-etec-cto")[1]["replayed"] is True
    assert app(f"{V}/export")[1]["records"]["capacity_plan"][0]["seats_at_year_end"] == 12
    assert (
        app(
            f"{V}/decisions/DEC-250002/appeal", {"action_key": "c", "reason": "Please ask us first"}, "u-etec-engineer"
        )[0]
        == 200
    )
    assert (
        app(
            f"{V}/decisions/DEC-250002/hear",
            {"action_key": "d", "outcome": "upheld", "reason": "They were asked"},
            "u-etec-hr",
        )[1]["state"]
        == "upheld"
    )


@pytest.mark.parametrize(
    ("method", "path", "body", "user", "status"),
    [
        ("GET", "/plan?scenario=SCN-FY27-VFFFFFFFF", None, "u-etec-director", 404),
        ("GET", "/plan?scenario=SCN-FY27-BASE", None, "u-etec-director", 404),
        ("GET", "/plan", None, "nobody", 401),
        ("GET", "/plan", None, "u-analyst-1", 403),
        ("GET", "/nothing", None, "u-etec-director", 404),
        ("GET", "/decisions/DEC-230001", None, "u-etec-director", 404),
        ("GET", "/decisions/DEC-250001/rights?on=yesterday", None, "u-etec-director", 400),
        ("GET", "/decisions/DEC-250001/rights?on=2020-01-01", None, "u-etec-director", 404),
        ("POST", "/scenarios", {"changes": {"positions_funded": -1}}, "u-etec-director", 400),
        ("POST", "/scenarios", {"changes": {"positions_funded": 20.5}}, "u-etec-director", 400),
        ("POST", "/scenarios", {"changes": {"seed": 1}}, "u-etec-director", 400),
        ("POST", "/scenarios", {"changes": {}}, "u-etec-director", 400),
        ("POST", "/scenarios", {"changes": {"positions_funded": 20}}, "u-etec-engineer", 403),
        ("POST", "/scenarios", {"changes": {"positions_funded": 20}, "extra": 1}, "u-etec-director", 400),
        ("POST", "/acquisition-plan", {"engineers": 0}, "u-etec-director", 400),
        (
            "POST",
            "/critical-services/SVC-05/cover",
            {"action_key": "k", "owner": "POS-10", "backup": "POS-10"},
            "u-etec-ops",
            409,
        ),
        (
            "POST",
            "/critical-services/SVC-05/cover",
            {"action_key": "k", "owner": "POS-10", "backup": "POS-05"},
            "u-etec-ops",
            409,
        ),
        (
            "POST",
            "/critical-services/SVC-05/cover",
            {"action_key": "k", "owner": "POS-10", "backup": ["x"]},
            "u-etec-ops",
            400,
        ),
        (
            "POST",
            "/critical-services/SVC-09/cover",
            {"action_key": "k", "owner": "POS-10", "backup": "POS-04"},
            "u-etec-ops",
            404,
        ),
        ("POST", "/critical-services", {"action_key": "k", "names": 5, "scenario_id": "x"}, "u-etec-ops", 400),
        (
            "POST",
            "/figures",
            {"action_key": "k", "name": "vendor_minor", "value": 1.5, "source": "finance"},
            "u-etec-cfo",
            400,
        ),
        ("POST", "/figures", {"action_key": "k", "name": ["x"], "value": 1, "source": "finance"}, "u-etec-cfo", 400),
        ("POST", "/decisions/DEC-250001/approve", {"action_key": "", "reason": "It fits the plan"}, "u-etec-cfo", 400),
        ("POST", "/decisions/DEC-250001/approve", {"action_key": 7, "reason": "It fits the plan"}, "u-etec-cfo", 400),
        ("POST", "/decisions/DEC-250001/approve", {"reason": "It fits the plan"}, "u-etec-cfo", 400),
        (
            "POST",
            "/decisions/DEC-250001/hand-over",
            {"action_key": "k", "right": "approver", "to": ["x"], "from": "2027-03-01", "reason": "On leave"},
            "u-etec-cfo",
            400,
        ),
    ],
)
def test_refusals(app, method, path, body, user, status):
    got, answer = app(V + path, body, user)
    assert got == status, answer
    assert answer["error"]["message"]


def test_bad_bodies(app):
    assert app(f"{V}/scenarios", raw=b"{")[0] == 400
    assert app(f"{V}/scenarios", raw=b"[1]")[0] == 400
    assert app(f"{V}/scenarios", raw=b"[" * 20_000)[0] == 400
    assert app(f"{V}/scenarios", raw=b"{}", headers={"Content-Type": "text/plain"})[0] == 400
    assert app(f"{V}/scenarios", raw=b"\xff\xfe{}")[0] == 400


def test_a_busy_database_is_503_and_the_same_key_works_later(demo25_copy):
    body = {"action_key": "k", "seat": "POS-04", "passed": True}
    path = f"{V}/critical-services/SVC-05/exercise"
    with running(demo25_copy[1]) as s:
        s.RequestHandlerClass.app.db.conn.execute("PRAGMA busy_timeout = 50")
        other = sqlite3.connect(demo25_copy[1], isolation_level=None)
        other.execute("BEGIN IMMEDIATE")
        assert client(s)(path, body, "u-etec-ops")[0] == 503
        other.execute("ROLLBACK")
        other.close()
        status, answer = client(s)(path, body, "u-etec-ops")
        assert (status, answer["state"], answer["replayed"]) == (200, "ready", False)


def test_only_this_computer(app):
    assert app(f"{V}/plan", headers={"Host": "evil.example"})[0] == 403
    assert (
        app(f"{V}/scenarios", {"changes": {"positions_funded": 20}}, headers={"Origin": "http://evil.example"})[0]
        == 403
    )


def test_a_restart_keeps_everything(demo25_copy):
    first = s25_pipeline.open_planner(demo25_copy[1])
    before = (first.active(), first.cover(), first.now(), first.decision("DEC-250003")["status"])
    first.db.close()
    again = s25_pipeline.open_planner(demo25_copy[1])
    assert before == (again.active(), again.cover(), again.now(), again.decision("DEC-250003")["status"])
    again.db.close()


class Blocks(HTMLParser):
    """Text of every innermost paragraph, list item, table, fact list and note."""

    WANTED = ("p", "li", "table", "dl")

    def __init__(self):
        super().__init__()
        self.stack, self.done = [], []

    def handle_starttag(self, tag, attrs):
        if tag in self.WANTED:
            self.stack.append([tag, ""])

    def handle_endtag(self, tag):
        if self.stack and tag == self.stack[-1][0]:
            self.done.append(self.stack.pop()[1])

    def handle_data(self, data):
        for s in self.stack:
            s[1] += data


PAGES = ("", "/team", "/hiring", "/quarters", "/acquisition", "/decisions")


def test_ceiling_always_shows_both_costs(app):
    """On each page and what-if, any block with the ceiling amount also has the full-year and this-year costs."""
    seen, bare = 0, []
    for sid in ("", make(app, positions_funded=40), make(app, freeze_from=2), make(app, two_departures=1)):
        for page in PAGES:
            status, text = app(f"/workforce{page}" + (f"?scenario={sid}" if sid else ""))
            assert status == 200
            b = Blocks()
            b.feed(text)
            for t in b.done:
                if "9,500,000" in t or "9.5M" in t:
                    seen += 1
                    low = t.lower()
                    if (
                        not ("full year" in low or "full-year" in low)
                        or "this year" not in low
                        or len(set(re.findall(r"\$[\d,]{9,}", t))) < 3
                    ):
                        bare.append((page, sid, t[:200]))
    assert seen > 20
    assert bare == []
    for path in ("/plan", "/sensitivity"):
        answer = json.dumps(app(V + path)[1])
        assert "ceiling_minor" in answer and "full_year" in answer and "this_year" in answer
    a = app(f"{V}/acquisition-plan", {"engineers": 60})[1]
    assert {"ceiling_minor", "with_our_plan"} <= set(a) and {"full_year_minor", "this_year_minor"} <= set(a["cost"])


def test_pages_work_for_every_role_and_escape_what_people_type(app):
    app(
        f"{V}/decisions/DEC-250003/appeal",
        {"action_key": "x", "reason": "<script>alert(1)</script> & more"},
        "u-etec-hr",
    )
    for user in ("director", "cfo", "cto", "hr", "ops", "integration", "engineer"):
        for page in PAGES:
            status, text = app(f"/workforce{page}", user=f"u-etec-{user}")
            assert status == 200, (user, page)
            assert "<script>alert" not in text and "synthetic data" in text
    assert app("/workforce", user="u-analyst-1")[0] == 403
    assert app("/workforce/none")[0] == 404


def test_ids_keep_their_capitals_in_messages(app):
    status, made = app(f"{V}/scenarios", {"changes": {"two_departures": 1}}, "u-etec-director")
    assert status == 201
    gone = app(f"/workforce/team?scenario={made['scenario_id']}")[1]
    assert "The owner, POS-01, is not filled all year" in gone
    body = {"action_key": "price", "name": "vendor_minor", "value": 225_000_000, "source": "New quote (simulated)"}
    assert app(f"{V}/figures", body, "u-etec-cfo")[0] == 200
    old = app("/workforce/decisions")[1]
    assert "evidence is no longer current: EV-" in old and not re.search(r"\b(pos|ev|svc)-\d", gone + old)


def test_the_read_only_copy_is_clean(demo25_copy):
    files = snapshot.build_25(demo25_copy[1])
    assert snapshot.scan(files) == []
    assert snapshot.write(demo25_copy[1], 25) == []
    assert len([f for f in files if f.endswith(".html")]) == 6
    links = {h for t in files.values() for h in re.findall(r'(?:href|src)="([^"#:]+)"', t)}
    assert links <= set(files), "every link opens a file in the copy"


@pytest.mark.parametrize(
    ("name", "text", "blocked"),
    [
        ("a.json", '{"status": "unverified", "note": "assumption"}', False),
        ("a.json", '{"status": "unverified"}', True),
        ("a.json", '{"x": [{"status": "unverified", "note": "maybe"}]}', True),
        ("a.json", '{"status": "Unverified"}', True),
        ("a.json", '{"status": "unverified", "note": "assumption", "why": "unverified guess"}', True),
        ("a.json", '[{"status": "unverified", "note": "assumption"}, {"status": "unverified"}]', True),
        ("a.json", '{"label": "synthetic · unverified"}', True),
        ("a.csv", "seats,synthetic · unverified (assumption)", False),
        ("a.csv", "seats,unverified", True),
        ("a.html", "synthetic data. An Unverified figure", True),
        ("a.html", "synthetic data. $5 synthetic · unverified (assumption)", False),
        ("a.html", "synthetic data. $5 synthetic · unverified", True),
        ("a.html", "synthetic data. $5 synthetic · unverified (guess)", True),
        ("a.html", "synthetic data. I managed 40 people", True),
        ("a.html", "nothing said", True),
        ("a.html", "synthetic data <form>", True),
    ],
)
def test_only_labelled_assumptions_may_be_unverified(name, text, blocked):
    assert bool(snapshot.scan({name: text})) is blocked
