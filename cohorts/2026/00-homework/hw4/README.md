# Module 4: can this factory be used for real? (my notes)

> Notes on [module 4](../../../../04-evaluation-observability-production/README.md), the last module of the course. **Module 4 has no homework**, so there is no form, no score and no
> deadline. We repeat its lessons with our own run of [homework 3](../hw3/README.md), because the projects need them.
> Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results of all homeworks, the decisions with their reasons, and what the next projects can take.

> **Step by step:** [CHECKLIST.md](CHECKLIST.md) has the same as boxes to tick: how to make it, how to review it, and who does what, a person or an AI.

## Contents

- [TL;DR](#tldr)
- [What the run showed](#what-the-run-showed)
- [The big picture](#the-big-picture)
- [Run it](#run-it)
- [4.1 Can we trust the judge?](#41-can-we-trust-the-judge)
- [4.2 A style of our own, only read](#42-a-style-of-our-own-only-read)
- [4.3 Where did time and money go?](#43-where-did-time-and-money-go)
- [4.4 Go or no-go?](#44-go-or-no-go)
- [How this makes the next pictures better](#how-this-makes-the-next-pictures-better)
- [What is different from the course](#what-is-different-from-the-course)
- [The files](#the-files)
- [Troubleshooting](#troubleshooting)
- [What it cannot show](#what-it-cannot-show)
- [Sources](#sources)

## TL;DR

- **Question:** homework 3 made 200 pictures. May we give them to real people?
- **Way:** a person checks the judge, the judge checks all pictures, every picture gets a diary, and three goals decide.
- **Cost:** no GPU. The judge looked at 180 more pictures for $0.12 (the estimate was $0.13). All other steps are free.
- **Answer:** **no-go.** 102 of 200 pictures passed (51%), and the goal is 90%. The course's own example
  [ended with no-go](../../../../04-evaluation-observability-production/04-production-readiness.md) too. [What the run showed](#what-the-run-showed).
- **State:** ✅ all three notebooks ran for real on 1 January 2027. 🟡 One proof is weak: the 10 labels are the answers of an AI that the owner took over. So we do not know yet how often the
  judge agrees with a **person**. The same is true for the [20 labels of homework 3](../hw3/README.md).
- **The same steps for our own recordings:** [hw4-learn-media](../hw4-learn-media/README.md), with another result.

## What the run showed

Our own run on 1 January 2027, with the 200 pictures of homework 3:

| Goal | Limit | Result | |
|---|---|---|---|
| Success rate | at least 0.90 | 0.51, 102 of 200 | ❌ |
| p95 time per picture | at most 60 s | 0.951 s | ✅ |
| Cost per accepted picture | at most $0.012 | $0.016383 | ❌ |

- **Both red goals have one cause: too few pictures pass.** The run cost $1.6711. With the same cost, 140 accepted pictures (70%) would reach the cost goal, and 180 (90%) would
  cost $0.0093 each.
- **Drawing again does not help.** The 200 orders are 89 gifts. 37 gifts always passed, 38 never passed, and 14 passed sometimes. The same prompt gives the same picture, so the prompt or the model must
  change for those 38. They are in [`gifts.json`](runs/hw3-course-2-7469c71d0c3a/gifts.json) with the reason.
- **The judge contradicts itself.** It saw 52 pictures more than once, and 14 of them got different verdicts. One look is not enough: ask three times.
- **The start is the price.** 84.3% of the cost is start, loading, waiting and the stopped Job. Drawing is 7.3% and the judge is 8.0%.
- **Labels and judge agree on 9 of 10.** The judge passed the board game `k124`, and the label refuses it because of marks like letters. All 10 labels came after the proposal of an AI,
  so this compares two AIs.
- **Four of the five questions are green.** Red is the mark for AI pictures.

Everything is in [`capstone_brief.md`](runs/hw3-course-2-7469c71d0c3a/capstone_brief.md), the one page that our projects can copy.

## The big picture

Each step uses the result of the step before:

```mermaid
flowchart TD
    H["Homework 3<br/>200 pictures, 20 verdicts"] --> L["4.1 You label 10 pictures,<br/>before the judge sees them"]
    L --> J["The judge looks at all<br/>that have no verdict"]
    J --> A["Agreement<br/>of you and the judge"]
    J --> G["Gifts that the model<br/>cannot draw"]
    J --> T["4.3 One diary for each picture<br/>time, cost, verdict"]
    T --> N["Success rate, time,<br/>cost per accepted picture"]
    N --> D{"4.4 Goals reached?<br/>Five rows green?"}
    A --> D
    D -- yes --> Y["Go"]
    D -- no --> X["No-go: what to repair first"]
    G --> X
```

**Words**

| Word | Meaning |
|---|---|
| Label | what a person says about a picture: `PASS` or `RETRY` |
| Golden set | the pictures with labels. They test the judge |
| Agreement | how often judge and person say the same |
| Trace | the diary of one picture: each step with time, cost and result |
| p95 | 95 of 100 pictures are faster than this |
| SLO | a goal with a number, written down before we look at the result |

## Run it

Everything runs on your computer, in the main folder of this repository. Git saves the results after each step.

**Step 1, free.** It loads the 200 pictures from your bucket and shows the 10 pictures for you. You must be [logged in to Nebius](../README.md#05-log-in-to-nebius):

```bash
bash cohorts/2026/00-homework/rerun.sh hw4/01
```

**Step 2, you, free.** Look at the 10 pictures and press `PASS` or `RETRY`:

```bash
bash cohorts/2026/00-homework/rerun.sh label
```

The terminal shows an address. Open it in your browser. Each answer is saved at once, and the keys `P`, `R` and the arrows work too. **Finish** saves your labels on GitHub.
You can stop after some pictures and start the same command again later.

- **Jupyter runs in plain Docker?** Only port 8888 is open there. Stop Jupyter and put `--host 0.0.0.0 --port 8888` behind the command.
- **By hand:** look at section 2 of [`01-media-quality.ipynb`](01-media-quality.ipynb), and write into the columns `original_brief` and `note` of [`labels.csv`](labels.csv). Leave `content` and `style` empty.
- **An AI has looked at the pictures too,** without knowing any verdict. Its opinion is in `proposal.csv`. The page shows its answer, its reason and the place in the picture **after** your answer, or earlier with a button.
  Then the note says "After the AI's proposal", because you are not independent any more. So decide first if you can.
- **No time at all?** Put `--take-proposal` behind the command. Then the AI's opinion is used for everything that is open. Each note says so, and the result is only the agreement of two AIs. It
  does not show that a person trusts the judge.

**Do homework 2 and 3 need such labels too?**

| Folder | Is a person's decision needed? |
|---|---|
| `hw2` | No. The course gives the right answers for its pictures |
| `hw3` | **Useful.** These 10 pictures come from its run, but its judge has never seen them. [The same page](../hw3/README.md) shows the 20 pictures that it has judged, so you can test the judge |
| `hw2-learn-media` | Done for its 4 pictures, but not blind. An AI proposed the answers and the owner confirmed them |
| `hw3-learn-media` | **Yes.** 20 recordings measure how often the listening model is wrong: [the same page with sound](../hw3-learn-media/README.md) |

**Step 3, about $0.13 (estimate), no GPU.** Without your 10 labels it refuses to start:

```bash
bash cohorts/2026/00-homework/rerun.sh hw4/01 real
```

**Step 4, free, no login:**

```bash
bash cohorts/2026/00-homework/rerun.sh hw4/02
bash cohorts/2026/00-homework/rerun.sh hw4/03
```

**Look at the traces in your browser,** if you want. Open http://127.0.0.1:5000, choose the experiment with the name of the run, and set the time to **All time**. `Ctrl+C` stops it:

```bash
uv run --extra tracing mlflow server --backend-store-uri sqlite:///out/hw4/mlflow.db --port 5000
```

## 4.1 Can we trust the judge?

[Lesson](../../../../04-evaluation-observability-production/01-evaluating-media-quality.md) · [our notebook](01-media-quality.ipynb)

A judge that is wrong makes every other number wrong. So a person checks it first, on pictures that it has not seen:

```mermaid
sequenceDiagram
    participant P as Person
    participant C as Code
    participant J as Judge
    C->>P: 10 pictures, drawn by chance
    P->>C: 10 labels
    Note over C: without 10 labels it stops here
    C->>J: these 10 and all others without a verdict
    J->>C: PASS or RETRY, with a reason
    C->>P: where do we disagree?
```

| | The judge says PASS | The judge says RETRY |
|---|---|---|
| **You say PASS** | fine | a good picture is drawn again, this costs a little |
| **You say RETRY** | **a wrong picture reaches people, this is the worse mistake** | fine |

**Two numbers that are easy to mix up:** *agreement* says how good the judge is. The *pass rate* says how good the pictures are. So they use different pictures.

## 4.2 A style of our own, only read

[Lesson](../../../../04-evaluation-observability-production/02-fine-tune-style.md), optional in the course.

One can train a small addition to the picture model, a LoRA, so that all pictures have the same style. The course did it and then **did not use it**: the addition changed every picture, but missing details
stayed missing, and drawing took 29% longer. Its limit was 20%. We do not train, because no project of ours needs it, and a run would cost money.

**What we take from it:** write the limit down *before* the experiment. Then the number decides and not the wish.

## 4.3 Where did time and money go?

[Lesson](../../../../04-evaluation-observability-production/03-tracing-mlflow.md) · [our notebook](02-tracing-mlflow.ipynb)

| Number | How | Trap |
|---|---|---|
| Success rate | accepted pictures ÷ all pictures | a picture without a verdict is **not** accepted. So all 200 must be judged |
| Time per picture, p95 | text and image in the worker | the start of the Job is not in it. The 10 pictures of the interrupted Job have no times |
| Cost per accepted picture | the whole cost ÷ accepted pictures | refused pictures, the start and the interrupted Job are paid too |

The course's file has an example price of $0.85 per GPU hour. Our run cost **$2.50** per hour, so we use that. Otherwise the single steps would look three times cheaper than they were.

## 4.4 Go or no-go?

[Lesson](../../../../04-evaluation-observability-production/04-production-readiness.md) · [our notebook](03-production-readiness.ipynb)

| Goal of the course | Limit |
|---|---|
| Success rate | at least 0.90 |
| p95 time per picture | at most 60 s |
| Cost per accepted picture | at most $0.012 |

Then five questions, each with a proof: does a stopped run go on, what stops a wrong picture, can a mistake cost too much, may we use the models, and are the pictures marked as made by AI?
Our pictures have no mark, so this row is red. Since 2 August 2026 [the EU asks for one](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force).

We do not change the goals after we have seen the numbers.

## How this makes the next pictures better

The lessons only measure. This is how we use the measurement:

```mermaid
flowchart LR
    F["A gift fails"] --> Q{"How often?"}
    Q -- "always" --> A["Change the prompt or the model.<br/>The same words give the same picture"]
    Q -- "sometimes" --> B{"Same picture file,<br/>different verdicts?"}
    B -- yes --> C["The judge is not sure:<br/>ask three times"]
    B -- no --> E["Draw again<br/>with another seed"]
```

- **Which gifts fail?** Section 6 of notebook 01 lists them with the reason of the judge, and saves `gifts.json`.
- **Is it the picture or the judge?** The 200 orders are only 89 different pictures, so the judge sees many files more than once. Different verdicts for the same file are a mistake of the judge.
- **What costs the most?** Section 4 of notebook 02 shows if the start, the drawing or the judge is the biggest part.
- **For our three projects:** the page `capstone_brief.md` is the pattern. Each project needs its own labels, traces and goals, and a mark in each file.

## What is different from the course

| The course | Here | Why |
|---|---|---|
| judge `google/gemma-3-27b-it` | `zai-org/GLM-5.3-Flash` | Nebius [removed the old one](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) on 21 December. It is the judge of our homework 3 |
| 5 labels, pictures of the course | 10 labels, our own pictures | the saved verdicts of the course belong to the removed judge |
| `judge_live.py --all` | `judge_rest` in `own_run.py` | the same checklist as homework 3, a limit of $0.50, and a verdict is never paid twice |
| MLflow on a small rented computer | MLflow in one file on your computer | free, and nothing must be stopped afterwards |
| example prices | the prices of our run | the numbers must be ours |

All measuring is done by the course's own files, and none of them was changed.

## The files

| File | What it does | Cost | State |
|---|---|---|---|
| [`01-media-quality.ipynb`](01-media-quality.ipynb) | lesson 4.1: labels, judge, agreement, gifts that fail | $0.12, only with `real` | ✅ 1 January 2027 |
| [`02-tracing-mlflow.ipynb`](02-tracing-mlflow.ipynb) | lesson 4.3: traces and the three numbers | free | ✅ 1 January 2027 |
| [`03-production-readiness.ipynb`](03-production-readiness.ipynb) | lesson 4.4: goals, checklist, decision, brief | free | ✅ 1 January 2027, no-go |
| [`own_run.py`](own_run.py) | brings our run into the form of module 4 | | tests in [`test_own_run.py`](test_own_run.py) |
| [`label.py`](label.py), [`label.html`](label.html) | the page for your labels. It can show pictures, recordings and videos, so other projects can use it | free | tests in [`test_label.py`](test_label.py) |
| `proposal.csv` | the opinion of an AI. Open it only after your own labels | | written on 1 January 2027 |
| [`labels.csv`](labels.csv) | 10 labels | | ✅ written, all after the proposal of the AI |
| `runs/<run>/` | all results, for Git | | made by steps 3 and 4 |

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| `First write your labels into hw4/labels.csv` | The judge may not see the pictures before you | Write `PASS` or `RETRY` for the named pictures, save, run again |
| `These pictures are not on this computer yet` | Step 1 has not run here | Run step 1, it is free |
| `Open the address that the terminal shows, with its key` | The address is old or not complete | Each start has a new key. Copy the whole address from the terminal |
| `Port 8765 is not free` | The page is still open in another terminal | Finish it there, or put `--port 8766` behind the command |
| `use PASS, RETRY, or leave it blank` | Another word is in `labels.csv` | Correct it. Small letters are fine |
| `These labels are for different inputs` | `id` or `input_hash` was changed | Get the file back: `git checkout -- cohorts/2026/00-homework/hw4/labels.csv`. Labels that were not in Git are then gone, so copy them first |
| `... pictures have a verdict. First: ...` | Notebook 01 was not run for real | Run the command in the message |
| `this is not the picture of homework 3` | The file in the bucket has changed | Nothing is judged. Tell us, do not delete anything |
| `Stopped by the limit of $0.5` | The judge was more expensive than expected | What was paid is saved. Look at the price of the model before you go on |
| `The judge is busy, asking again` | Too many people use the model | Wait, it goes on by itself |
| The page of MLflow does not open in Docker | Only port 8888 is open there | Stop Jupyter, use `--host 0.0.0.0 --port 8888`, open http://127.0.0.1:8888 |

## What it cannot show

- **Ten labels are few.** One different answer changes the agreement by 10 points.
- **One person is not all people.** Another person may label differently.
- **The pictures are Christmas cards, not our subject.** A judge that is good here may be bad for plots about machine learning. Each project tests its own judge again.
- **Nobody measured how long the judge needs,** so its time is missing in the traces.

## Sources

| Source | For |
|---|---|
| [Module 4 of the course](../../../../04-evaluation-observability-production/README.md) | all four lessons |
| [Project guide](../../projects/capstone.md) | what a Capstone must show: labels, traces, SLO |
| [MLflow: tracing](https://mlflow.org/docs/latest/genai/tracing/) | how traces work |
| [Model card of Sana](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers), [of GLM-5.3-Flash](https://huggingface.co/zai-org/GLM-5.3-Flash) | licences, read on 1 January 2027 |
| [Nebius: removed models](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) | why the judge is another one |
| [Goodwin: Article 50 is in force](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force) | the mark for AI pictures, a summary by a law firm |
