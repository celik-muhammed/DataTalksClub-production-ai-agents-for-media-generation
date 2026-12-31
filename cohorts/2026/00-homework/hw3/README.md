# Homework 3: Factory Scale Challenge (my notes)

> Notes on [Homework 3](../../homework/03-batch-media-generation-at-scale/homework.md)
> and [Module 3](../../../../03-batch-media-generation-at-scale/README.md).
> Every number comes from a saved notebook output or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2027-01-01.

## Contents

- [TL;DR](#tldr)
- [My answers](#my-answers)
- [The files](#the-files)
- [What the course notebooks showed](#what-the-course-notebooks-showed)
- [Our own project](#our-own-project)
- [Run it](#run-it)
- [What was repaired](#what-was-repaired)
- [What I learned](#what-i-learned)
- [Still open](#still-open)
- [Sources](#sources)

## TL;DR

- **What:** 200 covers for study cards about machine learning, drawn by several Spot Jobs at the same time. One Job is
  interrupted on purpose, and nothing may be drawn twice.
- **State:** all notebooks ran on 1 January 2027. **Our quality limit stopped our own run after 10 pictures**, because only 2
  passed and 4 were needed. So 190 pictures were not paid for.
- **Main lesson so far:** the start is the price. One picture took about 400 s, 25 pictures in two Jobs about 7 minutes.
- **The judge changed:** Nebius removed the course's judge on 21 December, see [below](#what-was-repaired).

## My answers

The form closed on 22 December, so these answers are practice. They come from `summary.json` of our own run.

First run, stopped by the quality limit ([`summary.json`](runs/hw3-covers-1-dc024968f588/summary.json), proof in [`evidence.json`](runs/hw3-covers-1-dc024968f588/evidence.json)):

| # | Question | Field | Answer | A full run (estimate) |
|---|---|---|---|---|
| 1 | Minutes from the first order to the end | `actual_wall_min` | 10.01 | 15 to 20 |
| 2 | Most Spot Jobs at the same time | `peak_parallel_jobs` | 1 | 4 |
| 3 | Whole cost with recovery and judge | `total_cost_usd` | $0.3446 (estimate at $2.50 per hour) | about $1.70 |
| 4 | Pictures drawn again | `regenerated_count` | 0 | 0 |

> [!NOTE]
> The homework allows a stopped run: the reason stands in `outcome`. But only a full run shows that Jobs work at the same time
> and that a Job goes on after the interruption. In this run the second part never started.

## The files

| File | What it does | GPU | State |
|---|---|---|---|
| [`01-batch-jobs.ipynb`](01-batch-jobs.ipynb) | the course: one Job, then two at the same time | paid | ✅ real run |
| [`02-spot-resume.ipynb`](02-spot-resume.ipynb) | the course: cancel a Job and go on | paid | ✅ real run |
| [`03-batch-costs.ipynb`](03-batch-costs.ipynb) | the course: how many orders per Job? | free | ✅ recorded example |
| [`04-run-limits.ipynb`](04-run-limits.ipynb) | the course: stop when too few pictures pass | free | ✅ recorded example |
| [`05-factory-project.ipynb`](05-factory-project.ipynb) | **our run** with 200 orders | paid with `HW3_REAL=yes` | ✅ first run, stopped by the quality limit |
| [`06-factory-course.ipynb`](06-factory-course.ipynb) | **our second run**, with the 200 orders of the course | paid with `HW3_REAL=yes` | ⏳ free check done: 0 of 25 passed. The next free check uses trimmed pictures |
| [`factory.py`](factory.py) | the steps, the limits, the judge and the proof | | 27 tests in [`test_factory.py`](test_factory.py) |
| [`orders.py`](orders.py), [`orders.csv`](orders.csv) | the 200 orders | | 9 tests in [`test_orders.py`](test_orders.py) |

## What the course notebooks showed

| Notebook | Result |
|---|---|
| 01 | 25 of 25 pictures. Both Jobs worked at the same time for 182.5 s |
| 02 | 5 pictures saved before the cancel, 20 drawn after it, none twice |
| 03 (recorded) | one accepted picture costs $0.2034 with 1 order per Job, and $0.0087 with 25 orders per Job |
| 04 (recorded) | stopped after 5 pictures: 3 passed (60%), 70% were needed |

**The times of one real Job,** 13 pictures on a Spot H100:

| Part | Seconds | Share |
|---|---:|---:|
| from the order until the start | 213 | 53% |
| worker: load the model and draw | 186 | 47% |
| together | 400 | 100% |

## Our own project

20 topics times 10 animals. Each picture shows a scene that helps to remember the topic, for example *a fox walking in
the middle of a wide street between two rows of houses* for support vector machines. Scenes and no diagrams, because in
[homework 1](../hw1/README.md) none of ten diagrams was right (an AI's opinion).

### What the first run showed

![The ten pictures that the judge saw](runs/hw3-covers-1-dc024968f588/judged.jpg)

Order: `k01` to `k05` above, `k06` to `k10` below. The judge gave `PASS` to `k02` and `k04`.

| What went wrong | Pictures |
|---|---|
| a wrong number of things | `k01` four houses, not three · `k05` two baskets, not three · `k07` four pies, not five |
| an action or a detail is missing | `k03` the fork is not clear · `k06` no long shadow · `k08` the lens is not over the footprints · `k10` the rope |
| something that nobody ordered | `k09` a child · `k06`, `k08` and `k10` small marks like a signature |

- **The judge is strict, but mostly right** (an AI's opinion after a look at all ten).
- **It is not perfect:** it saw a small round mark in `k03` and refused it, but did not name a similar one in `k04`.
- **The orders are too hard for this model.** It draws one animal in one place well. It does not count well.

### The second run: the orders of the course

Decided by the owner on 1 January 2027. [Notebook 06](06-factory-course.ipynb) uses the course's
[`kids.csv`](../../../../01-consistent-media-generation-on-serverless-gpus/assets/kids.csv) with its 200 prompts, and the checklist of lesson 3.3 for the judge. Each
picture has one gift and nothing to count.

**It has a free look into the future:** notebook 01 drew the first 25 of the same orders. The judge looks at these saved pictures
first. If fewer than 4 of the first 10 pass, no Job is ordered.

**The first look, on 1 January 2027: 0 of 25 passed, so nothing was ordered.** Sana paints a small signature into the bottom
right corner of every picture, and the checklist forbids signatures. The course's
[example run](../../../../04-evaluation-observability-production/04-production-readiness.md) had the same result and says:
"rewording the prompt will not fix it: the image step needs to change".

**What we change** (the owner's decision): a strip of 7% is cut off the right and the bottom, and the
rest is enlarged to the old size, before the judge looks. The
checklist stays as strict as it was, and the drawn picture stays unchanged in the bucket. The next free check shows if it
is enough.

```bash
git pull
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/06-factory-course.ipynb
```

### Does it do what the homework asks?

| The homework wants | Where it happens |
|---|---|
| 200 orders with ID, `wish`, `greeting` and `prompt` | the course's file, checked by `course()` in [`orders.py`](orders.py) and by the worker's `load_kids` |
| budget, deadline and pass rate before the start | `Limits`: $3, 60 minutes, 4 of the first 10 |
| groups, a timeout, `--preemptible --follows-spot-price` | 4 groups of 50, 15 minutes, ordered with the course's own `submit` |
| cancel one Job after some pictures and wait until it stops | group 1, after 10 saved pictures |
| the next Job gets only the missing IDs | 40 orders in `group-1-rest` |
| prove it with the worker's own times and with fingerprints | `generated_on_resume`, `regenerated_count`, `evidence.json` |
| at least one picture judged with your brief | two samples of 10, with `review_picture` |
| cost of every Job, also the interrupted one, plus the judge | `total_cost_usd` |
| one `summary.json` for the whole run | written at the end, also after a stop |

**One thing differs from the course, and it has to:** the judge is `zai-org/GLM-5.3-Flash`, because Nebius removed the
course's model. Its instructions, its checklist and the form of its answer are the course's.

### The plan

```mermaid
flowchart TD
    O["200 orders"] --> A["Job 1 draws 10"]
    A --> X["We cancel it<br/>= the interruption"]
    X --> J{"4 of these<br/>10 pass?"}
    J -- no --> S["Stop"]
    J -- yes --> P["4 Jobs at the same time:<br/>40 missing + 3 x 50"]
    P --> M{"Pictures missing?"}
    M -- "yes, once" --> P2["One more Job"]
    M -- no --> R["Judge looks<br/>at 10 others"]
    P2 --> R
    R --> Z["summary.json<br/>evidence.json"]
```

| Question | Decision | Why |
|---|---|---|
| **What** do we draw? | covers with scenes | The model seems to draw scenes better than diagrams. |
| **How many** Jobs? | 4 groups of 50 | Each Job pays its own start, so never one Job per picture. |
| **When** does the judge look? | after the cancel | A waiting GPU costs money. |
| **Which** judge? | GLM-5.3-Flash | Nebius names it as the replacement, and it passed our test in [homework 2](../hw2/README.md). |
| **Where** is the proof? | in the bucket and in `evidence.json` | Fingerprints show that no saved picture has changed. |
| **How** is the money limited? | $3, 60 minutes, no start above $3 per hour, 15 minutes per Job | The limits stand in code. The last one also holds when the computer is off. |

The reason for each limit stands in [notebook 05, part C](05-factory-project.ipynb).

## Run it

**1. The free check.** It orders nothing. It tests the login, the bucket, the price and the judge:

```bash
git pull
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-project.ipynb
```

**2. The real run,** about 20 minutes. The command shows nothing until its end:

```bash
HW3_REAL=yes uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-project.ipynb
```

**3. Watch it** on the [Jobs page](https://console.nebius.com/serverless/job), or in a second terminal:

```bash
watch -n 10 nebius ai job list
```

First you see one Job, which ends as `CANCELLED`. That is the planned interruption. After a short pause for the judge, four
Jobs run at the same time.

**4. Save it.** First look that no Job is open:

```bash
nebius ai job list
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: our factory run"
git push origin homework
```

| What you see | What it means |
|---|---|
| an error | Run the same command again. It goes on where it was. |
| `stopped by the quality limit` | A real result and no error. Save it and look at the 10 pictures. |
| `Nothing started: a GPU hour costs ...` | The spot price is above $3. Nothing was ordered, so try again later. |
| `No clear price ...` | Look at the [live prices](https://nebius.com/spot-prices) and put `HW3_PRICE=<price>` before the command. |
| the computer goes off | Each Job ends by itself after 15 minutes. |

> [!IMPORTANT]
> After an error run the same command again. It goes on with the same run, and nothing is ordered, drawn or judged twice.

> [!CAUTION]
> At the end no Job may be open: `nebius ai job list`. Never commit `.env`. This repository is public.

## What was repaired

| Problem | Repair | Checked how |
|---|---|---|
| `google/gemma-3-27b-it is unavailable on this account`. Nebius [removed the model](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) on 21 December 2026 | Our notebook uses `zai-org/GLM-5.3-Flash`. The old name stays as a comment, and the files of the course are unchanged | the real model gave two right answers on 1 January 2027 |
| A judge could be wrong, and we would see it only after the first paid Job | The judge must first give two right answers about a known picture | same tests |
| The public price page refused our program: `HTTP Error 403: Forbidden` | The program says its name now. If the page still refuses, the Nebius CLI reads the same prices | tests with an imitated page and CLI, the next free check shows it |
| A busy judge (error 529) would stop the run | The same judge is asked again, for up to about 6 minutes | same tests |

> [!NOTE]
> The old model is also named in the files of [module 4](../../../../04-evaluation-observability-production/README.md). They need the
> same change before you use the judge there.

## What I learned

1. **The start is the price.** More than half of a Job with 13 pictures was waiting for the machine.
2. **Jobs at the same time save time, but no money.** Each one pays its own start.
3. **The saved picture is the checkpoint.** What is missing in the bucket is what must be ordered.
4. **`COMPLETED` does not mean good.** Several pictures in notebook 01 miss their gift (an AI's opinion).
5. **A model in the cloud can disappear.** Test the judge before you rent a GPU.
6. **A small sample saves money.** Ten pictures for $0.34 showed that 200 would be a waste.
7. **Do not order numbers from this model.** "Three houses" gave four.

## Still open

- [x] The new judge answers right.
- [x] The free check reads the price: $2.50 per hour on 1 January 2027.
- [x] The first real run and its four answers.
- [x] The first free check of notebook 06: 0 of 25 passed, because of the painted signature.
- [ ] The same free check with trimmed pictures.
- [ ] The second run with all 200.
- [ ] A short text for a post.

## Sources

| Source | Used for |
|---|---|
| [Homework 3](../../homework/03-batch-media-generation-at-scale/homework.md) | questions, rules, `summary.json` |
| [Lesson 3.1](../../../../03-batch-media-generation-at-scale/01-batch-jobs.md) | groups and Jobs at the same time |
| [Lesson 3.2](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md) | cancel, go on, fingerprints |
| [Lesson 3.3](../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md) | cost of an accepted picture |
| [Lesson 3.4](../../../../03-batch-media-generation-at-scale/04-run-limits.md) | limits |
| [Spot prices](https://nebius.com/spot-prices) | price of today |
| [GLM-5.3-Flash](https://nebius.com/models/zai-org/GLM-5.3-Flash.md) | price of the judge |
| [Removed models](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) | why the judge changed |
