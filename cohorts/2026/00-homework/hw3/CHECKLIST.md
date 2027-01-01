# Checklist 3: 200 pictures, stopped once, nothing paid twice

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). Details and proof are in the [notes of homework 3](README.md).
> Written with the help of an AI, checked on 2027-01-01.

## Contents

- [TL;DR](#tldr)
- [The lessons in short](#the-lessons-in-short)
- [Crucial lessons](#crucial-lessons)
- [The logic](#the-logic)
- [What you need](#what-you-need)
- [Make it](#make-it)
- [Review it](#review-it)
- [Gotchas](#gotchas)
- [Use it in another project](#use-it-in-another-project)
- [Sources](#sources)

## TL;DR

Split many orders into a few Spot Jobs. Save each picture at once in the bucket. Look at the first ten before you pay for the rest. After a stop order only what is missing, and prove it with fingerprints.

## The lessons in short

**The one question behind all of them:** How do I make hundreds of pieces, when the machine can disappear at any time and the money is limited?

**New here?** Read from top to bottom, and then open the lesson. **Coming back?** Read only "Remember", answer the questions in your head, and then open the answer.

### 3.1 Many orders in a few Jobs

- **Purpose:** One picture for each Job would pay the start every time. So each Job gets a part of the list. ([lesson](../../../../03-batch-media-generation-at-scale/01-batch-jobs.md), [our notebook](01-batch-jobs.ipynb))
- **You learn:** to divide a list, to run two Jobs at the same time, and to account for each order: done or missing, and by which Job.
- **Remember:** A message says "finished". Only the file in the bucket proves it.
- **In our run:** 25 of 25 pictures, and both Jobs worked at the same time for 182.5 s.

<details>
<summary><b>Question:</b> A Job says <code>COMPLETED</code>, but one picture is missing. What do you order?</summary>

Only the missing one. And first you look at its error.

</details>

### 3.2 The machine disappears

- **Purpose:** Spot machines are cheap, because Nebius may take them back. So a stop is normal and no accident. ([lesson](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md), [our notebook](02-spot-resume.ipynb))
- **You learn:** to stop a Job on purpose, to see what is saved, and to order only the rest.
- **Remember:** A picture counts when it is complete in the bucket. Everything in the memory of the machine is lost.
- **In our run:** 5 pictures were saved before the stop, 20 were drawn after it, and none twice.

<details>
<summary><b>Question:</b> How do you prove that no picture was drawn again?</summary>

Save the fingerprint of each finished file before you go on, and compare it at the end.

</details>

### 3.3 What does a *good* picture cost?

- **Purpose:** A cheap picture that nobody can use is not cheap. ([lesson](../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md), [our notebook](03-batch-costs.ipynb))
- **You learn:** to compare 1, 5 and 25 orders for each Job, first by the deadline and then by the cost for each accepted picture.
- **Remember:** Divide the whole cost by the pictures that passed, not by all pictures.
- **In our run:** this is the recorded example of the course: one accepted picture costs $0.2034 with 1 order for each Job, and $0.0087 with 25.

<details>
<summary><b>Question:</b> Why was one big Job as fast as five small ones?</summary>

Nearly all of the time is the start, and drawing takes only seconds. Five Jobs pay five starts to save a little drawing.

</details>

### 3.4 Limits

- **Purpose:** A run that goes wrong should stop by itself, before the money is gone. ([lesson](../../../../03-batch-media-generation-at-scale/04-run-limits.md), [our notebook](04-run-limits.ipynb))
- **You learn:** to set money, time and quality before the start, and to look after the first group.
- **Remember:** `COMPLETED` can also mean "stopped by a limit". So read the reason.
- **In our run:** our own first idea was stopped after 10 pictures, for $0.3446. 200 bad pictures would have cost much more.

<details>
<summary><b>Question:</b> 3 of the first 5 pictures pass, and you wanted 70%. What happens?</summary>

Three of five is 60%, so the run stops. You do not lower the limit. You find the cause.

</details>

### Homework 3: all together

- **Purpose:** You put the four lessons into one run with 200 orders. ([task](../../homework/03-batch-media-generation-at-scale/homework.md), [our notebook](05-factory-course.ipynb))
- **You learn:** to plan a run from the first limit to the last proof.
- **Remember:** Small first, then all, and a proof for each number.
- **In our run:** 19.70 minutes, 4 Jobs at the same time, $1.5512, and nothing drawn twice.

<details>
<summary><b>Question:</b> What would you do first if you had to do it again?</summary>

Look for equal orders. Our 200 orders were only 89 different pictures.

</details>

## Crucial lessons

1. **The bucket is the memory.** What is not there has to be ordered, nothing else.
2. **More Jobs save time, never money.** Each one pays its own start. Nearly half of our GPU cost was waiting.
3. **Ten pictures can save the money for 200.**
4. **Look for equal orders first.** Our 200 orders were only 89 different pictures.
5. **The pictures are repeatable, the judge is not.**

## The logic

```mermaid
flowchart TD
    O["Orders, checked,<br/>equal ones found"] --> L["Limits: money, minutes,<br/>price, first pictures"]
    L --> J["Job 1 draws 10,<br/>then we stop it"]
    J --> Q{"Enough of<br/>them pass?"}
    Q -- no --> X["Stop. Little is paid"]
    Q -- yes --> P["Several Jobs,<br/>only missing orders"]
    P --> M{"All there?"}
    M -- "no, once more" --> P
    M -- yes --> E["Judge, summary,<br/>fingerprints"]
```

## What you need

| What | For | Comes from |
|---|---|---|
| `boto3>=1.35,<2` | reads the bucket and the fingerprints | the project |
| `pillow>=13,<15` | checks that a picture is complete, and cuts the strip off | the project |
| `pydantic>=2.7,<3`, `pydantic-ai-slim[openai,mcp]>=2.70,<3` | orders, limits and the judge | the project |
| the Nebius CLI, and room for 4 Spot machines at once | Jobs | [setup](../README.md#part-0--one-time-setup) |

Own code: [`factory.py`](factory.py), [`ledger.py`](ledger.py), [`orders.py`](orders.py). The Jobs are ordered with the course's own `batch_jobs.py`.

## Make it

- [ ] **M1 · 🤖 AI** Check every order before a GPU is rented: ID, text, no empty field. *Done when:* a wrong line stops everything and names itself.
- [ ] **M2 · 🤖 AI** Count the different orders. *Done when:* the number is written down, and equal ones are ordered once, if the task allows it.
- [ ] **M3 · 👤 person** Set the limits before the start: our run had $3, 60 minutes, and 4 of the first 10. *Done when:* the program refuses to start above them.
- [ ] **M4 · 👥 both** Choose the number of Jobs. *Done when:* you know the cost of one more start and the time that it saves.
- [ ] **M5 · 🤖 AI** Give each Job its own time limit. *Done when:* it ends also if your computer is off.
- [ ] **M6 · 🤖 AI** Test the judge with two known answers before the first Job. *Done when:* both are right.
- [ ] **M7 · 🤖 AI** Use the free check. *Done when:* login, bucket, price and judge answer, and nothing is ordered: `bash cohorts/2026/00-homework/rerun.sh hw3/05`.
- [ ] **M8 · 👤 person** Start the real run with a new name. *Done when:* `summary.json` and `evidence.json` are saved.
- [ ] **M9 · 🤖 AI** Stop one Job on purpose, wait until it has really ended, then order the rest. *Done when:* the new Job gets only the missing orders.
- [ ] **M10 · 👤 person** Look at `nebius ai job list`. *Done when:* no Job is open.

## Review it

- [ ] **R1 · 🤖 AI** Count the pictures in the bucket. *Done when:* every order has one complete picture.
- [ ] **R2 · 🤖 AI** Compare the fingerprints of the pictures from before the stop. *Done when:* `regenerated_count` is 0 **after a real stop**. Without a stop the 0 proves nothing.
- [ ] **R3 · 👤 person** Look at the sheet with all pictures, and at the corners in full size. To compare yourself with the judge: `bash cohorts/2026/00-homework/rerun.sh label hw3`. *Done when:* you have looked for signatures, letters and missing things.
- [ ] **R4 · 🤖 AI** Judge a sample from the beginning and one from later. *Done when:* the page says how many were **not** judged. In our run it was 180.
- [ ] **R5 · 🤖 AI** Compare verdicts of identical files. *Done when:* you know how often the judge contradicts itself.
- [ ] **R6 · 👥 both** All fail for the same reason? Repair the step that makes it, and keep the rule. *Done when:* a free check with the saved pictures shows the effect.
- [ ] **R7 · 🤖 AI** Add up the cost with the stopped Job, the waiting and the judge. *Done when:* it is the `total_cost_usd` of the run: $1.5512 for us.

## Gotchas

| Trap | What to do |
|---|---|
| `COMPLETED`, but the run was stopped by a limit | Read the reason in the summary |
| The Job is gone: was it us or Nebius? | Read `state_details.code`. `Preempted`: order the rest once more. `ContainerFailed`: our own mistake, do not order again |
| A Job waits for the judge | A waiting GPU costs money. Judge after the stop |
| The Spot price has no upper limit for an H100 | Set a highest price in code |
| "Three houses" gives four | Ask this model for one thing, and for no numbers |
| An old run name shows an old result | Use a new name for a new run |
| A new prompt does not remove the signature | It comes from the picture model. Cut it off, and say so |

## Use it in another project

- Take [`ledger.py`](ledger.py) for time and cost. The newer and more general form of the whole run is [`run.py`](../hw3-learn-media/studio/run.py) with [`plan.py`](../hw3-learn-media/studio/plan.py).
- Write the limits down with the owner **before** the first look at pictures.
- Keep the planned stop. It is the only proof that going on works.

## Sources

| Source | For |
|---|---|
| [Homework 3](../../homework/03-batch-media-generation-at-scale/homework.md) | the task |
| [Lesson 3.1: Jobs](../../../../03-batch-media-generation-at-scale/01-batch-jobs.md) | M4 |
| [Lesson 3.2: stop and go on](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md) | M9, R2 |
| [Lesson 3.3: cost of an accepted picture](../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md) | M4, R7 |
| [Lesson 3.4: limits](../../../../03-batch-media-generation-at-scale/04-run-limits.md) | M1, M3, M5 |
| [Nebius: why a Job ended](https://docs.nebius.com/serverless/lifecycle) | the codes |
