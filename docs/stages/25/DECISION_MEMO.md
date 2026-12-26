# Decision memo: protecting delivery in a hiring freeze

Meridian Global Group is fictional, the data is synthetic, and every role and date is simulated. This simulation is not evidence that Vamsi managed an organization.

**To:** CFO and CTO. **From:** Director of AI Engineering. **Date:** 2027-01-04. **Status:** draft, wording not reviewed.

## Decision requested

**Fund up to 39 positions, not 40, and release the later hiring waves only for named work.** Approve all four decisions in the log below.

## Why

| Plan (synthetic · projected) | Full year | This year | Full-year ceiling |
|---|---|---|---|
| 40 seats | $9,560,000 | $6,852,500 | $9,500,000: over by $60,000 |
| 39 seats | $9,366,000 | $6,801,000 | $9,500,000: under by $134,000 |
| Freeze at 12 | $4,128,000 | $4,128,000 | $9,500,000: under by $5,372,000 |

- **39 is a limit, not a target.** The listed work needs 20 seats, or 24 if it takes 10% longer.
- **A freeze delays work, not tests.** Migration wave 1 moves to the third quarter, and three objectives leave this year.
- **QA is the weak point.** In a freeze, second-quarter tests need 12 QA weeks and exactly 12 are free.

## What it takes

| | |
|---|---|
| **Owner** | Director of AI Engineering. Engineering operations lead for service cover. The CFO also approves the acquired team's budget line |
| **Resources** | The costs above. Synthetic · projected: the acquired team adds $11,640,000 in a full year and $5,940,000 this year. Integration costs $414,000 to $2,334,000 once |
| **Dependencies** | The funding limit (Stage 21) and vendor cost (Stage 27) are fixtures today. QA help and outside advice have no quotes |
| **Milestones** | Proposed. 31 March: identity backup passes its exercise. 1 April: first wave starts. 1 June: named work for wave 2, or no release |
| **Dissent** | CTO: fund all 40, the overrun is small. Answer: the reserve is not a hiring fund. HR partner: no retraining without a choice. Agreed. Platform lead: backup work lands on few seats. Answer: back up two services at most. Finance partner: nothing supports the outside-advice figure. Agreed: quotes first |
| **What stops it** | The full-year cost passes the ceiling, or a critical test runs short of people |
| **Next review** | 2027-04-01 |

## Decision log

| Record | Decision | Approves | Hears appeals | In the demo |
|---|---|---|---|---|
| DEC-250001 | Fund up to 39 seats, in waves | CFO | CTO | Waiting |
| DEC-250002 | In a freeze, keep the critical tests and move other work | CTO | HR partner | Waiting |
| DEC-250003 | Owner and backup for all five services (one had none) | CTO | HR partner | Approved |
| DEC-250004 | A budget line and 100-day plan for 60 acquired engineers | CTO, then acting CTO | HR partner | Waiting |

**Evidence:** [EV-250001 to EV-250009](../../../exports/stage-25/evidence.json), [full decisions](../../../exports/stage-25/decisions.json), [forecast](WORKFORCE_FORECAST.md), [quarterly plan](QUARTERLY_PLAN.md).
