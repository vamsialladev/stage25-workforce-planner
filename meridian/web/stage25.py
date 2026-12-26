"""Routes for the workforce planner: `/api/v1/stage25/...` and the pages under `/workforce`. The rules live in the
planner."""

from __future__ import annotations

import json
import re
import sqlite3
from typing import TYPE_CHECKING, Any

from meridian.core.approvals import Identity, require_tenant
from meridian.stages import s25_acquisition, s25_export, s25_org, s25_rights, s25_store
from meridian.stages.s25_config import InvalidRequest, NotFound, config
from meridian.stages.s25_decisions import IDS
from meridian.stages.s25_plan import Planner
from meridian.web.pages25 import WorkforceSite

if TYPE_CHECKING:
    from meridian.web.server import App

PREFIX = "/workforce"
PAGES = ("home", "team", "hiring", "quarters", "acquisition", "decisions")
SCENARIO, DECISION, SERVICE = r"(SCN-FY27-[A-Z0-9]{1,12})", r"(DEC-\d{6})", r"(SVC-\d{2})"


def attach(app: App) -> None:
    s25_store.ensure(app.db)
    app.planner, app.workforce_site = Planner(app.db), WorkforceSite()


def site(app: App) -> WorkforceSite:
    return app.workforce_site


def lands(who: Identity) -> bool:
    """The planner's own people start here."""
    return who.tenant == config()["tenant"]


def fields(body: dict[str, Any], needed: str, optional: str = "") -> list[Any]:
    """The named fields, in order. An unknown or missing one is refused rather than ignored."""
    want, may = needed.split(), optional.split()
    unknown = sorted(set(body) - {*want, *may})
    if unknown:
        raise InvalidRequest(f"unknown field: {', '.join(str(u)[:40] for u in unknown)}")
    missing = [k for k in want if k not in body]
    if missing:
        raise InvalidRequest(f"missing field: {', '.join(missing)}")
    return [body.get(k) for k in (*want, *may)]


def _text(x: Any, what: str) -> str:
    if not isinstance(x, str):
        raise InvalidRequest(f"{what} must be text")
    return x


