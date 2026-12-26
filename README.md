# Workforce planner: what to protect when hiring freezes

> Published copy of a private working repository: Stage 25 only. The history of the working repository is not included.

How do you protect delivery when hiring freezes or two senior engineers leave? This repository works out an answer: **fund up to 39 seats, release hiring waves only for named work, keep every critical test, and name a backup for every critical service now.**

Meridian Global Group is fictional. Its people, prices, dates and objectives are synthetic. Nothing here is employment history, and it is not evidence that Vamsi managed an organization.

**No AI model is called anywhere in this repository.** The rules are ordinary code, and [this is why](docs/stages/25/ARCHITECTURE.md#why-no-ai-model).

**Demo video:** [watch it on the case study page](https://vamsialla.com/projects/organization-workforce.html#demo) (AI-narrated, 2:56, with captions and a transcript). To click through the steps yourself, use the [offline walkthrough](docs/stages/25/WALKTHROUGH.md).

**Live app:** not hosted. The planner is a local demo, and two commands start it, with nothing to install. See [Run locally](#run-locally). The read-only [Results Explorer is live](https://stage25-workforce-planner-explorer.streamlit.app/) (free hosting: may take about 30 seconds to wake). Its code is in [`explorer/`](explorer/).

**Case study:** [vamsialla.com/projects/organization-workforce.html](https://vamsialla.com/projects/organization-workforce.html)

![Summary page: fund up to 39 seats, with the full-year cost, this year's cost and the ceiling side by side.](docs/stages/25/screenshots/summary.png)

## At a glance

| | |
|---|---|
| Recommendation | Fund up to 39 seats in waves. Release each later wave only for named work |
| 40 against 39 seats | 40 cost $9,560,000 in a full year and $6,852,500 this year. 39 cost $9,366,000 and $6,801,000. The full-year ceiling is $9,500,000 (synthetic · projected) |
| What the work needs | 20 seats, on assumed objectives. 24 if work takes 10% longer (synthetic · projected) |
| Freeze at 12 | Three critical tests stay on time and four objectives move. QA has no slack, so help must be agreed before a freeze plan can be adopted (synthetic · projected) |
| People | Positions only. No names, no rankings and no automated employment decisions |
| Built with | Python standard library, SQLite, plain HTML. No runtime dependencies |
| AI used | none |
| Outside cost | $0 |
| Tests | 375: 184 unit, 161 integration, 16 contract, 7 browser with accessibility checks, and 7 for the Results Explorer |
| CI | eight jobs on every push: lint, tests and audit on Python 3.11 and 3.12, browser, Results Explorer, container, rebuild of the saved results, links, secret scan |
| Status | built and tested on one computer. No independent person has reviewed it. All rights reserved: you may read and fork it on GitHub. See [`LICENSE`](LICENSE) |

Built AI-assisted: an AI coding assistant (Claude Code) wrote much of the code, tests and documents from my brief. The [decisions](docs/DECISIONS.md) say which ones I have reviewed.

## Problem

A fictional team of 12 wants to be 40. It keeps five critical services running and has eight objectives for the year.

- **Hiring plans often show one cost.** 40 seats fit this year's money and break the ceiling the year after (synthetic · projected).
- **Critical services can depend on one person.** One of the five here started with no backup (synthetic data).
- **A freeze makes people choose in a hurry.** Without an agreed order, tests are easy to cut.

## What it does

1. **Works out two costs**, a full year and this year, and never shows the ceiling without both.
2. **Plans by skill and quarter.** Services come first, then critical tests, then other work in a fixed order.
3. **Checks owners and backups** for five critical services. It never suggests a name.
4. **Answers what-ifs** without touching the adopted plan.
5. **Stops old evidence** from supporting an approval or an export.
6. **Separates the roles.** Whoever proposes cannot approve, and a third role hears appeals. Rights have dates.

![Quarterly plan in a freeze: three critical tests stay in their quarter and four objectives move.](docs/stages/25/screenshots/freeze.png)

The screenshots come from the working repository, where the notice at the top also links to two other projects.

Start with the [one-page memo](docs/stages/25/DECISION_MEMO.md). Then read the [forecast](docs/stages/25/WORKFORCE_FORECAST.md),
[quarterly plan](docs/stages/25/QUARTERLY_PLAN.md) and [handbook](docs/stages/25/HANDBOOK.md).

## Architecture

One Python process and one SQLite file. Plans, rights and events are added and never edited.

```mermaid
flowchart LR
  I["Funding limit, vendor cost, assumptions"] --> C["Cost, capacity and cover rules"]
  C --> D["Director adopts a plan"]
  D -->|four proposals| A["Somebody else approves"]
  A -->|appeal| H["A third role hears it"]
  I -->|a figure changes| S["Old evidence ends: no approval, no export"]
  D --> E["Export with checksums"]
```

This is one stage of a larger portfolio, and "stage 25" in file names means this planner. The funding limit (stage 21) and vendor cost (stage 27) come from stages
that do not exist yet, so labelled stand-in files are used. Small test readers stand in for stages 26 and 30, which will read the export.

More: [diagrams and rules](docs/stages/25/ARCHITECTURE.md), [API contract](docs/stages/25/API_CONTRACT.md), [decisions and reasons](docs/DECISIONS.md), [security](SECURITY.md).

## Results

Every figure comes from a file in [`reports/stage-25/`](reports/stage-25/), and is synthetic · projected. "Projected" means calculated from assumptions.

| Plan ([`budget.json`](reports/stage-25/budget.json)) | Full year | This year | Full-year ceiling |
|---|---|---|---|
| 40 seats | $9,560,000 | $6,852,500 | $9,500,000: over by $60,000 |
| 39 seats | $9,366,000 | $6,801,000 | $9,500,000: under by $134,000 |
| Freeze at 12 | $4,128,000 | $4,128,000 | $9,500,000: under by $5,372,000 |

- **Acceptance:** 9 of 9 checks ([`acceptance.json`](reports/stage-25/acceptance.json)). **Scenarios 13, 14 and 15:** all as expected
  ([`scenarios_observed.json`](reports/stage-25/scenarios_observed.json)).
- **Spare capacity:** in the fourth quarter of the 39-seat plan, 259 of 345 engineer-weeks have no listed work
  ([`quarterly_plan.json`](reports/stage-25/quarterly_plan.json)). That is why later waves wait for named work.
- **Freeze:** migration wave 1 moves to the third quarter, and three objectives leave the year (the same file). If work takes 20% longer, one critical test
  is 2.4 QA weeks short ([`quarterly_plan.json`](reports/stage-25/quarterly_plan.json)). That 20% margin is unverified (assumption).
- **Sixty acquired engineers** need their own budget: $11,640,000 in a full year and $5,940,000 this year, plus $414,000 to $2,334,000 once
  ([`acquisition.json`](reports/stage-25/acquisition.json)).

**Not measured yet:** speed, the price of outside help, and whether a real team could use the plan.

## Design at scale

This section is a plan. The code runs on one computer.

**Model choice.** No language model is used. The rules are arithmetic, order and yes-or-no checks, they must give the same answer each time, and decisions about people stay
with people. So there is no cost per 1,000 model requests to report. A model could later explain a plan in plain words. The default would be Claude Haiku 5.5, and the
cost, cover and approval rules would stay in code.

**Personal data and separate tenants.** Seats have no names. Every request checks the division. Email addresses and phone-like numbers are removed from reasons before
storage. A real HR feed would need its own access rules and a legal review first. At scale, each company would get its own encrypted store and keys, and real sign-in
would replace the demo personas.

**From 10,000 to 1 million users.** A workforce plan has few users and few writes, so one SQLite file is enough here. None of this is tested:

| Users | What changes |
|---|---|
| 10,000 | PostgreSQL and several app servers. The database would hold the locks that one process holds now |
| 100,000 | data split by company, what-ifs worked out in a queue, reports on a read copy |
| 1 million | regional stores and archived event logs |

**Monitoring and catching wrong answers.** There is no model to hallucinate. The risk is a wrong input. So the app names every input as an assumption, shows what happens when each
one changes, and marks the plan as out of date when a figure moves. Nothing alerts anyone today. [Operations](docs/stages/25/OPERATIONS.md) lists what to watch.

**When it breaks.** A missing or damaged input falls back to a labelled file. A crash during adoption leaves the old plan. A repeated request acts once. Each of these has a test.

## Run locally

You need Python 3.11 or newer. The demo works offline and needs no install. From this folder:

```
python -m meridian demo         rebuild everything from the fixed seed
python -m meridian serve        open http://localhost:8023/workforce
```

The [walkthrough](docs/stages/25/WALKTHROUGH.md) takes about ten minutes. To run the tests as well, set up the tools:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS or Linux)
python -m pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `python -m meridian test` | runs the tests |
| `python -m meridian scenarios` | runs scenarios 13 senior departure, 14 hiring freeze, 15 training failure |
| `python -m meridian export` | writes the read-only snapshot to `dist/snapshot-25`, after a scan for private text |
| `python -m meridian reset` | deletes the synthetic database, and refuses any other file |

The browser tests also need:

```
python -m pip install -e ".[browser]"
python -m playwright install chromium
npm install --prefix . --no-save axe-core@4.14.1
```

Keep `--prefix .`: without it, npm may change packages in a parent folder.

To open the Results Explorer on your computer, in its own environment so the app stays free of dependencies:

```
python -m pip install -r explorer/requirements.txt
python -m streamlit run explorer/streamlit_app.py
```

It reads the saved files in `reports/stage-25/` and `exports/stage-25/`. It calls no model and saves nothing. A test fails if a figure on it differs from the saved report.

With Docker, `docker build -t workforce-planner .` and `docker run --rm workforce-planner` rebuild the results. The container does not serve the app.

## Limitations

- Every seat, price, date and objective is made up. The "20 seats" result depends on eight made-up objectives.
- The order in which skills are hired is fixed. Another order could change the fewest-seats figures.
- Recruiting fees, raises and severance are left out, so real costs would be higher. QA help and outside advice have no prices behind them.
- Team leads count at full capacity. In real teams they do not.
- Personas are not sign-in. Do not put this on a network.
- It was tested in Chromium only. No screen-reader user has tested the pages.
- One person played every role, and nobody independent has reviewed the work.
- You can read this code, but it has no open-source licence ([`LICENSE`](LICENSE)). Please ask before reusing any of it.

Other work in this portfolio: [vamsialla.com/projects.html](https://vamsialla.com/projects.html).
