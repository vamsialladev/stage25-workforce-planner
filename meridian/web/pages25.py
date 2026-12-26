"""Stage 25's pages. The live app and the read-only copy use the same functions; `static=True` leaves out every form."""

from __future__ import annotations

from html import escape
from typing import Any

from meridian.core.approvals import Identity
from meridian.core.money import fmt
from meridian.stages.s25_budget import in_seat, roster
from meridian.stages.s25_config import ASSUMPTION, LATER, MARGIN, PROJECTED, QUARTER_START, config, identities
from meridian.stages.s25_decisions import help_needed, unassigned, when

NAV = (("home", "Summary"), ("team", "Team"), ("hiring", "Hiring and cost"), ("quarters", "Quarterly plan"),
       ("acquisition", "Acquisition"), ("decisions", "Decisions"))
STATUS = {"kept": "On time", "moved": "Moved", "later": "After FY2027", "needs_cover": "On time, needs help"}
DECISION = {"proposed": "Waiting for a decision", "approved": "Approved", "declined": "Declined", "appealed": "Appealed",
            "upheld": "Decided, appeal heard", "sent_back": "Sent back after an appeal"}
BACKUP = {"ready": "Ready: passed the exercise", "named": "Named, not tested", "missing": "Missing"}
RIGHTS = (("recommender", "Recommends"), ("approver", "Approves"), ("operator", "Runs it"), ("appeal_owner", "Hears appeals"))


def esc(x: Any) -> str:
    return escape(str(x), quote=True)


def sentence(parts: list[str]) -> str:
    """Starts with a capital and leaves the rest alone. `capitalize()` would turn POS-01 into pos-01."""
    text = "; ".join(parts)
    return text[:1].upper() + text[1:]


def usd(minor: int) -> str:
    return fmt(minor, 0)


def quarter(q: Any) -> str:
    return esc(q if q == LATER else f"Q{q}")


def names(cover: dict[str, Any]) -> str:
    return ", ".join(f"{w:g} {config()['skills'][s]}" for s, w in cover.items())


def spread(low: int, high: int) -> str:
    return str(low) if low == high else f"{low} to {high}"


def table(label: str, head: list[tuple[str, bool]], rows: list[list[Any]], caption: str = "", total: int = -1) -> str:
    """Cells are ready-made HTML. The first cell of a row is its header. On a phone each row becomes a small list."""
    cols = "".join(f'<th scope="col"{" class=num" if num else ""}>{escape(h)}</th>' for h, num in head)
    body = ""
    for n, r in enumerate(rows):
        cells = f'<th scope="row" data-label="{esc(head[0][0])}"><span>{r[0]}</span></th>' + "".join(
            f'<td{" class=num" if num else ""} data-label="{esc(h)}"><span>{c}</span></td>' for c, (h, num) in zip(r[1:], head[1:], strict=True))
        body += f'<tr{" class=total" if n == total else ""}>{cells}</tr>'
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{esc(label)}"><table class="stack">'
            + (f"<caption>{caption}</caption>" if caption else "")
            + f"<thead><tr>{cols}</tr></thead><tbody>{body}</tbody></table></div>")


def both(c: dict[str, Any]) -> str:
    """The ceiling is only ever written here and in `cost_rows`, so it cannot appear without the two costs."""
    left = c["full_year"]["left_minor"]
    return (f'{usd(c["full_year"]["total_minor"])} in a full year and {usd(c["this_year"]["total_minor"])} this year, against a '
            f'full-year ceiling of {usd(c["ceiling_minor"])} ({usd(abs(left))} {"under" if left >= 0 else "over"})')


COST_HEAD = [("Plan", False), ("Seats", True), ("Full year", True), ("This year", True), ("Ceiling, full year", True), ("Fits", False)]


def cost_row(name: str, c: dict[str, Any]) -> list[Any]:
    return [esc(name), c["full_year"]["seats"], usd(c["full_year"]["total_minor"]), usd(c["this_year"]["total_minor"]),
            usd(c["ceiling_minor"]), "Yes" if c["fits"] else '<span class="bad">No</span>']


class WorkforceSite:
    brand = "Workforce planner"
    home_path = "/workforce"

    def __init__(self, static: bool = False):
        self.static = static

    def url(self, page: str, scenario: str = "") -> str:
        if self.static:
            return "index.html" if page == "home" else f"{page}.html"
        return ("/workforce" if page == "home" else f"/workforce/{page}") + (f"?scenario={esc(scenario)}" if scenario else "")

    def page(self, title: str, body: str, *, current: str = "", who: Identity | None = None) -> str:
        links = "".join(f'<li><a href="{self.url(k)}"{" aria-current=page" if k == current else ""}>{v}</a></li>' for k, v in NAV)
        asset = "" if self.static else "/static/"
        end = ("This is a recorded example: it is read-only." if self.static
               else 'Runs on this computer only. People are simulated.')
        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{esc(title)} · {self.brand}</title>
