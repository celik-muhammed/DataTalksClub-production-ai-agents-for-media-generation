# Homework 3: Factory Scale Challenge (my notes)

> Notes on [Homework 3](../../homework/03-batch-media-generation-at-scale/homework.md)
> and [Module 3](../../../../03-batch-media-generation-at-scale/README.md).
> Every number comes from a saved notebook output or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

> **Step by step:** [CHECKLIST.md](CHECKLIST.md) has the same as boxes to tick: how to make it, how to review it, and who does what, a person or an AI.

## Contents

- [TL;DR](#tldr)
- [My answers](#my-answers)
- [The files](#the-files)
- [Verified by a second run](#verified-by-a-second-run)
- [What the course notebooks showed](#what-the-course-notebooks-showed)
- [The homework run](#the-homework-run)
- [Run it](#run-it)
- [Troubleshooting](#troubleshooting)
- [What was repaired](#what-was-repaired)
- [What I learned](#what-i-learned)
- [Still open](#still-open)
- [Sources](#sources)

## TL;DR

> [!IMPORTANT]
> **The notebook for the homework is [`05-factory-course.ipynb`](05-factory-course.ipynb).** `01` to `04` are the lessons, and
> this folder holds only what the homework needs. Our own notebooks 06 to 08 are optional and stand in [`hw3-learn-media`](../hw3-learn-media/README.md).

- **What:** 200 pictures, drawn by several Spot Jobs at the same time. One Job is interrupted on purpose, and nothing may
  be drawn twice.
- **State: done on 1 January 2027.** All 200 orders have a picture, after 19.70 minutes and for about $1.55. 4 Jobs
  worked at the same time, and nothing was drawn twice. 11 of 20 judged pictures passed.
- **Verified:** the [run before it](#verified-by-a-second-run) gave the same 200 pictures, byte for byte. This folder keeps the newest run.
- **Before that,** our own study cards were [stopped by our quality limit](../hw3-learn-media/README.md#what-the-sample-showed-notebook-06) after 10 pictures.
- **Main lesson:** the start is the price. One picture took about 400 s, 25 pictures in two Jobs about 7 minutes.
- **The judge changed:** Nebius removed the course's judge on 21 December, see [below](#what-was-repaired).

## My answers

The form closed on 22 December, so these answers are practice. All three homeworks on one page: [ANSWERS.md](../ANSWERS.md).

| # | Question | Field in [`summary.json`](runs/hw3-course-2-7469c71d0c3a/summary.json) | **Answer: notebook 05** | [Sample](../hw3-learn-media/README.md#what-the-sample-showed-notebook-06), stopped |
|---|---|---|---|---|
| 1 | Minutes from the first order to the end | `actual_wall_min` | **19.70** | 10.01 |
| 2 | Most Spot Jobs at the same time | `peak_parallel_jobs` | **4** | 1 |
| 3 | Whole cost with recovery and judge | `total_cost_usd` | **$1.5512** | $0.3446 |
| 4 | Pictures drawn again | `regenerated_count` | **0** | 0 |

The cost is an estimate: the time of each Job from its order to its end, at $2.50 per hour, plus $0.0146 for the judge. The
proof is in [`evidence.json`](runs/hw3-course-2-7469c71d0c3a/evidence.json). The sample has its own
[`summary.json`](../hw3-learn-media/runs/hw3-covers-1-dc024968f588/summary.json) and [`evidence.json`](../hw3-learn-media/runs/hw3-covers-1-dc024968f588/evidence.json).

## The files

| File | What it does | GPU | State |
|---|---|---|---|
| [`01-batch-jobs.ipynb`](01-batch-jobs.ipynb) | the course: one Job, then two at the same time | paid | ✅ real run |
| [`02-spot-resume.ipynb`](02-spot-resume.ipynb) | the course: cancel a Job and go on | paid | ✅ real run |
| [`03-batch-costs.ipynb`](03-batch-costs.ipynb) | the course: how many orders per Job? | free | ✅ recorded example |
| [`04-run-limits.ipynb`](04-run-limits.ipynb) | the course: stop when too few pictures pass | free | ✅ recorded example |
| [`05-factory-course.ipynb`](05-factory-course.ipynb) | **the homework**: the 200 orders of the course | paid with `HW3_REAL=yes` | ✅ two full runs, all 200 pictures |
| [`ledger.py`](ledger.py) | time, cost and limits of a run, also for the notebooks in `hw3-learn-media` | | tested with all |
| [`factory.py`](factory.py) | the steps, the limits, the judge and the proof | | tests in [`test_factory.py`](test_factory.py) |
| [`orders.py`](orders.py), [`orders.csv`](orders.csv) | the 200 orders | | tests in [`test_orders.py`](test_orders.py) |

## Verified by a second run

Notebook 05 ran two times on 1 January 2027 with different names, so everything was ordered and drawn again. The answers above are from the second,
newest run. The first one is in the [history of Git](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/aa4a4d3/cohorts/2026/00-homework/hw3/runs/hw3-course-1-f491fec28dde) ([`summary.json`](runs/hw3-course-2-7469c71d0c3a/summary.json), [`evidence.json`](runs/hw3-course-2-7469c71d0c3a/evidence.json)):

| Evidence | First run | Second run | Result |
|---|---|---|---|
| 1. Minutes | 20.62 | 19.70 | ✅ 4% less |
| 2. Jobs at the same time | 4 | 4 | ✅ equal |
| 3. Cost | $1.5486 | $1.5512 | ✅ nearly the same |
| 4. Drawn again | 0 | 0 | ✅ equal |
| 200 pictures | | | ✅ all byte-identical |
| Judge, 20 pictures | 11 passed | 11 passed | ⚠️ the same number, but 4 verdicts changed |

**The pictures are repeatable, the judge is not.** `k02` and `k74` changed from `PASS` to `RETRY`, and `k158` and `k179` from
`RETRY` to `PASS`, although the files are the same. So a pass rate from one look can be different next time.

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

## The homework run

### The orders of the course (notebook 05)

Decided by the owner on 1 January 2027. [Notebook 05](05-factory-course.ipynb) uses the course's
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
checklist stays as strict as it was, and the drawn picture stays unchanged in the bucket. The next free check showed that it
is enough.

**The second look, with trimmed pictures: 12 of 25 passed, and 7 of the first 10.** So the paid run could start.

### What the full run showed

![The 20 pictures that the judge saw](runs/hw3-course-2-7469c71d0c3a/judged.jpg)

| Job | Pictures | Waited for the start | Worked |
|---|---:|---:|---:|
| group 1, cancelled by us | 10 | 211 s | 279 s, with the pause and the cancel |
| rest of group 1 | 40 | 210 s | 210 s |
| group 2 | 50 | 211 s | 218 s |
| group 3 | 50 | 220 s | 220 s |
| group 4 | 50 | 214 s | 220 s |

The same as a picture. Time in minutes and seconds since the first order:

```mermaid
gantt
    dateFormat HH:mm:ss
    axisFormat %M:%S
    title 5 Jobs of the newest run
    section group 1
    wait for the GPU :done, t1, 00:00:00, 00:03:31
    draw 10, then we cancel :crit, t2, 00:03:31, 00:08:10
    section rest of 1
    wait :done, t3, 00:09:51, 00:13:20
    draw the missing 40 :active, t4, 00:13:20, 00:16:50
    section group 2
    wait :done, t5, 00:09:58, 00:13:29
    draw 50 :active, t6, 00:13:29, 00:17:07
    section group 3
    wait :done, t7, 00:10:04, 00:13:44
    draw 50 :active, t8, 00:13:44, 00:17:24
    section group 4
    wait :done, t9, 00:10:12, 00:13:46
    draw 50 :active, t10, 00:13:46, 00:17:26
```

Between 8:10 and 9:51 no GPU runs: the judge looks at the first 10 pictures.

- **Nearly half of the GPU cost was waiting:** 1,066 of 2,213 seconds passed before a Job started.
- **The interruption worked.** 10 pictures were saved, the next Job drew only the other 40, and the 10 files are unchanged.
- **11 of 20 judged pictures passed** (55%): 6 of the first 10, and 5 of the second 10. The other 180 were not judged.

**Is the judge right?** Look at the same 20 pictures yourself. The page shows the judge's answer and reason only after yours, and at the
end the terminal shows how often you agree. It costs $0. The first line loads the pictures from your bucket, and the second one opens the page:

```bash
bash cohorts/2026/00-homework/rerun.sh hw4/01
bash cohorts/2026/00-homework/rerun.sh label hw3
```

**Not sure?** A button shows the suggestion of another AI: its answer, its reason and the place in the picture. Then the note says "After the AI's proposal", and the
comparison at the end counts your own answers separately. These suggestions are in `proposal.csv`. They are an opinion, and the AI that wrote them had read the judge's verdicts
before. So only your own answers can test the judge.

**Result on 1 January 2027:** judge and labels agree on 17 of 20 pictures. The owner looked at all 20, but took each answer over from the AI's suggestion. So this is **not** an
independent test by a person. The three differences are still useful:

| Picture | Label | Judge | What we learn |
|---|---|---|---|
| `k02`, wooden train | PASS | RETRY | The judge took the lamps of the train for a face. Our rule "no faces" does not say what counts as a face |
| `k11`, sled | RETRY | PASS | The judge did not see marks like a written name on the side |
| `k179`, fairy wand | RETRY | PASS | The same file as `k74`, which the judge refused. It contradicts itself |

The answers are in [`labels.csv`](labels.csv).

- **200 orders are only 89 different pictures.** The course's list has 89 different gifts. Orders with the same gift have the
  same prompt, and Sana drew exactly the same file for them.
- **The judge contradicted itself.** `k74` and `k179` are the same file with the same checklist. One got `RETRY` and the other
  `PASS`, and in the first run it was the other way round. So one look is not enough for a hard decision. In [homework 2](../hw2/README.md) we ask three times.

All 200 pictures: [`all.jpg`](runs/hw3-course-2-7469c71d0c3a/all.jpg)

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

**Three things differ from the course:**

1. **The judge** is `zai-org/GLM-5.3-Flash`, because Nebius removed the course's model. Its instructions, its checklist and the
   form of its answer are the course's.
2. **The cut of 7%** on the right and at the bottom, where Sana paints a signature. Only the judge and the reader see the
   trimmed copy, the drawn picture stays as it is in the bucket.
3. **The list.** The homework page starts from [`examples/mediafactory/data/kids.csv`](../../../../examples/mediafactory/data/kids.csv) and wants you to
   write the three texts. We took the [list of module 1](../../../../01-consistent-media-generation-on-serverless-gpus/assets/kids.csv), where the
   course has already written them. It has the same 200 IDs and names, but from `k25` on most ages and gifts are different.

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

**Why is nothing drawn twice?** The bucket is the memory, not the program:

```mermaid
sequenceDiagram
    participant N as Notebook
    participant J as Job
    participant B as Bucket
    N->>J: group 1, 50 orders
    loop until we cancel
        J->>B: save one complete PNG
    end
    N->>B: 10 pictures are there
    N->>J: cancel, and wait until it has stopped
    N->>B: which of the 50 are complete? Keep their fingerprints
    N->>J: new Job with only the 40 missing orders
    J->>B: save 40 pictures
    N->>B: are the first 10 still the same files? yes, 0 drawn again
```

| Question | Decision | Why |
|---|---|---|
| **What** do we draw? | the course's 200 orders, one gift in each picture | Nothing to count. Our own scenes had failed in the [sample](../hw3-learn-media/README.md#what-the-sample-showed-notebook-06). |
| **How many** Jobs? | 4 groups of 50 | Each Job pays its own start, so never one Job per picture. |
| **When** does the judge look? | after the cancel | A waiting GPU costs money. |
| **Which** judge? | GLM-5.3-Flash | Nebius names it as the replacement, and it passed our test in [homework 2](../hw2/README.md). |
| **Where** is the proof? | in the bucket and in `evidence.json` | Fingerprints show that no saved picture has changed. |
| **How** is the money limited? | $3, 60 minutes, no start above $3 per hour, 15 minutes per Job | The limits stand in code. The last one also holds when the computer is off. |

The reason for each limit stands in [notebook 05, part C](05-factory-course.ipynb#limits).

## Run it

### The homework, notebook 05

**1. The free check.** It orders nothing. It tests the login, the bucket, the price and the judge:

```bash
git pull
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-course.ipynb
```

**2. The real run,** about 20 minutes and $1.55. It needs a new name each time. With an old name it only shows the finished run.
The command shows nothing until its end:

```bash
HW3_RUN=hw3-course-3 HW3_REAL=yes uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-course.ipynb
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

> [!IMPORTANT]
> After an error run the same command again. It goes on with the same run, and nothing is ordered, drawn or judged twice.
> What each message means is in [Troubleshooting](#troubleshooting).

> [!CAUTION]
> At the end no Job may be open: `nebius ai job list`. Never commit `.env`. This repository is public.

## Troubleshooting

### Log in again

The login at Nebius ends after some time. Then you see `Log in again in a terminal: nebius iam whoami --no-browser`.
Nothing was ordered and nothing was paid. In a terminal of the same container:

```bash
nebius iam whoami --no-browser   # open the link that it prints, and log in
```

When it prints your account, start the same command again. If the browser cannot open the last page, look at
[the login in a container](../../../../.devcontainer/README.md#log-in-again).

### Other messages

| What you see | Why | What to do |
|---|---|---|
| any error in the middle of a run | All open Jobs are cancelled. What is in the bucket stays. | Run the same command again. It goes on where it was. |
| `This run is over, nothing is ordered` | This run name is finished. | Nothing, if you only want to read it. For a new run use a new name, such as `HW3_RUN=hw3-course-3`. |
| `stopped by the quality limit`, `quality: ...` or `stopped by the limit of ...` | A limit for quality, time or money has stopped the run. A real result and no error. | Save it and look at the first pictures or recordings. |
| `Nothing started: a GPU hour costs ...` | The spot price is above our limit. Nothing was ordered. | Try again later. |
| `No clear price ...` | The price page and the Nebius CLI gave no single price. For the L40S of the films this was a mistake of ours until 1 January 2027: its price is fixed, so it is in no live list. Then `git pull` is enough. | Look at the [live prices](https://nebius.com/spot-prices) and put `HW3_PRICE=<price>` before the command. |
| `Not started: too few of the saved pictures passed` | The free check says that the paid run would stop. Only in notebook 05. | Look at the pictures first. Nothing was paid. |
| `has other rules or texts. Choose a new run name.` | The policy or the texts changed after this run began. | Put `HW3_RUN=<new name>` before the command. Recordings that are still right are used again. |
| the computer goes off | The cloud does not notice it. | Each Job ends by itself at its time limit. Look at `nebius ai job list`, then run the same command again. |

Problems with the setup, the bucket or Git: [troubleshooting of all homeworks](../README.md#troubleshooting).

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
8. **Do not weaken the check, repair the picture.** A cut of 7% took the pass rate of 25 pictures from 0 to 48%.
9. **Look for equal orders first.** 89 pictures would have been enough for these 200 orders.
10. **One look of a judge can be luck.** Between our two runs 4 of 20 verdicts changed for the same files.

## Still open

- [x] The new judge answers right.
- [x] The free check reads the price: $2.50 per hour on 1 January 2027.
- [x] The first real run and its four answers.
- [x] The first free check of notebook 05: 0 of 25 passed, because of the painted signature.
- [x] The same free check with trimmed pictures: 12 of 25 passed.
- [x] The full run with all 200, and a second one to verify it.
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
