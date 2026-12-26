# Engineering handbook

Meridian Global Group is fictional and every role is simulated. **This simulation is not evidence that Vamsi managed an organization.** The practices here are proposals. No team has used them.

## Three rules above all others

1. **People decide about people.** No program recommends who to hire, move, promote or let go.
2. **Nobody is ranked.** We count skills by team. We do not score or compare persons.
3. **Every critical service should have two people who can run it.** Being named is not enough. The app requires two names, and shows separately if the backup has passed an exercise.

## Roles

| Level | Works on | Is trusted to |
|---|---|---|
| Mid | A task inside a service | Ship a reviewed change and explain it |
| Senior | A whole service | Own the service, run its incidents, and teach a backup |
| Staff | Several services | Settle a design between teams and write down why |
| Team lead | A team and its plan | Set priorities, look after workload, and pass on problems early |

A team lead is a job, not a promotion. A senior or staff engineer may do it, and may move back.

## Moving up a level

A person and their lead collect examples of work already done at the next level. Two leads from other teams read them. The HR partner checks that the process was fair. The person gets the decision in writing, and may appeal to somebody who took no part.

## Interviews

Each candidate for a role gets the same four parts. Interviewers write notes before they talk to each other.

| Part | We look for | Strong answer | Weak answer |
|---|---|---|---|
| Work sample | Clear, tested code | Handles bad input and says what was left out | Works only for the example |
| Design | Sensible trade-offs | Names what breaks first, and how to get back | Lists tools |
| Incident story | Honest learning | Says what they would do differently | Blames others |
| Working together | Listens and explains | Changes their mind for a reason | Repeats the point |

The panel makes the decision and records the reason. The rubric supports the discussion. Its marks are not added into a score.

## The first 90 days

| By | A new hire has | The team has |
|---|---|---|
| Day 1 | Access, a mentor and a list of who to ask | A small first task ready |
| Day 30 | Shipped a reviewed change | Asked what was confusing, and fixed one thing |
| Day 60 | Joined an on-call shift with a partner | Checked that the workload is fair |
| Day 90 | Run one service from its runbook | Agreed goals for the next quarter |

The plan assumes that a new hire gives 5 weeks of work in the first quarter, not 10 (synthetic · unverified, assumption).

## Mentoring

Mentor and new hire meet once a week for the first quarter. The mentor is not their lead and does not report on them. Mentoring counts as work, so the mentor gets less of something else.

## Learning another skill

Learning a new skill is offered, never assigned. A person who says no loses nothing, and the plan uses the slower dates. Finishing the course adds no capacity to the plan. Doing the work, with somebody from the new team watching, does.

## Succession exercise

1. The owner stays away for one working day.
2. The backup runs the service from the runbook, including one planned fault.
3. Somebody from another team watches and writes down every question that the runbook did not answer.
4. The backup is *ready* if the service met its target and the owner was not called. If not, fix the runbook and try again.

Repeat it twice a year, and whenever the owner or the backup changes.

## When somebody leaves

The same day, the operations lead names a new owner and backup. The app checks that they have the skill and do not hold too much. It does not suggest names. A handover covers the runbook, open problems, access and people to know. Access ends on the last day.

## Working across time zones

- Each handover note says what changed, what is broken and what comes next.
- Two teams overlap for at least two hours. Decisions that need both happen then.
- Nobody is on call more than one week in four. If that is not possible, tell the Director.
- Meetings that repeat take turns at the bad hour.

## Raising a problem

| What | Goes to | Within |
|---|---|---|
| A critical service has no owner or no backup | Engineering operations lead | The same day |
| A critical test is short of people | Director of AI Engineering | One working day |
| The full-year cost passes the ceiling | CFO | One working day |
| Workload, conduct or fairness | HR partner, never through your own lead if that is the problem | Any time |