<link rel="stylesheet" href="{asset}app.css">
<link rel="icon" href="data:,">
<script src="{asset}app.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="notice"><div class="wrap"><p>Fictional company, synthetic data. Seats are positions, not real people. No AI model is called, and people make every employment decision. {end}</p></div></div><div class="wrap"><div class="bar"><a class="brand" href="{self.url('home')}">{self.brand}</a><nav aria-label="Main"><ul>{links}</ul></nav>{self._persona(who)}</div></div></header>
<main id="main"><div class="wrap">
{body}
</div></main>
</body>
</html>
"""

    def _persona(self, who: Identity | None) -> str:
        if self.static:
            return ""
        opts = "".join(f'<option value="{i.user_id}"{" selected" if who and i.user_id == who.user_id else ""}>{esc(i.name)}</option>'
                       for i in identities().values() if i.tenant == config()["tenant"])
        return ('<form class="inline" method="post" action="/session"><input type="hidden" name="next" value="/workforce"><div><label for="persona">Viewing as</label>'
                f'<select id="persona" name="user_id">{opts}</select></div><button class="quiet">Switch</button></form>')

    def form(self, api: str, title: str, text: str, button: str, fields: str, here: str, done: str, quiet: bool = False,
             kind: str = "") -> str:
        """The script adds one action key per form, so a double click or a retry has one effect."""
        if self.static:
            return ""
        extra = f'data-kind="{kind}" data-goto="{self.url(here)}"' if kind else ""
        return (f'<form class="panel" data-api="/api/v1/stage25/{api}" {extra} data-done="{esc(done)}" '
                f'data-replayed="{esc(done)}"><h3>{esc(title)}</h3>{f"<p>{text}</p>" if text else ""}{fields}'
                f'<button type="submit"{" class=quiet" if quiet else ""}>{esc(button)}</button>'
                f'<p role="status" aria-live="polite"></p><p><a data-reload hidden href="{self.url(here)}">Show the updated page</a>'
                '</p></form>')

    @staticmethod
    def reason(ident: str, label: str = "Reason (stays on record; use roles, not names)", name: str = "reason") -> str:
        return (f'<label for="{ident}">{esc(label)}</label><textarea id="{ident}" name="{name}" rows="2" minlength="5" '
                'maxlength="500" required></textarea><p></p>')

    @staticmethod
    def select(ident: str, name: str, label: str, options: list[tuple[Any, str]], chosen: Any = None, scale: bool = False) -> str:
        opts = "".join(f'<option value="{esc(v)}"{" selected" if v == chosen else ""}>{esc(t)}</option>' for v, t in options)
        return (f'<div><label for="{ident}">{esc(label)}</label><select id="{ident}" name="{name}"'
                f'{" data-scale=1" if scale else ""}>{opts}</select></div>')

    def banner(self, r: dict[str, Any], stale: list[str], adopted: bool) -> str:
        if not adopted:
            return '<p class="verdict"><strong>No plan has been adopted yet.</strong> These figures are the starting proposal.</p>'
        if not r["active"]:
            links = " · ".join(f'<a href="{self.url(k, r["scenario_id"])}">{t}</a>' for k, t in NAV if k in ("team", "hiring", "quarters"))
            return (f'<p class="verdict"><strong>This is a what-if.</strong> The adopted plan has not changed. See this what-if on: {links}. '
                    f'<a href="{self.url("home")}">Back to the adopted plan</a>.</p>')
        if stale:
            return (f'<p class="verdict"><strong>This plan is out of date.</strong> {esc(sentence(stale))}. '
                    'It cannot be approved or exported until the Director adopts a new version.</p>')
        return ""

    # Pages ------------------------------------------------------------------------------------------------------

    def home(self, r: dict[str, Any], f: dict[str, Any], ds: list[dict[str, Any]], stale: list[str],
             who: Identity | None = None) -> str:
        freeze, taught, gone = f["freeze"], f["freeze_taught"], f["two_leave"]
        c, plan = r["costs"], r["plan"]
        spare = freeze["plan"]["quarters"][1]["skills"]["qa"]
        moved = [f'<li><strong>{esc(o["name"])}</strong> {"moves past FY2027" if o["quarter"] == LATER else "moves to " + quarter(o["quarter"])}</li>'
                 for o in freeze["plan"]["objectives"] if o["quarter"] != o["planned_quarter"]]
        need, idle = f["needed"]["costs"], unassigned(f["fund"]["plan"], 4)
        fewest = {row["change"]: row["fewest_seats"] for row in f["sensitivity"]["objectives"]}
        n, first = f["fund"]["costs"]["full_year"]["seats"], len(in_seat(roster(f["fund"]["inputs"]), 2))
        late = next(len(row["plans"]["39 seats"]["moved"]) for row in f["sensitivity"]["objectives"] if row["change"] == "Objectives take 20% more")
        most = f["fund"]["costs"]["most_seats"]
        waiting = sum(d["status"] == "proposed" for d in ds)
        state = f"{len(ds)} decisions, {waiting} waiting for their approver" if ds else "Nothing has been proposed yet"
        on_time = sum(o["quarter"] == o["planned_quarter"] for o in plan["objectives"])
        return self.page("How to protect delivery", f"""
{self.banner(r, stale, bool(ds))}
<h1>How do we protect delivery if hiring freezes, or two senior engineers leave?</h1>
<p class="lead">Fund up to {n} seats, and release the later waves only for named work. If hiring freezes at 12, keep every critical test, delay other work in a fixed order, and agree QA help in advance. Name a backup for every critical service now, before anybody leaves.</p>
<dl class="facts">
<div><dt>Full-year cost</dt><dd>{usd(c["full_year"]["total_minor"])}<small>{c["full_year"]["seats"]} seats · {PROJECTED}</small></dd></div>
<div><dt>This year's cost</dt><dd>{usd(c["this_year"]["total_minor"])}<small>part-year hires · {PROJECTED}</small></dd></div>
<div><dt>Full-year ceiling</dt><dd>{usd(c["ceiling_minor"])}<small>after the 5% reserve · {ASSUMPTION}</small></dd></div>
<div><dt>Work on time</dt><dd>{on_time} of {len(plan["objectives"])}<small>objectives · {PROJECTED}</small></dd></div>
</dl>
<h2>{n} is a limit, not a target</h2>
<p>The ceiling allows at most {most} seats. The eight objectives need only {need["full_year"]["seats"]} seats to finish on the same dates, and on 1 April the team has {first}. In the {n}-seat plan, {idle[0]} of {idle[1]} engineer-weeks in the fourth quarter have no work assigned. So each later wave needs named work before it is released. But this has little margin: if the work takes 10% longer, the same dates need {fewest["Objectives take 10% more"]} seats. If it takes 20% longer, {late} objectives are late even with {n}.</p>
<h2>What a hiring freeze changes</h2>
<p>With 12 seats, the three critical tests stay in their quarter. Commitments that move: {len(moved)}.</p>
<ul>{"".join(moved)}</ul>
<p><strong>The weak point is QA in the second quarter.</strong> The critical tests need {spare["protected_test_weeks"]:g} engineer-weeks and {spare["gross_weeks"] - spare["run_weeks"]:g} are free. If work takes {freeze["plan"]["standby_pct"]}% longer, the outside help they need is: {esc(help_needed(freeze["plan"]["standby"]))}. {MARGIN.format(freeze["plan"]["standby_pct"])} The plan asks for that help to be agreed before a freeze starts. Its price is not known.</p>
<p>If the person in one data seat chooses to learn backend work, and shows proficiency by the fourth quarter, wave 2 of the migration is done {when(taught["plan"], "OBJ-06")} instead of {when(freeze["plan"], "OBJ-06")}.</p>
<h2>What two departures change</h2>
<p>If the gateway owner and the identity owner leave on 31 March, two critical services have no owner that day. The <a href="{self.url("team")}">team page</a> shows owners and backups. With replacements starting on 1 July, wave 1 of the migration is done {when(gone["plan"], "OBJ-05")} and wave 2 {when(gone["plan"], "OBJ-06")}.</p>
<h2>Where the decisions stand</h2>
<p>{state}. <a href="{self.url("decisions")}">See the decisions</a>.</p>
<p class="small">Every seat, date, objective and price here is made up: {ASSUMPTION}. Everything calculated from them is {PROJECTED}.</p>""", current="home", who=who)

    def team(self, r: dict[str, Any], services: list[dict[str, Any]], matrix: list[dict[str, Any]], models: list[dict[str, Any]],
             health: list[dict[str, Any]], learning: list[dict[str, Any]], stale: list[str], adopted: bool,
             who: Identity | None = None) -> str:
        rows = [[esc(f'{s["service_id"]} {s["name"]}'), esc(s["owner"] or "Nobody"), esc(s["backup"] or "Nobody"), BACKUP[s["backup_state"]],
                 f'<span class="bad">{esc(sentence(s["problems"]))}</span>' if s["problems"] else "Covered"] for s in services]
        bad = sum(bool(s["problems"]) for s in services)
        note = (f'<p class="verdict"><strong>{bad} of {len(services)} critical services {"is" if bad == 1 else "are"} not covered.</strong> '
                'A plan cannot be adopted until each has an owner and a different backup.</p>') if bad else ""
        seats = config()["seats"]["records"]
        forms = ""
        if who and who.role == "operations":
            for s in services:
                opts = [(p["position_id"], f'{p["position_id"]}, {config()["skills"][p["skill"]]}, {p["level"]}') for p in seats if p["starts"] == 1]
                sid = s["service_id"]
                exercise = self.form(f"critical-services/{sid}/exercise", "Succession exercise passed",
                                     f'{esc(s["backup"])} ran the service without its owner.', "Record a pass",
                                     f'<input type="hidden" name="seat" value="{esc(s["backup"])}"><label class="check"><input type="checkbox" name="passed" required> I watched it, and it passed</label><p></p>',
                                     "team", "Saved. This backup is now ready.", True) if s["backup_state"] == "named" else ""
                forms += f'<details><summary>{esc(sid)} {esc(s["name"])}</summary><div class="two">' + self.form(
                    f"critical-services/{sid}/cover", "Name an owner and a backup", "The app checks the seats you pick. It does not suggest any.",
                    "Save", '<div class="fields">' + self.select(f"o-{sid}", "owner", "Owner", opts, s["owner"])
                    + self.select(f"b-{sid}", "backup", "Backup", opts, s["backup"]) + "</div>", "team",
                    "Saved. Evidence made from the old names is now out of date.") + exercise + "</div></details>"
            forms = f"<h3>Change the cover</h3>{forms}"
        units = [[f'{esc(m["name"])}, {m["seats"]} seats', m["units"], spread(m["smallest_unit"], m["largest_unit"]),
                  f'{m["services_with_a_backup_in_the_unit"]} of {m["services"]}', m["skills_that_rest_on_one_seat"],
                  m["divisions_with_their_own_engineers"], m["unit_leads_who_must_agree_a_shared_change"]] for m in models]
        partners = "".join(f"<li><strong>{esc(n)}:</strong> {esc(t)}</li>" for n, t in config()["partners"])
        return self.page("Team", f"""
{self.banner(r, stale, adopted)}
<h1>Who holds what</h1>
<p class="lead">Seats, skills and critical services. A seat is a position with an ID. There are no names, ratings or rankings here, and the app never recommends who to hire, move, promote or let go.</p>
<h2>Critical services</h2>{note}
{table("Critical services with owner and backup", [("Service", False), ("Owner", False), ("Backup", False), ("Backup state", False), ("Check", False)], rows, f"Seats and exercises: {ASSUMPTION}. Named is not ready: a backup is ready only after running the service without its owner.")}
{forms}
<h2>Skills by team</h2>
{table("Skills matrix by team", [("Team", False), ("Lead seat", False), ("Seats now", True), ("Senior or staff now", True), ("Seats at 39", True), ("Services they can hold", True), ("Acquired seats", True)], [[esc(m["team"]), m["lead_seat"], m["seats_now"], m["senior_or_staff_now"], m["seats_at_39"], m["services_they_can_hold"], m["acquired_seats"]] for m in matrix], f"Counts by team, never by person: {ASSUMPTION}. Each lead reports to the Director of AI Engineering (simulated).")}
<h3>Partner teams</h3><ul>{partners}</ul>
<h2>Three ways to organize the same seats</h2>
<p><strong>Start centralized, and move to hub-and-spoke as the team grows.</strong> With 12 seats, the other two models leave some skills resting on one seat with nobody to stand in. With 39, hub-and-spoke has none of those and every division has engineers of its own.</p>
{table("Organization models", [("Model", False), ("Units", True), ("Seats in a unit", True), ("Services backed up in the unit", True), ("Skills on one seat", True), ("Divisions with engineers", True), ("Leads who must agree", True)], units, f"Counted from an assumed placement of the seats ({PROJECTED}). The last column counts the unit leads who must agree a change to a shared service. Backups do not separate the models: all three can cover every service.")}
<h2>Team health</h2>
{table("Team health signals", [("Team", False), ("Service roles held", True), ("Seats now", True), ("Roles per seat", True), ("Services resting on one seat", True)], [[esc(h["team"]), h["service_roles_held"], h["seats_now"], f'{h["service_roles_per_seat"]:.2f}', h["services_that_rest_on_one_seat"]] for h in health], f"Two signals per team, no survey, and nothing about one person ({PROJECTED}).")}
<h2>Learning</h2>
{table("Learning programmes", [("Programme", False), ("Team", False), ("Enrolled", True), ("Completed", True), ("Proficiency shown", True)], [[esc(x["programme"]), esc(x["team"]), x["enrolled"], x["completed"], x["proficient"]] for x in learning], f"{ASSUMPTION}. Finishing a course adds no capacity. Showing the skill does.")}""", current="team", who=who)

    def hiring(self, r: dict[str, Any], f: dict[str, Any], t: dict[str, Any], stale: list[str], adopted: bool,
               who: Identity | None = None) -> str:
        c, x, inputs = r["costs"], r["inputs"], config()["inputs"]
        full, year = c["full_year"], c["this_year"]
        lines = [[n, usd(full[f"{k}_minor"]), usd(year[f"{k}_minor"])] for k, n in (("compensation", "Pay, benefits and overhead"),
                                                                                   ("training", "Training"), ("vendor", "Cloud and vendors"))]
        lines += [["Total", usd(full["total_minor"]), usd(year["total_minor"])], ["Ceiling, after the reserve", usd(c["ceiling_minor"]), "Does not apply"],
                  ["Left under the ceiling", f'<span class="{"good" if c["fits"] else "bad"}">{usd(full["left_minor"])}</span>', "Not spare money"]]
        plans = [cost_row(n, f[k]["costs"]) for k, n in (("fund", f'{f["fund"]["costs"]["full_year"]["seats"]} seats, in waves'), ("forty", "40 seats"), ("needed", "Only the seats the work needs"), ("freeze", "Freeze at 12"),
                                                         ("two_leave", "Two leave, replaced on 1 July"), ("two_leave_in_a_freeze", "Two leave in a freeze"))]
        seen = [[esc(k["change"]), k["seats"], usd(k["full_year_minor"]), usd(k["this_year_minor"]), usd(k["ceiling_minor"]), "Yes" if k["fits"] else "No"]
                for k in t["costs"]]
        given = [[esc(v["name"]), _value(v["unit"], x[k]), "From the brief" if v["source"] == "brief" else "Chosen for this stage", esc(v["why"]),
                  ASSUMPTION] for k, v in inputs.items()]
        return self.page("Hiring and cost", f"""
{self.banner(r, stale, adopted)}
<h1>How many seats, and when</h1>
<p class="lead">This plan costs {both(c)}. The most seats that fit is {c["most_seats"]}.</p>
{table("Cost by line", [("Line", False), ("Full year", True), ("This year", True)], lines, f"{PROJECTED}. The two columns answer different questions and are never added.", 3)}
<p><strong>Why the ceiling limits the full year.</strong> Hiring in waves makes this year cheaper. Every seat still has to be paid for next year. So money left this year is not room for one more seat.</p>
<h2>The plans side by side</h2>
{table("Plans side by side", COST_HEAD, plans, PROJECTED)}
<p>The 40th seat would cost {usd(f["forty"]["costs"]["full_year"]["total_minor"] - f["fund"]["costs"]["full_year"]["total_minor"])} a year. It changed an objective in {t["rows_where_seat_40_changes_an_objective"]} of the {t["rows"]} cases we tried. That follows from the made-up objectives, so it is not a general rule.</p>
<h2>If dates or prices change</h2>
{table("Cost sensitivity", [("What changes", False), *COST_HEAD[1:]], seen, f"{PROJECTED}. When vendors cost more, fewer seats fit.")}
{self._what_if_form({**x, **f["upstream"]})}{self._adopt_form(r, who)}{self._figure_form(who)}
<h2>What the plan assumes</h2>
{table("Planning inputs", [("Input", False), ("Value", True), ("Source", False), ("Why", False), ("Label", False)], given, "Every one of these is made up. Nothing comes from a real team.")}""", current="hiring", who=who)

    def _what_if_form(self, x: dict[str, int]) -> str:
        def number(k: str, label: str, scale: int, step: float) -> str:
            low, high = config()["inputs"][k]["range"]
            return (f'<div><label for="w-{k}">{label}</label><input id="w-{k}" name="{k}" type="number" min="{low / scale:g}" max="{high / scale:.0f}" '
                    f'step="{step}" value="{x[k] / scale:.10g}" data-scale="{scale}" required></div>')
        fields = '<div class="fields">' + number("positions_funded", "Funded seats", 1, 1) + number(
            "vendor_minor", "Cloud and vendors, $ a year", 100, 1) + number("weeks_x100", "Working weeks a seat, each quarter", 100, 0.5) + number(
            "effort_pct", "Effort of the objectives, %", 1, 1) + self.select("w-delay", "wave_delay", "Hiring waves", [
                (0, "As planned"), (1, "One quarter late"), (2, "Two quarters late")], x["wave_delay"]) + self.select(
            "w-freeze", "freeze_from", "Hiring freeze", [(0, "None"), (2, "From 1 April"), (3, "From 1 July"), (4, "From 1 October")], x["freeze_from"]) + self.select(
            "w-leave", "two_departures", "Two senior seats leave on 31 March", [(0, "No"), (1, "Yes")], x["two_departures"]) + self.select(
            "w-skill", "reskill", "One data seat trains for backend", [(0, "No"), (1, "Trained, proficiency not shown"), (2, "Trained, proficiency shown")], x["reskill"]) + "</div>"
        return self.form("scenarios", "Try a what-if", "The adopted plan does not change.", "Work it out", fields, "hiring", "", kind="scenario")

    def _adopt_form(self, r: dict[str, Any], who: Identity | None) -> str:
        if not who or who.role != "director":
            return ""
        p = r["plan"]
        need = p["cover_needed"] or p["standby"]
        ask = (f'<label class="check"><input type="checkbox" name="cover_agreed" required> Outside help is agreed for the critical tests: '
               f'{esc("; ".join(f"{k}, {names(v)} weeks" for k, v in need.items()))}</label><p></p>') if need else ""
        return self.form(f"plans/{r['scenario_id']}/adopt", "Adopt this plan", "This proposes it. Each decision still waits for its approver, and "
                         "evidence from the plan before it stops being current.", "Adopt", ask, "home", "Adopted. Four decisions now wait for their approvers.", r["active"])

    def _figure_form(self, who: Identity | None) -> str:
        if not who or who.role != "cfo":
            return ""
        return self.form("figures", "Record a new funding limit or vendor cost", "The adopted plan stays, but its evidence stops being current.", "Record",
                         '<div class="fields">' + self.select("f-name", "name", "Figure", [("vendor_minor", "Cloud and vendors"), ("allocation_minor", "Annual allocation")])
                         + '<div><label for="f-value">Amount, $ a year</label><input id="f-value" name="value" type="number" min="1" step="1" data-scale="100" required></div></div>'
                         + self.reason("f-source", "Where it comes from", "source"), "hiring", "Recorded. The plan now needs a new version.")

    def quarters(self, r: dict[str, Any], t: dict[str, Any], stale: list[str], adopted: bool, who: Identity | None = None) -> str:
        p, label = r["plan"], config()["skills"]
        work = [[esc(f'{o["objective_id"]} {o["name"]}') + (" <strong>(critical test)</strong>" if o["protected"] else ""), quarter(o["planned_quarter"]),
                 quarter(o["quarter"]), STATUS[o["status"]] + (f': {names(o["cover_needed"])} weeks' if o["cover_needed"] else ""), esc(o["owner_seat"]),
                 esc(". ".join(s for s in (o["reason"], o["restart_condition"]) if s) or o["quality_measure"])] for o in p["objectives"]]
        weeks = ""
        for q in p["quarters"]:
            rows = [[label[s], *(f"{v[k]:g}" for k in ("gross_weeks", "run_weeks", "protected_test_weeks", "committed_weeks", "free_weeks"))] for s, v in q["skills"].items()]
            weeks += f'<h3>Quarter {q["quarter"]}, from {QUARTER_START[q["quarter"]]}</h3>' + table(
                f"Capacity in quarter {q['quarter']}", [("Skill", False), ("All weeks", True), ("Run services", True), ("Critical tests", True), ("Other work", True), ("Free", True)], rows)
        help_ = (f'<p class="verdict"><strong>Agree outside help in advance.</strong> If work takes {p["standby_pct"]}% longer, critical tests run short: '
                 f'{esc("; ".join(f"{k} needs {names(v)} weeks" for k, v in p["standby"].items()))}. {MARGIN.format(p["standby_pct"])} The price of help is not known.</p>') if p["standby"] else ""

        def cell(v: dict[str, Any]) -> str:
            moved = ", ".join(f"{k[-2:]} {'later' if q == LATER else f'to Q{q}'}" for k, q in v["moved"].items()) or "None move"
            need: dict[str, float] = {}
            for c in v["cover_needed"].values():
                for s, w in c.items():
                    need[s] = round(need.get(s, 0) + w, 2)
            return moved + (f'. <strong>Help: {names(need)}</strong>' if need else "")
        plans = list(t["objectives"][0]["plans"])
        sens = [[esc(row["change"]), *(cell(row["plans"][k]) for k in plans), row["fewest_seats"]] for row in t["objectives"]]
        return self.page("Quarterly plan", f"""
{self.banner(r, stale, adopted)}
<h1>What gets done, and when</h1>
<p class="lead">Each quarter, people first keep the critical services running, then do the critical tests, then take other work in a fixed order. A critical test never moves.</p>
{help_}
<h2>Objectives</h2>
{table("Objectives", [("Objective", False), ("Planned", False), ("Now", False), ("Status", False), ("Owner seat", False), ("Reason, or how we know it is done", False)], work, f"The objectives are {ASSUMPTION}. The dates worked out from them are {PROJECTED}.")}
<h2>Engineer-weeks by skill</h2>
<p>One seat gives {r["inputs"]["weeks_x100"] / 100:g} weeks a quarter, after leave, training and meetings.</p>
{weeks}
<h2>How sure is this?</h2>
<p>One input changes at a time. The numbers are objectives: 05 is OBJ-05. "Help" is outside engineer-weeks that a critical test needs. In a freeze, small changes are enough to leave QA short. "Fewest seats" is the smallest team that does as well as the full plan in that case. In some cases the full plan is late too.</p>
{table("Sensitivity of the objectives", [("What changes", False), *(("Full plan" if k == "39 seats" else k, False) for k in plans), ("Fewest seats", True)], sens, f"{PROJECTED}. Compared with the adopted money and dates, not with a what-if.")}""", current="quarters", who=who)

    def acquisition(self, a: dict[str, Any], ours: dict[str, Any], who: Identity | None = None) -> str:
        w, cost, one = a["with_our_plan"], a["cost"], a["integration"]
        limit = usd(a["ceiling_minor"])
        levels = ("low", "mid", "high")
        plain = [[f'{a["engineers"]} engineers', usd(cost["full_year_minor"]), usd(cost["this_year_minor"]), limit],
                 ["With our own plan", usd(w["full_year_minor"]), usd(w["this_year_minor"]), limit],
                 *([f"With integration at the {k} figure", "One-time cost, not in a full year", usd(w["this_year_with_integration_minor"][k]), limit] for k in levels)]
        parts = [["Two sets of tools", *(f'{usd(one[k]["tools_minor"])}<br><small>{one[k]["tool_months"]} month{"s" if one[k]["tool_months"] > 1 else ""}</small>' for k in levels)],
                 ["Retention offers", *(f'{usd(one[k]["retention_minor"])}<br><small>{one[k]["retention_seats"]} seats at {one[k]["retention_pay_pct"]}%</small>' for k in levels)],
                 ["Outside advice", *(usd(one[k]["advice_minor"]) for k in levels)], ["Total", *(usd(one[k]["total_minor"]) for k in levels)]]
        days = "".join(f"<h3>{d}, {next(m['date'] for m in a['milestones'] if m['by'] == d)}</h3>" + table(
            f"Plan for {d}", [("Area", False), ("What happens", False), ("Owner", False), ("Done when", False)],
            [[esc(m["workstream"]), esc(m["action"]), esc(m["owner"]), esc(m["exit_check"])] for m in a["milestones"] if m["by"] == d])
            for d in ("Day 1", "Day 30", "Day 60", "Day 100"))
        return self.page("Acquisition", f"""
