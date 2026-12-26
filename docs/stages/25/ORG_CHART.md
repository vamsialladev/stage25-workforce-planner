# Organization chart

Meridian Global Group is fictional and every role is simulated. A seat is a position, not a person. **This simulation is not evidence that Vamsi managed an organization.**

```mermaid
flowchart TB
  cto["CTO"] --> director["Director of AI Engineering"]
  director --> t0["Platform team<br/>lead: POS-01<br/>now: 4, limit: 10"]
  director --> t1["Machine learning team<br/>lead: POS-05<br/>now: 2, limit: 8"]
  director --> t2["Data team<br/>lead: POS-07<br/>now: 2, limit: 7"]
  director --> t3["Backend services team<br/>lead: POS-09<br/>now: 2, limit: 8"]
  director --> t4["Quality team<br/>lead: POS-11<br/>now: 2, limit: 6"]
  p0["Security"] -.- director
  p1["Finance"] -.- director
  p2["HR"] -.- director
  p3["Payments Operations"] -.- director
  p4["Property IT"] -.- director
```

Solid lines are reporting lines. Dotted lines are partner teams. The five leads are among the seats. The Director is not.

## Critical services

| Service | Owner | Backup | Backup state |
| --- | --- | --- | --- |
| SVC-01 Model gateway | POS-01 | POS-02 | ready |
| SVC-02 Monitoring and traffic control | POS-02 | POS-03 | ready |
| SVC-03 Knowledge search | POS-07 | POS-08 | ready |
| SVC-04 Release tests | POS-11 | POS-12 | ready |
| SVC-05 Identity and guest-data access | POS-09 | POS-04 | named |

Seats and exercises are synthetic · unverified (assumption). *Named* means nobody has tested the backup yet.

## Which model

| Model | Seats | Skills on one seat | Divisions with engineers | Leads who must agree a shared change |
| --- | --- | --- | --- | --- |
| Centralized | 12 | 0 | 0 | 1 |
| Federated | 12 | 3 | 4 | 4 |
| Hub-and-spoke | 12 | 2 | 2 | 1 |
| Centralized | 39 | 0 | 0 | 1 |
| Federated | 39 | 3 | 4 | 4 |
| Hub-and-spoke | 39 | 0 | 4 | 1 |

Counted from an assumed placement of the seats (synthetic · projected). Start centralized. Move to hub-and-spoke as the team grows. The counts were made at 12 and 39 seats, so the moment to change is a judgement. All three models can back up every service, so that measure does not choose between them.

Built by `tools/build_stage25_docs.py` from the saved reports. Edit the data, not this page.
