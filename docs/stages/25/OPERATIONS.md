# Operations

Meridian Global Group is fictional and the data is synthetic. This runs on one computer. No service level is promised to anyone. This simulation is not evidence that Vamsi managed an organization.

## Service objectives

The targets are proposals for a pilot.

| Objective (synthetic · target) | Target | Measured |
|---|---|---|
| Critical services with an owner and a different backup | 5 of 5 | 5 of 5 after the demo ([critical_services.json](../../../reports/stage-25/critical_services.json), synthetic · projected) |
| Critical services whose backup has passed an exercise | 5 of 5 | 4 of 5 after the demo (the same file) |
| Approvals that rest on out-of-date evidence | 0 | 0 in the tests. The app refuses them |
| Time from a new price to a new adopted plan | 5 working days | not measured yet |
| Open a page, 95th percentile | 500 ms | not measured yet |

## What to watch

Nothing alerts anyone today. Read these on the pages or from the API.

| Signal | Where | Act when |
|---|---|---|
| The plan is out of date | the notice on every page, `stale` in `GET /plan` | at once: nothing can be approved or exported |
| A service with no owner or no backup | **Team** | the same day |
| A backup that is named and not tested | **Team** | an exercise is not planned within a month |
| Help that a critical test needs | **Quarterly plan** | before a freeze starts |
| Engineer-weeks with no listed work | **Quarterly plan**, column **Free** | a month before each wave: name the work or hold the wave |
| Decisions waiting for their approver | **Decisions** | older than ten working days |

## Regular work

| When | Who (simulated) | What |
|---|---|---|
| Monthly | Director | Name the work for the next wave, or hold it |
| Monthly | CFO | Compare the vendor bill with the plan. Record a new figure if it changed |
| Quarterly | Operations lead | Check owners and backups, and run the exercises that are due |
| Twice a year | HR partner | Check that nobody has added names, ratings or notes about one person |

## When something fails

| What happens | What the app does | Test |
|---|---|---|
| A funding or vendor file is missing or damaged | a labelled fixture is used, and the manifest says why | `test_invalid_input_and_failed_dependency` |
| A price changes after the plan was adopted | no approval and no export until a new version is adopted | `test_stale_evidence_blocks_approval_and_export` |
| The process stops while a plan is adopted | the old plan stays, and the same key can be tried again | `test_a_crash_during_adoption_leaves_the_old_plan` |
| The same request arrives 40 times | one effect | `test_forty_copies_at_once_have_one_effect` |
| Another process holds the database | 503. The same key works later | `test_a_busy_database_is_503_and_the_same_key_works_later` |
| The app restarts | plan, cover, clock and decisions are as they were | `test_a_restart_keeps_everything` |
| An export file was changed | the reader refuses it | `test_consumer_26_refuses_a_changed_file` |

## Back up and restore

Everything is in one file, `var/meridian.db`. Stop the app, then copy the file. To restore, stop the app and put the copy back. `test_a_restart_keeps_everything` opens a copied file twice and finds the same plan. Restoring on another computer is not tested. Demo data needs no backup, because `python -m meridian demo` rebuilds it.

## Roll back

- **A plan:** adopt the earlier scenario again. History stays, and the plan gets new evidence.
- **Owners and backups:** save the earlier names again.
- **The software:** see the [changelog](../../../CHANGELOG.md).
