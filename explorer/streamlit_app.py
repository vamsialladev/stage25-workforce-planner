"""Workforce Planner Results Explorer: the saved results of Stage 25, read-only.

It reads committed files in `reports/stage-25/` and `exports/stage-25/`. It calls no AI model, needs no key and saves
nothing. Run it:

    python -m pip install -r explorer/requirements.txt
    python -m streamlit run explorer/streamlit_app.py

Fictional company, synthetic data.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from explorer import figures as fx  # noqa: E402

CASE_STUDY = "https://vamsialla.com/projects/organization-workforce.html"
CODE = "https://github.com/vamsialladev/stage25-workforce-planner"
COLOURS = {"PASS": "green", "FAIL": "red", "HOLD": "orange"}
PLANS = {
    "forty": "40 seats",
    "fund": "39 seats, in waves",
    "freeze": "Freeze at 12",
    "two_leave": "Two leave, replaced on 1 July",
    "two_leave_in_a_freeze": "Two leave in a freeze",
}
STATES = {"ready": "Ready: passed the exercise", "named": "Named, not tested", "missing": "Nobody"}


def md(text: str) -> str:
    """Streamlit reads a pair of dollar signs as a formula, so every one is escaped."""
    return text.replace("$", r"\$")


def report(name: str) -> Any:
    return fx.data(f"reports/stage-25/{name}.json")


def source(f: fx.Figure, key: str) -> None:
    with st.popover("Source", key=f"src-{key}-{f.id}"):
        st.markdown(md(f"**{f.label}:** {fx.value(f)}  \n{fx.basis(f)}"))
        st.code("\n".join(f"{x} = {fx.stored(f.file, x)}" for x in f.fields), language=None, wrap_lines=True)
        st.caption(f"{f.file}. Money is stored in cents.")


def rows(figures: list[fx.Figure], group: str) -> None:
    for f in (x for x in figures if x.group == group):
        name, value, result, button = st.columns([5, 2.6, 1.2, 1.4], vertical_alignment="center")
        name.markdown(md(f.label + (f"  \n:gray[{f.note}]" if f.note else "")))
        value.markdown(md(f"**{fx.value(f)}**"))
        result.markdown(f":{COLOURS[f.result]}-badge[{f.result}]" if f.result else "")
        with button:
            source(f, group)


def quarter(q: Any) -> str:
    return f"Q{q}" if isinstance(q, int) else str(q)


def decision_tab(figures: list[fx.Figure]) -> None:
    d, *others = fx.records("decisions")
    st.warning(md(f"**{d['recommendation']}** {d['rationale']}"))
    main = [f for f in figures if f.group == "decision"]
    for column, f in zip(st.columns(len(main)), main, strict=True):
        with column:
            st.metric(f.label, md(fx.value(f)), help=md(f.note) or None)
            source(f, "top")
    st.subheader("What was considered")
    st.table(
        [
            {"Option": md(a["name"]), "Decision": "Recommended" if a["chosen"] else "Not recommended", "Why": md(a["reason"])}
            for a in d["alternatives"]
        ]
    )
    st.markdown(md(f"**Who disagreed**  \n{d['dissent']}"))
    for x in others:
        with st.expander(md(f"{x['question']} ({x['status']})")):
            st.markdown(md(f"**{x['recommendation']}** {x['rationale']}"))
            st.markdown(md(f"**Who disagreed:** {x['dissent']}"))
    st.caption("Every role here is simulated. Dates follow the project's simulated calendar, in 2027.")


def cost_tab(figures: list[fx.Figure]) -> None:
    rows(figures, "cost")
    b = report("budget")["plans"]
    st.subheader("Two costs, one ceiling")
    st.table(
        [
            {
                "Plan": name,
                "Full year": md(fx.money(b[k]["full_year"]["total_minor"])),
                "This year": md(fx.money(b[k]["this_year"]["total_minor"])),
                "Full-year ceiling": md(fx.money(b[k]["ceiling_minor"])),
                "Fits": "Yes" if b[k]["fits"] else "No",
            }
            for k, name in PLANS.items()
        ]
    )
    st.subheader("If one thing changes")
    st.table(
        [
            {
                "Change": x["change"],
                "Fewest seats that do as well as 39": str(x["fewest_seats"]),
                "Objectives that move with 39 seats": str(len(x["plans"]["39 seats"]["moved"])),
            }
            for x in report("sensitivity")["objectives"]
        ]
    )
    st.caption("One input changes at a time. Synthetic · projected.")


def freeze_tab(figures: list[fx.Figure]) -> None:
    st.markdown("A critical test never moves. Other work moves in a fixed order, and says when it can restart.")
    rows(figures, "freeze")
    plans = report("quarterly_plan")["plans"]
    keys = [k for k in PLANS if k in plans]
    pick = st.selectbox("Plan", keys, index=keys.index("freeze"), format_func=PLANS.get, key="plan")
    st.table(
        [
            {
                "Objective": f"{o['objective_id']} {o['name']}" + (" (critical test)" if o["protected"] else ""),
                "Planned": quarter(o["planned_quarter"]),
                "Now": quarter(o["quarter"]),
                "Reason": o["reason"] or "",
                "Restart": o["restart_condition"] or "",
            }
            for o in plans[pick]["objectives"]
        ]
    )
    st.subheader("Critical services")
    st.table(
        [
            {"Service": s["name"], "Owner seat": s["owner"], "Backup seat": s["backup"], "Backup": STATES[s["backup_state"]]}
            for s in report("critical_services")["services"]
        ]
    )
    st.caption("Seats are positions with an ID. There are no names, ratings or rankings.")


def acquisition_tab(figures: list[fx.Figure]) -> None:
    rows(figures, "acquisition")
    st.caption("Every figure is synthetic · projected from assumed inputs.")


def evidence_tab(figures: list[fx.Figure]) -> None:
    text = st.text_input("Search the figures", key="search")
    shown = fx.search(figures, text, [])
    st.caption(f"Showing {len(shown)} of {len(figures)} figures.")
    st.dataframe(
        [{"Figure": f.label, "Value": fx.value(f), "Basis": fx.basis(f), "File": f.file} for f in shown],
        hide_index=True,
        width="stretch",
    )
    st.subheader("The evidence register")
    st.dataframe(
        [
            {"ID": e["evidence_id"], "Method": e["method"], "Status": e["status"], "Limits": e["limitations"], "File": e["artifact"]}
            for e in fx.records("evidence")
        ],
        hide_index=True,
        width="stretch",
    )
    m = fx.data(f"{fx.EXPORTS}/manifest.json")
    st.caption(f"Made by revision `{m['code_revision'][:7]}` of the private working repository.")


def main() -> None:
    st.set_page_config(page_title="Workforce Planner Results Explorer", page_icon="🗂️", layout="wide")
    st.title("Workforce Planner Results Explorer")
    st.markdown(
        "How do you protect delivery when hiring freezes or two senior engineers leave? These are the **saved "
        "results**. Nothing runs here, and every headline figure has a **Source** button."
    )
    st.info(
        "**Fictional company, synthetic data. No AI model is called.** Seats are positions, not people. Every role is "
        "simulated, and this is not evidence that Vamsi managed an organization."
    )
    figures = fx.load()
    tabs = st.tabs([*fx.GROUPS.values(), "Evidence"])
    for tab, show in zip(tabs, (decision_tab, cost_tab, freeze_tab, acquisition_tab, evidence_tab), strict=True):
        with tab:
            show(figures)
    st.divider()
    st.caption(f"[Case study]({CASE_STUDY}) · [Code]({CODE}) · Read-only: no model, no key, no sign-in. Built by Vamsi Alla.")


main()