<h1>Bringing in {a["engineers"]} engineers</h1>
<p class="lead">They do not fit the current budget, in a full year or this year. They need a budget line and a decision of their own. The first 100 days keep services running before anything else changes.</p>
<h2>What it costs</h2>
{table("Cost of the acquisition", [("What", False), ("Full year", True), ("This year, from 1 July", True), ("Ceiling, full year", True)], plain, f"{PROJECTED}. Our own plan is {ours['full_year']['seats']} seats.")}
<h2>One-time integration cost</h2>
{table("Integration cost range", [("Part", False), ("Low", True), ("Mid", True), ("High", True)], parts, f"Built from assumed ranges: {ASSUMPTION}. They are not probabilities. Nothing supports the advice figures: ask for quotes first.", 3)}
<ul><li><strong>Training is counted once.</strong> {usd(cost["training_included_minor"])} is already in both costs above.</li>
<li><strong>Knowledge transfer takes {a["knowledge_transfer"]["engineer_weeks"]} engineer-weeks,</strong> worth {usd(a["knowledge_transfer"]["worth_minor"])}. That is time, not cash, and is in no total.</li>
<li><strong>Who gets a retention offer is for people to decide.</strong> The app holds totals only.</li>
<li><strong>Not included:</strong> the purchase price, and the team's own tools after the overlap.</li></ul>
<h2>The first 100 days</h2>
<p>The team runs {a["services"]} critical services. {a["services_without_documents"]} has no written instructions, so that runbook comes first.</p>
{days}""", current="acquisition", who=who)

    def decisions(self, ds: list[dict[str, Any]], rights: dict[str, dict[str, Any]], on: str, stale: list[str], who: Identity | None = None) -> str:
        if not ds:
            return self.page("Decisions", '<h1>Decisions</h1><p>Nothing has been proposed yet. The Director adopts a plan first, on the '
                             f'<a href="{self.url("hiring")}">hiring page</a>.</p>', current="decisions", who=who)
        cards = "".join(self._decision(d, who) for d in ds)
        rows = [[esc(k), *(esc(v["names"][r]) for r, _ in RIGHTS), esc(v["valid_from"][:10]), esc((v["valid_until"] or "No end yet")[:10])] if v else
                [esc(k), "Nobody", "Nobody", "Nobody", "Nobody", "", ""] for k, v in rights.items()]
        ask = "" if self.static else (f'<form class="inline" method="get" action="{self.url("decisions")}#rights"><div><label for="on">On this day</label>'
                                      f'<input id="on" name="on" type="date" value="{esc(on)}" required></div><button class="quiet">Show</button></form>')
        why = (f'<p class="verdict"><strong>Every decision needs review.</strong> {esc(sentence(stale))}.</p>') if stale else ""
        return self.page("Decisions", f"""
