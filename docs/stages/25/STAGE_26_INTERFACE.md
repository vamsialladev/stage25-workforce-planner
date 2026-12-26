# What Stage 26 reads from Stage 25

Meridian Global Group is fictional and the data is synthetic. Stage 26 does not exist yet, so a small test reader stands in for it (**SIMULATED ONLY**).

**The promise:** a hiring freeze changes what Stage 26 can deliver and when. It never removes, shrinks or moves its critical tests.

| | |
|---|---|
| Files | `exports/stage-25/`: `manifest.json`, `capacity_plan.json`, `deferred_work.json`, `planning_inputs.json`, `decisions.json`, `evidence.json` |
| Format | JSON, schema 1.0, checked by `contracts/stage-25-*.schema.json` |
| Producer | `python -m meridian demo` |
| Owner | Director of AI Engineering (simulated) |
| Units | Money in whole US cents. Capacity in engineer-weeks |
| Label | `synthetic`, `projected`. Inputs are `synthetic`, `unverified`, with the note `assumption` |

## Read it in this order

1. **Check the manifest.** The stage is 25 and the schema is 1.0. Every file matches its SHA-256. If not, stop.
2. **Check the evidence.** Every ID in a plan's `evidence_ids` is in `evidence.json` and `current`. If not, stop: the plan is out of date.
3. **Take the one plan with `active: true`.** The others are what-ifs, for planning ahead, with the same prices, dates and seats as the active plan.
4. **Find your objectives:** those with `stage: 26`.
5. **Keep the tests.** If `protected` is `true`, use its `quarter` and `weeks_by_skill` as they are.
6. **Move the waves.** If an unprotected objective has a later `quarter`, move it. If it says `after FY2027`, take it out of this year.
7. **Ask for help early.** `cover_needed` is outside help a test needs now. `standby_cover` is help to agree in advance, in case work takes `standby_pct` percent longer. That margin, 20% today, is unverified (assumption).

Stage 26 may plan inside the weeks reserved for its own objectives, plus `free_weeks`. It may never use `run_weeks` or `protected_test_weeks`.

## `capacity_plan.json`, one record per plan

| Field | Meaning |
|---|---|
| `plan_id` | `PLN-…` for the adopted plan, `WIF-…` for a what-if |
| `scenario_id`, `parent_id` | Where it comes from in the shared scenario tree. The adopted plan's parent is the group scenario, `SCN-FY27-GROUP` |
| `active`, `kind` | Exactly one plan is active. `kind` is `adopted` or `what_if` |
| `ceiling_minor`, `full_year_minor`, `this_year_minor` | The ceiling, always with both costs. Never add the two costs |
| `seats_at_year_end` | Filled seats in the fourth quarter |
| `quarters[].skills[]` | `gross_weeks`, `run_weeks`, `protected_test_weeks`, `committed_weeks`, `free_weeks`, `service_shortfall_weeks` for each skill |
| `objectives[]` | `objective_id`, `stage`, `protected`, `planned_quarter`, `quarter`, `status`, `weeks_by_skill`, `cover_needed`, `owner_seat` (the deputy, if the owner has left), `depends_on`, `quality_measure` |
| `standby_pct`, `standby_cover` | The safety margin, unverified (assumption), and the help it would need |
| `critical_services[]` | `owner`, `backup`, `backup_state` (`ready`, `named` or `missing`), `covered` |
| `input_hash`, `evidence_ids` | What the plan was made from |

In a what-if where people leave, a service can say `covered: false`. That is the point of the what-if: it shows who must be named before that plan can be adopted.

`deferred_work.json` lists every objective that leaves its planned quarter, in every plan, with the reason, the missing weeks, the owner seat and the restart condition.

## What Stage 26 sees

| Plan | Parity tests (OBJ-03) | Wave 1 (OBJ-05) | Wave 2 (OBJ-06) | Help for the parity tests |
|---|---|---|---|---|
| Adopted, 39 seats | Q2, 10 weeks | Q2 | Q3 | None |
| Freeze at 12 | Q2, 10 weeks | Q3 | After FY2027 | 2.4 QA weeks to agree in advance |
| Freeze, one data seat proficient in backend | Q2, 10 weeks | Q3 | Q4 | 2.4 QA weeks to agree in advance |
| Two leave, replaced | Q2, 10 weeks | Q3 | Q4 | None |
| Two leave in a freeze | Q2, 10 weeks | After FY2027 | After FY2027 | 2 backend weeks needed now. If work takes 20% longer, which is unverified (assumption): 3.2 backend and 2.4 QA |

`test_consumer_26_a_freeze_moves_the_waves_and_keeps_the_parity_tests` checks this from the files alone.

## When something is wrong

| Problem | What the reader does |
|---|---|
| A checksum does not match | Refuse the export. Ask Stage 25 for a new one |
| Evidence is missing or not current | Refuse the plan |
| No active plan, or more than one | Refuse the export |
| A wave does not fit | Move the wave. Never the tests |
| A new field appears | A new schema version. Do not guess |

Stage 25 refuses to export a plan that is out of date, so an old export stays until a new plan is adopted. Compare `active_plan_id` in the manifest to see whether it changed.

**Still open:** the brief's exit test for the pair needs both stages. Stage 25 proves only its half.
