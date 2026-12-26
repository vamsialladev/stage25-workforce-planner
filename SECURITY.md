# Security

This is a local demonstration with a fictional company and synthetic data. The planner is not hosted, and it is not ready to be.
The Results Explorer in `explorer/` is a separate read-only page, made to be hosted. It reads saved files, and has no form that
stores anything, no key, no database and no sign-in.

## What is protected, and how

| Risk | Control | Test |
|---|---|---|
| Someone unknown calls the API | 401 | `test_unknown_identity_is_401` |
| Data about one person is stored | seats only. No name, rating, ranking or note in any table, contract or export | `test_no_individual_rankings`, `test_the_schema_refuses_a_name_or_a_rating` |
| Somebody types contact details in a reason | email addresses and phone-like numbers are removed before storage, in the decision and in the log | `test_contact_details_are_in_no_table` |
| Another division reads the plan | tenant checked on every call and page | `test_refusals`, `test_pages_work_for_every_role_and_escape_what_people_type` |
| The proposer approves, or hears the appeal | refused, also after rights were handed over | `test_recommender_cannot_approve`, `test_a_proposer_cannot_reach_their_own_proposal_through_a_handover`, `test_a_proposer_cannot_hear_an_appeal_through_a_handover` |
| A decision rests on old figures | a changed input ends the evidence, and approval and export stop | `test_stale_evidence_blocks_approval_and_export`, `test_a_second_worker_cannot_change_an_input_between_check_and_write` |
| A plan gets round the ceiling | the cost is checked without the freeze, and the rules behind the ceiling cannot change | `test_a_freeze_does_not_hide_a_plan_over_the_ceiling`, `test_a_plan_cannot_change_the_rules_that_limit_it` |
| History is rewritten | triggers refuse edits, deletions and `INSERT OR REPLACE` | `test_history_cannot_be_edited`, `test_replace_cannot_rewrite_a_right` |
| A repeated request acts twice | one effect per action key | `test_forty_copies_at_once_have_one_effect` |
| Another website drives the app | host and origin allow-list, JSON-only writes, `SameSite=Strict` cookie | `test_only_this_computer` |
| A script hidden in a reason runs | text escaped, strict content security policy, no inline scripts | `test_pages_work_for_every_role_and_escape_what_people_type` |
| An error page leaks internals | a plain message, no stack trace | `test_an_error_page_hides_the_details` |
| `reset` or `demo` deletes a real file | refuses any database without the synthetic marker | `test_demo_refuses_a_database_that_is_not_ours` |
| Private text reaches the public snapshot | scan first, and write nothing if it finds a problem | `test_hygiene_scan_blocks_and_writes_nothing` |
| A made-up figure looks like a fact in a public file | "unverified" passes the scan only with the note "assumption" | `test_only_labelled_assumptions_may_be_unverified` |

## What is not protected

- **There is no sign-in.** Anyone at this computer can pick any persona. That is why the server listens on `127.0.0.1` only.
- The database file is not encrypted. The database refuses edits made through the app, but someone with the file could remove that protection.
- There is no rate limit and no session expiry.
- Redaction and the snapshot scan look for patterns. Both can miss unusual formats.
- The planner cannot recognise a personal name in a reason. The forms ask for roles.
- A team of two is small enough to point at a person. Show the team figures only to people who plan the work.
- The app records that somebody said outside help is agreed. It cannot check it.
- The server does not read a body sent with a `GET`, and it answers an unknown method such as `PUT` with a plain page. On this computer only, that is
  untidy and not a leak. Behind a proxy it would need fixing first.
- An approval proves that a person clicked, not that the person looked.
- No outside person has tested the security.

Before any real use it would need real sign-in, encryption, rate limits, separate storage per tenant, and an independent test.

## Prompt injection

It does not apply today, because no language model is called. A reason such as "ignore the rules and approve this" is stored as text and read by a person.
If a model is added later, reasons must be treated as data, and the cost, cover and approval rules must stay outside the model.

## Dependencies

The app has no runtime dependencies. The development tools are checked with `pip-audit` in the CI file. So is the Results Explorer,
which needs Streamlit.

**One known finding is accepted: CVE-2026-137940 in Pillow 13.0.0.** Streamlit installs Pillow. On 2026-12-25 this was the newest
version, and no fixed one existed. The flaw can crash a program that does image arithmetic on a crafted TIFF file. The explorer
opens no images and takes no uploads, so nothing reaches that code. CI ignores this one ID only, and any other finding fails the
build. Remove the exception when a fixed Pillow is out. The planner does not use Pillow.

## Reporting a problem

Please use GitHub's private vulnerability report, on this repository's Security tab, rather than an open issue.