<h1>Decisions, and who may make them</h1>
<p class="lead">The Director proposes. Somebody else approves, and a third role hears appeals. All of them are simulated.</p>{why}
{cards}
<h2 id="rights">Who could change a decision</h2>{ask}
{table("Decision rights", [("Decision", False), *((t, False) for _, t in RIGHTS), ("From", False), ("Until", False)], rows, f"Rights in force on {esc(on)}, rebuilt from the records. Old entries are never edited.")}""", current="decisions", who=who)

    def _decision(self, d: dict[str, Any], who: Identity | None) -> str:
        did = d["decision_id"]
        alts = [[esc(a["name"]), "Chosen" if a["chosen"] else "Not chosen", esc(a["reason"])] for a in d["alternatives"]]
        conditions = "".join(f"<li>{esc(c)}</li>" for c in d.get("conditions", []))
        state = DECISION[d["status"]]
        if d["needs_review"]:
            state = f'<span class="bad">Needs review</span> (was: {state.lower()})'
        said = "".join(f"<dt>{t}</dt><dd>{esc(d[k])}</dd>" for k, t in (("decision_reason", "Reason given"), ("appeal_reason", "Appeal"), ("appeal_answer", "Answer to the appeal")) if d.get(k))
        act = ""
        if who and not self.static:
            if d["status"] == "proposed" and who.user_id == d["rights"]["approver"] and not d["needs_review"]:
                act = '<div class="two">' + "".join(self.form(f"decisions/{did}/{v}", t, "", t, self.reason(f"{v}-{did}"), "decisions", done, v == "decline")
                                                    for v, t, done in (("approve", "Approve", "Approved."), ("decline", "Decline", "Declined."))) + "</div>"
            elif d["status"] == "proposed":
                act = f'<p>Waiting for: <strong>{esc(d["rights"]["names"]["approver"])}</strong>.</p>'
            elif d["status"] in ("approved", "declined"):
                act = "<details><summary>Appeal this decision</summary>" + self.form(f"decisions/{did}/appeal", "Appeal", f'Goes to the {esc(d["rights"]["names"]["appeal_owner"])}, who took no part.', "Send the appeal", self.reason(f"appeal-{did}"), "decisions", "Sent.", True) + "</details>"
            elif d["status"] == "appealed" and who.user_id == d["rights"]["appeal_owner"]:
                act = self.form(f"decisions/{did}/hear", "Hear the appeal", "", "Save", '<div class="fields">' + self.select(f"out-{did}", "outcome", "Outcome", [("upheld", "The decision stands"), ("sent_back", "Send it back")]) + "</div>" + self.reason(f"hear-{did}"), "decisions", "Saved.")
        return f"""<section class="panel" aria-labelledby="{did}"><h2 id="{did}">{esc(d["question"])}</h2>
