# API contract, Stage 25

Meridian Global Group is fictional and the data is synthetic. Version 1. The server answers on this computer only.

| | |
|---|---|
| Owner | Director of AI Engineering (simulated) |
| Base path | `/api/v1/stage25` |
| Identity | `X-Meridian-User: <persona>`, or the page's cookie. **Personas are not sign-in** |
| Division | `t-etec`. Any other gets 403 |
| Money | Whole US cents, in fields that end in `_minor` |
| Capacity | Engineer-weeks in answers. Inputs that end in `_x100` are hundredths of a week |
| Repeats | Every write except a what-if needs an `action_key`. The same key and content returns the first answer with `replayed: true`. Other content gets 409 |

## Read

| Route | Returns |
|---|---|
| `GET /plan?scenario=` | Inputs, costs, capacity, objectives, and why the adopted plan is stale. Without `scenario`: the adopted plan |
| `GET /critical-services?scenario=` | Owner, backup, readiness and problems |
| `GET /organization` | Three models, skills matrix, team health, learning |
| `GET /sensitivity` | One input changed at a time |
| `GET /decisions`, `GET /decisions/{id}` | Decisions, with rights in force now and any stale evidence |
| `GET /decisions/{id}/rights?on=YYYY-MM-DD` | Who held each right at the end of that day |
| `GET /export` | The export's records. 409 if the plan is stale |
| `GET /api/v1/health` (full path) | `status`, `version`, `plans` |

## Write

| Route | Who | Body |
|---|---|---|
| `POST /scenarios` | Decision roles | `changes`, optional `parent_id`. Starts from the recorded funding limit and vendor cost. The same content gives the same ID |
| `POST /acquisition-plan` | Anyone in the division | `engineers` (1 to 500), optional `scenario_id`. Saves nothing |
| `POST /plans/{scenario_id}/adopt` | Director | `action_key`, optional `cover_agreed` |
| `POST /critical-services/{id}/cover` | Operations lead | `action_key`, `owner`, `backup` |
| `POST /critical-services` | Operations lead | `action_key`, `scenario_id`, `names`: `{"SVC-01": ["POS-02", "POS-03"]}`. All or nothing |
| `POST /critical-services/{id}/exercise` | Operations lead | `action_key`, `seat`, `passed`. If a ready backup fails, the plan is out of date |
| `POST /figures` | CFO | `action_key`, `name` (`allocation_minor` or `vendor_minor`), `value`, `source` |
| `POST /decisions/{id}/approve`, `/decline` | The approver today | `action_key`, `reason` |
| `POST /decisions/{id}/appeal` | Anyone in the division | `action_key`, `reason` |
| `POST /decisions/{id}/hear` | The appeal owner, if they took no part | `action_key`, `outcome` (`upheld` or `sent_back`), `reason` |
| `POST /decisions/{id}/hand-over` | The person who holds the right now and on that day | `action_key`, `right`, `to`, `from`, `reason`. `from` is a coming day, up to 2027-07-01 |

Whoever proposed a decision cannot approve it or hear its appeal, also after a handover. For DEC-250003 that includes whoever named the cover.

Reasons are 5 to 500 characters. Email addresses and numbers that look like phone numbers are removed before they are stored, in the decision and in the event log. Names are not detected, so the forms ask for roles.

## Refusals

Every refusal is `{"error": {"code", "message"}}`, and the message says what went wrong.

| Status | When |
|---|---|
| 400 | A bad value, an unknown or missing field, or not JSON |
| 401 | Unknown persona |
| 403 | Wrong role, other division, own proposal, or a request from another site |
| 404 | No such scenario, service, decision or address |
| 409 | Over the ceiling with or without a freeze, a changed rule (reserve, seat cost, training, safety margin), no cover, no help agreed, an open appeal, stale evidence, already decided, or a key used for something else |
| 503 | The database is busy. Try again with the same key |
