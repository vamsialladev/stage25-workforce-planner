# Architecture

Meridian Global Group is fictional and the data is synthetic. One Python process, one SQLite file, no outside service and no AI model. The planner has seven tables of its own, on top of a small core for scenarios, evidence, decisions and a ledger.

## Context

```mermaid
flowchart LR
  s21["Stage 21 funding limits<br/>(fixture until built)"] --> inputs
  s27["Stage 27 vendor costs<br/>(fixture until built)"] --> inputs
  group["Group scenario<br/>39 funded seats"] --> inputs
  director["Director"] -->|what-if, adopt| app
  ops["Operations lead"] -->|owners, backups, exercises| app
  approver["CFO or CTO"] -->|approve or decline| app
  hr["HR partner or CTO"] -->|hears appeals| app
  subgraph app["Workforce planner, on this computer only"]
    inputs["Checked inputs"] --> planner["Cost, capacity and cover rules"]
    planner --> gate["Decision gate:<br/>rights, separation, fresh evidence"]
  end
  app --> db[("SQLite file<br/>append-only plans, rights, events")]
  app --> out["exports/stage-25<br/>with checksums"]
  out -.-> later["Stages 26 and 30<br/>(stand-in readers)"]
```

## A freeze, from question to approval

```mermaid
sequenceDiagram
  participant D as Director
  participant S as Server
  participant L as Database
  participant A as CTO
  D->>S: What if hiring freezes at 12?
  S->>L: Store a variant. The baseline stays
  S-->>D: Work kept, work moved, QA help to agree
  D->>S: Adopt it
  alt no outside help agreed, or a service without cover
    S-->>D: 409, with the reason
  else everything in place
    S->>L: New plan and evidence. Old evidence stops being current
    S-->>D: Four decisions wait for approval
  end
  A->>S: Approve
  alt the approver proposed it, or the evidence is out of date
    S-->>A: 403 or 409, with the reason
  else
    S->>L: Approved, with the rights in force today
  end
```

## Two senior seats leave

```mermaid
sequenceDiagram
  participant O as Operations lead
  participant D as Director
  participant S as Server
  participant L as Database
  D->>S: What if POS-01 and POS-09 leave on 31 March?
  S-->>D: The gateway and identity services have no owner
  O->>S: New owners and different backups
  S->>S: Check skill, load, and that the seat is filled all year
  alt a name breaks a rule
    S-->>O: 409, names the service and the rule
  else
    S->>L: Cover saved as named, not ready
    Note over S,L: The adopted plan now needs a new version
  end
  D->>S: Adopt the plan with departures
  O->>S: Backup passed the succession exercise
  S->>L: Ready
```

## Rules that hold the design together

| Rule | Where |
|---|---|
| Money is whole cents. Capacity is whole hundredths of a week | `s25_budget.py`, `s25_capacity.py` |
| Services first, then critical tests, then other work in order | `s25_capacity.py` |
| A critical test never moves. A shortage becomes help to arrange | `s25_capacity.py` |
| The app checks names. It never suggests one | `s25_cover.py` |
| A what-if changes nothing. Adopting makes a new version | `s25_plan.py` |
| Every check runs in the same transaction as the write it protects | `s25_plan.py` |
| Whoever proposed a decision never decides it, even if they get the right later | `s25_plan.py` |
| A plan cannot change the reserve, the cost of a seat, training or the safety margin | `s25_plan.py` |
| Rights have dates, and old entries cannot be edited | `s25_rights.py`, database triggers |
| Evidence made from old inputs is kept but cannot support a decision | `s25_plan.py` |
| The plan is a child of the shared group scenario and never edits it | `s25_plan.py` |

## Why no AI model

| Step | Why code is enough |
|---|---|
| Cost and capacity | Exact arithmetic that must give the same answer each time |
| Owners and backups | Rules with a yes or no answer |
| Order of work | A fixed list that people can read and change. A model would hide the reason |
| Hiring, moving, promoting, appeals | People decide. Automating this is out of bounds |

So there is no model cost, no prompt to attack and no model evaluation.

## Failure and rollback

| Failure | What happens | How to recover |
|---|---|---|
| An upstream file is missing or damaged | A labelled fixture is used, and the manifest says why | Rerun when the file is good |
| A vendor price rises | A new upstream file stops the export. Once the CFO records the price, approval stops too | Adopt a version with the new price |
| The process stops during adoption | One transaction, so the old plan stays | Repeat with the same key |
| Two people act at once | One waits. A repeat with the same key has one effect | If the answer is 503, try again with the same key |
| The wrong plan was adopted | History stays | Adopt the earlier scenario again. It gets new evidence |
| The export stops halfway | Checksums do not match, so readers refuse it | Run `demo` again |

## Commands

| Command | What it does |
|---|---|
| `python -m meridian demo` | Rebuilds everything from the seed: seven scripted steps, reports and exports |
| `python -m meridian scenarios` | Runs scenarios 13, 14 and 15 |
| `python -m meridian serve` | Opens the app. The planner is at `/workforce` |
| `python -m meridian test` | Runs the tests |
| `python -m meridian export` | Checks the exports, then writes the read-only pages to `dist/snapshot-25` if they pass a safety scan |
| `python -m meridian reset` | Deletes the synthetic database, and refuses any other file |
| `python tools/build_stage25_docs.py` | Writes the four documents that are mostly tables, from the saved reports |