<dl class="pairs"><dt>Recommended</dt><dd><strong>{esc(d["recommendation"])}</strong></dd><dt>Status</dt><dd>{state}</dd><dt>Why</dt><dd>{esc(d["rationale"])}</dd>
<dt>Who disagreed</dt><dd>{esc(d["dissent"])}</dd>{said}<dt>Stop or change if</dt><dd>{esc(d["rollback_trigger"])}</dd><dt>Next review</dt><dd>{esc(d["review_date"])}</dd>
<dt>Record</dt><dd>{did}, version {d["version"]}. Evidence: {esc(", ".join(d["evidence_ids"]))}</dd></dl>
{f"<h3>Conditions</h3><ul>{conditions}</ul>" if conditions else ""}
<details><summary>Options considered</summary>{table(f"Options for {did}", [("Option", False), ("Decision", False), ("Why", False)], alts)}</details>{act}</section>"""

    def error(self, code: int, message: str, who: Identity | None = None, path: str = "") -> str:
        title = {401: "Choose who you are viewing as", 403: "You cannot open this", 404: "We could not find that"}.get(code, "That did not work")
        return self.page(title, f'<h1>{title}</h1><p>{esc(message[:1].upper() + message[1:])}.</p><p><a href="{self.url("home")}">Go to the summary</a>{", or choose a role in Enterprise Technology at the top" if code in (401, 403) else ""}.</p>', who=who)


def _value(unit: str, v: int) -> str:
    if unit.startswith("cents"):
        return usd(v)
    if unit.startswith("hundredths"):
        return f"{v / 100:g} weeks"
    if unit == "basis points":
        return f"{v / 100:g}%"
    if unit.startswith("percent"):
        return f"{v}%"
    return {"seats": f"{v} seats", "quarters": f"{v} quarters"}.get(unit, "None" if v == 0 else "Yes" if v == 1 else str(v))