def api(
    app: App, method: str, path: str, query: dict[str, str], body: dict[str, Any], who: Identity
) -> tuple[int, dict[str, Any]]:
    p: Planner = app.planner
    require_tenant(who, p.tenant)
    if method == "GET":
        with app.db.lock:  # one connection serves every thread, so a reader waits for a half-finished write
            return _get(p, path, query)
    try:
        json.dumps(body, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError as exc:
        raise InvalidRequest("the JSON has a character that cannot be stored") from exc
    try:
        with app.write_lock:
            return _post(p, path, body, who)
    except sqlite3.OperationalError:  # another process holds the file, and nothing was written
        return 503, {"error": {"code": "busy", "message": "the database is busy: try again with the same key"}}


def _get(p: Planner, path: str, query: dict[str, str]) -> tuple[int, dict[str, Any]]:
    sid = query.get("scenario")
    if path == "/plan":
        return 200, {**p.result(sid), "stale": p.stale()}
    if path == "/critical-services":
        return 200, {"services": p.critical_services(sid)}
    if path == "/organization":
        return 200, {
            "models": s25_org.compare(),
            "skills_matrix": s25_org.skills_matrix(),
            "team_health": s25_org.team_health(p.cover()),
            "learning": s25_org.learning(),
        }
    if path == "/sensitivity":
        return 200, p.facts(p.scenario()["assumptions"])["sensitivity"]
    if path == "/decisions":
        return 200, {"decisions": [p.decision(d) for d in IDS] if p.active() else []}
    if m := re.fullmatch(f"/decisions/{DECISION}", path):
        return 200, p.decision(m[1])
    if m := re.fullmatch(f"/decisions/{DECISION}/rights", path):
        return 200, s25_rights.at(p.db, m[1], query.get("on") or p.now())
    if path == "/export":
        return 200, {"schema_version": s25_export.SCHEMA_VERSION, "stage": 25, "records": s25_export.build(p)}
    raise NotFound("no such address")


def _post(p: Planner, path: str, body: dict[str, Any], who: Identity) -> tuple[int, dict[str, Any]]:
    if path == "/scenarios":
        changes, parent = fields(body, "changes", "parent_id")
        return 201, p.what_if(who, changes, parent and _text(parent, "parent_id"))
    if path == "/acquisition-plan":
        n, sid = fields(body, "engineers", "scenario_id")
        return 200, s25_acquisition.plan(p.scenario(sid and _text(sid, "scenario_id"))["assumptions"], n)
    if m := re.fullmatch(f"/plans/{SCENARIO}/adopt", path):
        key, agreed = fields(body, "action_key", "cover_agreed")
        return 200, p.adopt(who, key, m[1], False if agreed is None else agreed)
    if path == "/critical-services":
        key, names, sid = fields(body, "action_key names scenario_id")
        return 200, p.cover_after_departures(who, key, names, _text(sid, "scenario_id"))
    if m := re.fullmatch(f"/critical-services/{SERVICE}/cover", path):
        key, owner, backup = fields(body, "action_key owner backup")
        return 200, p.name_cover(who, key, m[1], owner, backup)
    if m := re.fullmatch(f"/critical-services/{SERVICE}/exercise", path):
        key, seat, passed = fields(body, "action_key seat passed")
        return 200, p.record_exercise(who, key, m[1], seat, passed)
    if path == "/figures":
        return 200, p.new_figure(who, *fields(body, "action_key name value source"))
    if m := re.fullmatch(f"/decisions/{DECISION}/(approve|decline|appeal|hear|hand-over)", path):
        did, what = m.groups()
        if what in ("approve", "decline"):
            key, reason = fields(body, "action_key reason")
            return 200, p.decide(who, key, did, "approved" if what == "approve" else "declined", reason)
        if what == "appeal":
            key, reason = fields(body, "action_key reason")
            return 200, p.appeal(who, key, did, reason)
        if what == "hear":
            key, outcome, reason = fields(body, "action_key outcome reason")
            return 200, p.hear_appeal(who, key, did, outcome, reason)
        key, right, to, day, reason = fields(body, "action_key right to from reason")
        return 200, p.hand_over(who, key, did, right, _text(to, "to"), day, reason)
    raise NotFound("no such address")


def page(app: App, path: str, query: dict[str, str], who: Identity) -> str:
    require_tenant(who, app.planner.tenant)
    with app.db.lock:
        return render(app.planner, app.workforce_site, path, query, who)


def static_pages(p: Planner) -> dict[str, str]:
    """The read-only copy: the same pages, with no persona and no form."""
    site = WorkforceSite(static=True)
    return {f"{'index' if n == 'home' else n}.html": render(p, site, f"{PREFIX}/{'' if n == 'home' else n}", {}, None)
            for n in PAGES}


def render(p: Planner, site: WorkforceSite, path: str, query: dict[str, str], who: Identity | None) -> str:
    name = path.removeprefix(PREFIX).strip("/") or "home"
    if name not in PAGES:
        raise NotFound("there is no page at this address")
    r, stale, adopted = p.result(query.get("scenario")), p.stale(), p.active() is not None
    if name == "acquisition":
        return site.acquisition(s25_acquisition.plan(r["inputs"]), r["costs"], who)
    ds = [p.decision(d) for d in IDS] if adopted else []
    if name == "decisions":
        on, rights = query.get("on") or p.now()[:10], {}
        for d in IDS:
            try:
                rights[d] = s25_rights.at(p.db, d, on)
            except NotFound:
                rights[d] = {}
        return site.decisions(ds, rights, on, stale if adopted else [], who)
    if name == "team":
        return site.team(
            r,
            p.critical_services(r["scenario_id"]),
            s25_org.skills_matrix(),
            s25_org.compare(),
            s25_org.team_health(p.cover()),
            s25_org.learning(),
            stale,
            adopted,
            who,
        )
    f = p.facts(p.scenario()["assumptions"])
    if name == "hiring":
        return site.hiring(r, f, f["sensitivity"], stale, adopted, who)
    if name == "quarters":
        return site.quarters(r, f["sensitivity"], stale, adopted, who)
    return site.home(r, f, ds, stale, who)
