# Decisions

How this repository was built, and why. The simulated business decisions are separate records, in
[the decision memo](stages/25/DECISION_MEMO.md) and `exports/stage-25/decisions.json`.

An AI coding assistant (Claude Code) drafted these. The owner approved D-01 to D-25, D-75, and D-78 to D-89, which are the owner's answers of 2026-12-25 to open
questions in the plan. **D-90 to D-96 were approved by Vamsi on 2026-12-26**, on condition that the 20% margin in D-94 is labelled wherever it is shown. D-57 and D-58 are about code that this stage shares with others.
Numbers follow the private working repository, so there are gaps. The missing ones are about other stages or the private working method.

## Core

**D-01. Standard library only, one process, one SQLite file.** The app has no runtime dependencies. A reader can run it
offline with Python alone. The cost is a hand-written router and HTML templates. Revisit if a second service or more
than one writer is needed.

**D-02. State is the last event, never a separate field.** A restart recovers everything from the log. Database triggers
refuse edits and deletions on the append-only tables.

**D-03. Money is whole cents, rounded once, half away from zero.** Ratios stay exact until display.

**D-04. A simulated clock.** Nothing in the demo reads the real time, so two runs give identical files.

**D-05. Personas, not sign-in.** The app has nine fixed identities to show who may do what. This is not authentication, so
the server binds to this computer only and refuses any other host name.

**D-06. The manifest names the last commit that changed an input.** An export cannot contain the hash of the commit that
stores it. `code_dirty` says whether uncommitted changes were present.

**D-23. The snapshot is scanned before it is written.** Any finding blocks the whole export. The scan is pattern-based, so a
person should still read public files.

**D-24. The container runs the demo and the tests, not the app.** Serving from a container would mean listening on the network
without real sign-in.

**D-25. Install the browser-test package with `npm install --prefix .`.** This folder has no `package.json`. Without `--prefix`,
npm uses the nearest one in a parent folder and can change packages there. That happened once during development.
Since 2026-12-21 the tests use the copy in this folder's own `node_modules`, which git ignores. They no longer need `AXE_PATH`.

**D-57. The shared levers live in a child of the baseline.** A funding cut and a vendor price rise must change several stages under one scenario ID. The baseline
holds another division's assumptions and is never edited, so `SCN-FY27-GROUP` is its child. It must keep the baseline's seed, period, currency and boundary.

**D-58. One evidence ID holds one result.** `store` used to replace a record that had changed, which could turn an invalidated result back into a current
one. Now a new result needs a new ID. The demos rebuild from an empty database, so nothing else had to change.

**D-75. Four statuses, and a note for made-up inputs.** A status is measured, projected, target or unverified. A planning input that somebody made up is
"unverified" with the note "assumption". It is not a fifth status. The publication scan lets "unverified" into a public file only with that note, in every file type.
Any other unverified figure still stops the snapshot. The owner decided this on 2026-12-25.

## The workforce planner

**D-78. Stage 25 comes before the stages it reads from.** The $10,000,000 funding limit (Stage 21) and the $1,800,000 vendor cost (Stage 27) are fixtures marked
SIMULATED ONLY. When those stages export real files, the demo reads them instead.

**D-79. Stage 25 proves its half of the pair with Stage 26.** A small test reader stands in for Stage 26. The joint exit test stays open.

**D-80. Missing figures are assumptions with a range.** The brief gives no hiring dates, capacity, objectives or integration costs. Each one has a value, a range
and a reason in `config/stage25.json`, and a sensitivity table shows what happens when it changes. Integration cost has a low, a middle and a high figure.

**D-81. The ceiling limits the full-year cost.** Hiring in waves makes this year cheaper, but every seat must still be paid for next year. The $9,500,000 ceiling is
never shown without the full-year cost and this year's cost.

**D-82. The 40 positions include five team leads and not the director.**

**D-83. A freeze, two departures, and both together are three separate cases.** The brief could mean any of them.

**D-84. "Named" means a role and a seat ID.** There is no personal name, rating or ranking in any table, contract or export.

**D-85. The plan has a baseline of its own, for Enterprise Technology.** The shared baseline belongs to Financial Services and is not edited.

**D-86. The 60 acquired engineers get their own budget line and decision.** With the 39-seat plan they do not fit the ceiling, in a full year or this year.

**D-89. A video may use AI narration with captions,** and says so.

**D-90. The plan's baseline is a child of the group scenario.** *(Approved by Vamsi on 2026-12-26.)* `SCN-FY27-GROUP` already holds 39 funded seats, so a group-wide change has one parent for every
stage. A test fails if the two figures differ. The scenario IDs changed from the prototype's. No dollar figure did.

**D-91. 39 is a limit, not a target.** *(Approved by Vamsi on 2026-12-26.)* The listed work needs 20 seats, so the recommendation is to fund up to 39 and release each later wave only for named work.

**D-92. Adopting a plan is not approving it.** *(Approved by Vamsi on 2026-12-26.)* The Director adopts, which proposes four decisions. Somebody else approves each one. Whoever shaped a proposal
stays out of deciding it, also after a handover.

**D-93. A plan cannot bend its own rules.** *(Approved by Vamsi on 2026-12-26.)* Adoption checks the cost without the freeze. It refuses a changed reserve, seat cost, training budget or safety margin.
Those can change in a what-if only.

**D-94. Outside help must be agreed before a freeze plan is adopted.** *(Approved by Vamsi on 2026-12-26.)* The critical tests need 12 QA weeks in the second quarter and exactly 12 are free. The app
asks for a 20% margin, which is unverified (assumption), records that a person agreed the help, and does not know its price.

**D-95. No AI model.** *(Approved by Vamsi on 2026-12-26.)* The rules are arithmetic, order and yes-or-no checks. Decisions about people stay with people
([step by step](stages/25/ARCHITECTURE.md#why-no-ai-model)).

**D-96. A reader waits for a half-finished write.** *(Approved by Vamsi on 2026-12-26.)* The server's threads share one database connection, so without this a page could show a change that is then
refused. Stage 25 holds the connection's lock while it builds a page or an answer.

## About this public copy

A script builds it from the private repository: the files of this stage, one commit, and no history. The helpers that this stage borrows from others are in one small
module, `meridian/stages/shared.py`. The reports and exports come out the same to the byte. The cost: `code_revision` in the exports names a commit that a reader
cannot look up.
