# Homework 1: GPU Media Worker (my notes)

> Notes on [Homework 1](../../homework/01-consistent-media-generation-on-serverless-gpus/homework.md)
> and [Module 1](../../../../01-consistent-media-generation-on-serverless-gpus/README.md).
> Every number comes from a file in this repository or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2026-12-31.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

> **Step by step:** [CHECKLIST.md](CHECKLIST.md) has the same as boxes to tick: how to make it, how to review it, and who does what, a person or an AI.

## Contents

- [TL;DR](#tldr)
- [My answers](#my-answers)
- [Run it again](#run-it-again)
- [Troubleshooting](#troubleshooting)
- [How it works](#how-it-works)
- [The numbers](#the-numbers)
- [What I learned](#what-i-learned)
- [Look at the pictures](#look-at-the-pictures)
- [Warnings](#warnings)
- [Still open](#still-open)
- [What came of it](#what-came-of-it)
- [Sources](#sources)

## TL;DR

- **What:** 10 whiteboard-style pictures of machine-learning topics, made in one run with Sana on a rented GPU.
- **Speed:** the median is **1.84 s** per picture. The first one took 5.80 s, because the model warms up.
- **Cost:** about **$0.0004** per picture when one run makes 1000 of them.
- **Start:** **193.97 s** from the order until the model answers. With ten pictures, that is most of the cost.
- **Same seed, same picture:** five runs gave byte-identical files, the last two on new Endpoints. This folder keeps the newest run.
- **Main lesson:** the pictures were fast and cheap, but **none shows its topic correctly** (an AI's opinion, please look yourself).
- **Corrected:** the startup time of 22 December (26.69 s) was wrong, see [below](#the-old-startup-time-was-too-low).

![Decision tree picture](runs/20270101T000815Z/01-decision-trees.png)

## My answers

From [`answers.json`](runs/20270101T000815Z/answers.json) of the newest run, 1 January 2027, 00:08 UTC.
The run before it [gave nearly the same](#verified-by-a-second-run).

| # | Question | Answer | Check |
|---|---|---|---|
| 1 | Idea | Cover pictures for the topics of my study site Learn-AI | fits |
| 2 | Model | Sana 1.6B, [`Efficient-Large-Model/Sana_1600M_1024px_diffusers`](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers) | the Endpoint reported this model |
| 3 | Modality | Image | fits |
| 4 | How it ran | Endpoint | fits |
| 5 | GPU | L40S, preemptible, `1gpu-8vcpu-32gb` | the code ordered exactly this machine |
| 6 | Median time | 1.84 s | 1.86 s in the run before, 1.87 s on 22 December |
| 7 | Cost at N = 1000 | $0.000423 | $0.000428 in the run before. $0.000396 on 22 December, with the wrong startup time |

> [!NOTE]
> The form accepts any honest answer about your own run. A full score says that the form is complete, not that the pictures are good.

## Run it again

The [notebook](hw1-gpu-media-worker.ipynb) orders the GPU, measures, and deletes the GPU by itself. The newest run
took about 5 minutes and cost at most $0.068.

The [helper](../README.md#quick-rerun) gets the newest files, runs the notebook, shows what is still running, and saves the result on GitHub:

```bash
bash cohorts/2026/00-homework/rerun.sh hw1 real
```

The same without the helper:

```bash
git pull
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw1/hw1-gpu-media-worker.ipynb
nebius ai endpoint list    # no hw1-sana-... may be left
git add cohorts/2026/00-homework/hw1
git commit -m "HW1: run again to verify"
git push origin homework
```

Each run gets its own folder in `runs/`, and the notebook compares it with the run before. We keep only the newest folder:
when you have compared them, [delete the old one](../README.md#only-the-newest-run-is-kept) and put the new numbers into this page.

### Verified by a second run

The same notebook ran two times on 1 January 2027, each time with a new GPU. The second run is the one in this folder ([`metrics.json`](runs/20270101T000815Z/metrics.json), [`answers.json`](runs/20270101T000815Z/answers.json)).
The first one is in the [history of Git](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/aa4a4d3/cohorts/2026/00-homework/hw1/runs):

| Evidence | First run | Second run | Result |
|---|---|---|---|
| 10 pictures | as on 22 December | as on 22 December | ✅ byte-identical |
| Question 6, median | 1.86 s | 1.84 s | ✅ nearly the same |
| Question 7, cost at N = 1000 | $0.000428 | $0.000423 | ✅ nearly the same |
| Start and loading | 188.55 s | 193.97 s | ✅ 3% longer, it depends on Nebius |
| Whole run | 305.5 s, at most $0.064 | 324.6 s, at most $0.068 | ✅ GPU deleted at the end |

**What changed since 22 December:**

| What | Before | Now |
|---|---|---|
| Start of the clock | a person pressed two buttons | the same code orders the GPU and starts the clock |
| Endpoint | created and stopped by hand | created by code, deleted also after an error |
| Address and token | copied into `code/.env` | not needed, the code gets them |
| GPU | typed by hand | exactly the machine that the code orders |
| Prompts, seed, settings | | unchanged, so the pictures can be compared with 22 December |

**What is it doing?** The [Endpoints page](https://console.nebius.com/serverless/endpoint) of the console shows `hw1-sana-...`. In a second terminal:

```bash
watch -n 10 nebius ai endpoint list
```

- **No L40S is free:** the notebook gives up after 20 minutes and deletes the order. Try again later, or use an H100 with
  today's price from [live spot prices](https://nebius.com/spot-prices): put `HW1_GPU=h100 HW1_PRICE=<price>` before the command.
- **The computer was closed during the run:** the Endpoint can stay and cost money. Check with `nebius ai endpoint list`, and
  delete it with `nebius ai endpoint delete --id <id>`.

The code is in [`gpu_run.py`](gpu_run.py), with 11 tests in [`test_gpu_run.py`](test_gpu_run.py).

## Troubleshooting

### Log in again

The login at Nebius ends after some time. Then you see `AssertionError: Log in again in a terminal: ...`.
Nothing was ordered and nothing was paid. In a terminal of the same container:

```bash
nebius iam whoami --no-browser   # open the link that it prints, and log in
```

When it prints your account, start the notebook again. If the browser cannot open the last page, look at
[the login in a container](../../../../.devcontainer/README.md#log-in-again).

### Other messages

| What you see | Why | What to do |
|---|---|---|
| `The Endpoint is ... Maybe no l40s is free now.` | No machine was free, or Nebius took it back. The notebook has deleted its Endpoint. | Run it again later. Or use the other GPU: put `HW1_GPU=h100 HW1_PRICE=<price>` before the command, with the [price of today](https://nebius.com/prices). |
| `An Endpoint of an earlier run is still there` | An earlier run was stopped hard, for example the computer went off. It may cost money. | Delete the Endpoint that the message names. It begins with `hw1-sana-`. Your other Endpoints are not meant. |
| `STILL THERE, it may cost money` | Nebius did not delete the Endpoint in time. | Look at the [Endpoints page](https://console.nebius.com/serverless/endpoint) and delete it there. |
| `and the model never answered` | The machine ran, but the model did not start. The Endpoint is deleted. | Run it again. |

Problems with the setup, the bucket or Git: [troubleshooting of all homeworks](../README.md#troubleshooting).

## How it works

```mermaid
flowchart LR
    P["10 topics<br/>+ one shared style"] --> N["Notebook<br/>orders the GPU"]
    N -->|"prompt, seed 7, 512 x 512"| E["Endpoint<br/>Sana on an L40S"]
    E -->|"picture"| N
    N --> R["runs/time/<br/>10 PNG files"]
    N --> M["metrics.json<br/>times, settings, file hashes"]
    M --> A["answers.json<br/>median and cost"]
    N -.->|"last step, always"| S["Delete the Endpoint"]
```

| Question | Decision | Why |
|---|---|---|
| **What** model? | Sana | The homework calls it the easiest path. It fits on an L40S. |
| **Where** does it run? | An Endpoint in `eu-north1` | My laptop only sends requests, so it needs no big GPU. |
| **When** an Endpoint, **when** a Job? | Endpoint here, Job for big batches | An Endpoint answers requests until you stop it. A Job runs once and ends by itself. |
| **Which** GPU price? | Preemptible | It costs about half. Nebius may take the GPU back at any time. |
| **How** do the pictures match? | One style text and one seed | This keeps the settings the same. It does not guarantee the same look. |
| **How** is a paid run kept safe? | A new folder per run, `metrics.json` written even after an error | A failed run still leaves its finished pictures and times. |

### One paid run, step by step

```mermaid
sequenceDiagram
    participant N as Notebook
    participant C as Nebius
    participant E as Endpoint (L40S, Sana)
    N->>C: Free check: login, order, leftovers
    N->>C: Order the Endpoint, the clock starts
    C-->>N: RUNNING after 156.65 s
    N->>E: Is the model there?
    E-->>N: Yes, after 37.32 s more
    loop 10 topics
        N->>E: prompt, seed 7
        E-->>N: picture (first 5.80 s, then about 1.84 s)
    end
    N->>C: Delete the Endpoint, also after an error
    N->>N: Save metrics.json and answers.json
```

### Endpoint or Job?

```mermaid
flowchart TD
    Q{"Do you know all<br/>orders before?"}
    Q -- "no, requests come one by one" --> E["Endpoint<br/>answers until you stop it"]
    Q -- yes --> M{"How many?"}
    M -- "a few, and you want to look" --> E
    M -- "many" --> J["Job<br/>runs once and ends by itself"]
    E --> S["Stop or delete it,<br/>or it costs money"]
```

## The numbers

With ten pictures nearly all money goes into the start:

```mermaid
pie showData
    title Cost of 10 pictures in US cents (4.42 together)
    "Start and load, paid once" : 4.04
    "Drawing 10 pictures" : 0.38
```

| Run (UTC) | State of the Endpoint | Wait for the model | First picture | Median |
|---|---|---|---|---|
| 22 Dec 18:44 | just started | 54.51 s | 5.79 s | 1.84 s |
| 22 Dec 18:53 | already warm | 0.24 s | 1.94 s | 1.83 s |
| 22 Dec 18:59 | started again | 7.32 s (26.69 s in total, wrong) | 5.82 s | 1.87 s |
| 31 Dec 21:11 | new, ordered by code | 37.60 s (188.55 s in total) | 5.77 s | 1.86 s |
| **[1 Jan 00:08](runs/20270101T000815Z/metrics.json)** | new, ordered by code | 37.32 s (**193.97 s** in total) | 5.80 s | **1.84 s** |

The files of the four older runs are in the [history of Git](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/aa4a4d3/cohorts/2026/00-homework/hw1/runs).

The formula is from [lesson 05](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md#from-time-to-money):

```text
cost per picture = F / N + c
F = (startup + load) x price per second = 193.97 s x $0.75 / 3600 = $0.0404    paid once per run
c = median time      x price per second = 1.837 s x $0.75 / 3600 = $0.000383  paid per picture
N = 1000:  0.0404 / 1000 + 0.000383 = $0.000423
```

**Price check.** GPU $0.65 + 8 vCPU x $0.006 + 32 GiB x $0.0016 = $0.7492 per hour, so $0.75 is right
([Nebius prices](https://docs.nebius.com/compute/resources/pricing), Intel L40S, preemptible, read 2026-12-31).

## What I learned

1. **A picture that exists is not a picture that is right.** `status: completed` only says that ten files were saved.
2. **A seed repeats a picture. It does not make a set match.** All ten used seed 7 and one style, but three ignored the white background.
   [Lesson 01b](../../../../01-consistent-media-generation-on-serverless-gpus/01-consistency.md) explains the five kinds of consistency.
3. **Startup matters for small batches.** It is 10% of the cost at N = 1000 and 91% at N = 10.
4. **Use the median, and write down the first picture too.** The median hides the slow start.
5. **Measure from the moment you press the button.** If the clock starts late, the cost looks too low. That happened to us, so now code starts the clock.

## Look at the pictures

> [!IMPORTANT]
> The remarks are an AI's opinion. A person should decide before anybody learns from a picture.

| Picture | What is wrong |
|---|---|
| [Decision trees](runs/20270101T000815Z/01-decision-trees.png) | A real tree with boxes. No yes/no steps, and the dots are not sorted. |
| [Random forest](runs/20270101T000815Z/02-random-forest.png) | Fir trees. No decision trees and no vote. |
| [k-nearest neighbors](runs/20270101T000815Z/03-k-nearest-neighbors.png) | Only rings. No points. Blue background. |
| [Support vector machines](runs/20270101T000815Z/04-support-vector-machines.png) | The line **joins** the two groups instead of separating them. |
| [Linear regression](runs/20270101T000815Z/05-linear-regression.png) | Several bent lines instead of one straight line. |
| [Logistic regression](runs/20270101T000815Z/06-logistic-regression.png) | A hook instead of an S-curve. |
| [k-means](runs/20270101T000815Z/07-k-means-clustering.png) | Three groups, but not every group has a star in its center. |
| [PCA](runs/20270101T000815Z/08-pca.png) | The arrows do not cross in the center. Black background. |
| [Cross-validation](runs/20270101T000815Z/09-cross-validation.png) | No five equal blocks. Grey background. |
| [Gradient descent](runs/20270101T000815Z/10-gradient-descent.png) | A bowl without a ball or steps. |

## Warnings

### The old startup time was too low

> [!WARNING]
> Do not use the 26.69 s of 22 December. A person started the clock by hand, and probably after pressing the button.
> A new start, measured by code, took 193.97 s: seven times as long.

| Pictures per run | With 26.69 s (wrong) | With 193.97 s (measured) |
|---|---|---|
| 1 | $0.0060 | $0.0408 |
| 10 | $0.0009 | $0.0044 |
| 100 | $0.0004 | $0.0008 |
| 1000 | $0.00040 | $0.00042 |

The answer to question 7 hardly changes. For ten pictures the cost is 4.7 times higher. **Small batches are expensive, because the
start is paid once per run.**

> [!NOTE]
> The formula leaves out two things: the slow first picture and the time to delete the Endpoint. The whole run took 324.6 s from
> order to delete, so it cost at most $0.068, or $0.0068 for each of the ten pictures.

### Money and secrets

> [!CAUTION]
> - An Endpoint costs money while it is `RUNNING`, even if nobody uses it. Check with `nebius ai endpoint list`. The files here do not prove that it was stopped.
> - The numbers above are calculations. Only **Billing → Usage** shows what was really paid.
> - The token belongs in `code/.env`, which Git ignores. This repository is public.

## Still open

- [x] Measure a real start: 188.55 s and 193.97 s.
- [x] The **old** Endpoint of December was still running on 1 January 2027. The owner stopped it and keeps it, so do not delete it. The Endpoints of
      our notebook are deleted by the notebook.
- [ ] Optional: compare with a paid API. The [module page](../../../../01-consistent-media-generation-on-serverless-gpus/README.md#homework-1-gpu-media-worker)
      asks for this, but the form does not. Sources and formula: lesson 05, `N = ceil(F / (p - c))`, where `p` is the API price per picture.
- [ ] `metrics.json` has no exact model version and no driver version, so another machine may give other pictures.

> [!TIP]
> **For the next projects:** write down for each picture what must be visible, check it before you publish, and never let the file status stand for quality.

## What came of it

| Finding here | What the next homeworks do |
|---|---|
| The start is 91% of the cost with ten pictures | [Homework 2](../hw2/README.md) and [homework 3](../hw3/README.md) draw many pictures in one Job |
| None of the ten pictures shows its topic (an AI's opinion) | Homework 2 adds a judge that looks at each picture |
| Diagrams went wrong | The study cards of homework 3 ask for scenes. Exact plots are drawn by code |
| A clock started by hand was wrong | Code takes all times |

## Sources

| Source | Used for |
|---|---|
| [Homework 1](../../homework/01-consistent-media-generation-on-serverless-gpus/homework.md) | questions and rules |
| [Lesson 01b](../../../../01-consistent-media-generation-on-serverless-gpus/01-consistency.md) | seeds and consistency |
| [Lesson 02](../../../../01-consistent-media-generation-on-serverless-gpus/02-first-generation.md) | Endpoint, settings, what costs money |
| [Lesson 04](../../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md) | Endpoint or Job |
| [Lesson 05](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) | cost formula |
| [Nebius prices](https://docs.nebius.com/compute/resources/pricing) | price per hour |
| [Nebius stop and start](https://docs.nebius.com/serverless/maintenance/stop-start) | what a restart does |
| [My notebook](hw1-gpu-media-worker.ipynb) and [`runs/`](runs/) | all measured numbers |
