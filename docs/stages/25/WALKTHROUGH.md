# Offline walkthrough

Meridian Global Group is fictional and the data is synthetic. Every person is simulated. Everything runs on your computer with Python 3.11 or newer. It needs no internet, account or key.

You will test a hiring freeze, agree help for a critical test, approve a plan as somebody else, and see a price rise stop an approval. Allow about ten minutes.

## Start

From the repository folder. `demo` rebuilds the synthetic database from its seed.

```powershell
python -m meridian demo
```

```powershell
python -m meridian serve
```

Open http://localhost:8023/workforce. If the page says that you cannot open it, pick **Director of AI Engineering** under **Viewing as** and press **Switch**. After each button, press **Show the updated page**.

## 1. Read the answer (1 minute)

The **Summary** says: fund up to 39 seats, and release the later waves only for named work. It shows both costs beside the full-year ceiling: $9,366,000 in a full year and $6,801,000 this year, against $9,500,000 (synthetic · projected).

## 2. Try a freeze (2 minutes)

1. Open **Hiring and cost**. Under **Try a what-if**, set **Hiring freeze** to **From 1 April**. Press **Work it out**.
2. The page says that this is a what-if. The cost falls to $4,128,000, in a full year and this year, against the same ceiling of $9,500,000.
3. Follow the link to **Quarterly plan**. The three critical tests keep their quarter. Four other objectives move, each with a reason and a condition to restart.

## 3. Adopt it (2 minutes)

1. Go back to **Hiring and cost** for the same what-if. Under **Adopt this plan**, tick that outside help is agreed. Without the tick, the app refuses.
2. Press **Adopt**. Four decisions now wait. Evidence from the earlier plan has stopped being current.

## 4. Let somebody else decide (2 minutes)

1. Open **Decisions** as the Director. There is no approve button, because the Director proposed the plan.
2. Switch to **CTO**. Find *What do we do if hiring freezes at 12, or two senior engineers leave?* Give a reason and press **Approve**.
3. As **Engineer**, open **Appeal this decision** and send an appeal. It goes to the HR partner, who took no part.

## 5. Raise a price (2 minutes)

1. Switch to **CFO** and open **Hiring and cost**. Record **Cloud and vendors** at 2250000, with a reason.
2. Open **Decisions**. Every decision needs review, and nobody can approve one.

## 6. Who could decide, and when (1 minute)

At the end of **Decisions**, set the day to 1 February 2027 and press **Show**. The acting CTO now approves the acquisition decision. The entry of 1 January is still on record.

## Finish

Stop the app with Ctrl+C. To start again from the beginning:

```powershell
python -m meridian demo
```
