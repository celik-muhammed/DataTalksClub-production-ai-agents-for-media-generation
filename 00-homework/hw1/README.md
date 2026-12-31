# Homework 1: GPU Media Worker (my notes)

> Notes on [Homework 1](../../cohorts/2026/homework/01-consistent-media-generation-on-serverless-gpus/homework.md)
> and [Module 1](../../01-consistent-media-generation-on-serverless-gpus/README.md).
> Every number comes from a file in this repository or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2026-12-31.

## TL;DR

- **What:** 10 whiteboard-style pictures of machine-learning topics, made in one run with Sana on a rented GPU.
- **Speed:** the median is **1.87 s** per picture. The first one took 5.82 s, because the model warms up.
- **Cost:** about **$0.0004** per picture when one run makes 1000 of them.
- **Same seed, same picture:** three runs gave byte-identical files.
- **Main lesson:** the pictures were fast and cheap, but **none shows its topic correctly** (an AI's opinion, please look yourself).
- **Weakest number:** the startup time of 26.69 s. Do not plan with it, see [below](#the-startup-time-is-too-low).

![Decision tree picture](runs/20261222T185953Z/01-decision-trees.png)

## My answers

From [`answers.json`](runs/20261222T185953Z/answers.json) of the last run.

| # | Question | Answer | Check |
|---|---|---|---|
| 1 | Idea | Cover pictures for the topics of my study site Learn-AI | fits |
| 2 | Model | Sana 1.6B, `Efficient-Large-Model/Sana_1600M_1024px_diffusers` | the Endpoint reported this model |
| 3 | Modality | Image | fits |
| 4 | How it ran | Endpoint | fits |
| 5 | GPU | L40S, preemptible, `1gpu-8vcpu-32gb` | typed by hand, not measured |
| 6 | Median time | 1.87 s | recalculated, correct |
| 7 | Cost at N = 1000 | $0.000396 | recalculated, correct for these inputs |

> [!NOTE]
> The form accepts any honest answer about your own run. A full score says that the form is complete, not that the pictures are good.

## Run it again

The new version of the [notebook](hw1-gpu-media-worker.ipynb) (1 January 2027) orders the GPU, measures, and deletes the GPU by itself.
It has not run on a real GPU yet, so every number on this page is still from 22 December.

```bash
uv run --extra notebooks \
  python -m nbconvert --to notebook --execute --inplace 00-homework/hw1/hw1-gpu-media-worker.ipynb
```

| What | Before | Now |
|---|---|---|
| Start of the clock | a person pressed two buttons | the same code orders the GPU and starts the clock |
| Endpoint | created and stopped by hand | created by code, deleted also after an error |
| Address and token | copied into `code/.env` | not needed, the code gets them |
| GPU | typed by hand | exactly the machine that the code orders |
| Prompts, seed, settings | | unchanged, so the notebook can compare the pictures with 22 December |

**What is it doing?** The console shows the Endpoint `hw1-sana-...` under Serverless, Endpoints. In a second terminal:

```bash
watch -n 10 nebius ai endpoint list
```

- **No L40S is free:** the notebook gives up after 20 minutes and deletes the order. Try again later, or use an H100 with
  today's spot price from [Nebius prices](https://nebius.com/prices): put `HW1_GPU=h100 HW1_PRICE=<price>` before the command.
- **The computer was closed during the run:** the Endpoint can stay and cost money. Check with `nebius ai endpoint list`, and
  delete it with `nebius ai endpoint delete --id <id>`.

The code is in [`gpu_run.py`](gpu_run.py), with 11 tests in [`test_gpu_run.py`](test_gpu_run.py).

## How it works

The picture shows the runs of 22 December.

```mermaid
flowchart LR
    P["10 topics<br/>+ one shared style"] --> N["Notebook<br/>on my computer"]
    N -->|"prompt, seed 7, 512 x 512"| E["Endpoint<br/>Sana on an L40S"]
    E -->|"picture"| N
    N --> R["runs/time/<br/>10 PNG files"]
    N --> M["metrics.json<br/>times, settings, file hashes"]
    M --> A["answers.json<br/>median and cost"]
    N -.->|"last step, always"| S["Stop the Endpoint"]
```

| Question | Decision | Why |
|---|---|---|
| **What** model? | Sana | The homework calls it the easiest path. It fits on an L40S. |
| **Where** does it run? | An Endpoint in `eu-north1` | My laptop only sends requests, so it needs no big GPU. |
| **When** an Endpoint, **when** a Job? | Endpoint here, Job for big batches | An Endpoint answers requests until you stop it. A Job runs once and ends by itself. |
| **Which** GPU price? | Preemptible | It costs about half. Nebius may take the GPU back at any time. |
| **How** do the pictures match? | One style text and one seed | This keeps the settings the same. It does not guarantee the same look. |
| **How** is a paid run kept safe? | A new folder per run, `metrics.json` written even after an error | A failed run still leaves its finished pictures and times. |

## The numbers

| Run (UTC) | State of the Endpoint | Wait for the model | First picture | Median |
|---|---|---|---|---|
| [22 Dec 18:44](runs/20261222T184432Z/metrics.json) | just started | 54.51 s | 5.79 s | 1.84 s |
| [22 Dec 18:53](runs/20261222T185328Z/metrics.json) | already warm | 0.24 s | 1.94 s | 1.83 s |
| [22 Dec 18:59](runs/20261222T185953Z/metrics.json) | started again | 7.32 s (26.69 s in total) | 5.82 s | 1.87 s |

The formula is from [lesson 05](../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md#from-time-to-money):

```text
cost per picture = F / N + c
F = (startup + load) x price per second = 26.69 s x $0.75 / 3600 = $0.00556   paid once per run
c = median time      x price per second = 1.874 s x $0.75 / 3600 = $0.00039   paid per picture
N = 1000:  0.00556 / 1000 + 0.00039 = $0.000396
```

**Price check.** GPU $0.65 + 8 vCPU x $0.006 + 32 GiB x $0.0016 = $0.7492 per hour, so $0.75 is right
([Nebius prices](https://docs.nebius.com/compute/resources/pricing), Intel L40S, preemptible, read 2026-12-31).

## What I learned

1. **A picture that exists is not a picture that is right.** `status: completed` only says that ten files were saved.
2. **A seed repeats a picture. It does not make a set match.** All ten used seed 7 and one style, but three ignored the white background.
   [Lesson 01b](../../01-consistent-media-generation-on-serverless-gpus/01-consistency.md) explains the five kinds of consistency.
3. **Startup matters for small batches.** It adds almost nothing at N = 1000 and a lot at N = 10.
4. **Use the median, and write down the first picture too.** The median hides the slow start.
5. **Measure from the moment you press the button.** If the clock starts late, the cost looks too low.

## Look at the pictures

> [!IMPORTANT]
> The remarks are an AI's opinion. A person should decide before anybody learns from a picture.

| Picture | What is wrong |
|---|---|
| [Decision trees](runs/20261222T185953Z/01-decision-trees.png) | A real tree with boxes. No yes/no steps, and the dots are not sorted. |
| [Random forest](runs/20261222T185953Z/02-random-forest.png) | Fir trees. No decision trees and no vote. |
| [k-nearest neighbors](runs/20261222T185953Z/03-k-nearest-neighbors.png) | Only rings. No points. Blue background. |
| [Support vector machines](runs/20261222T185953Z/04-support-vector-machines.png) | The line **joins** the two groups instead of separating them. |
| [Linear regression](runs/20261222T185953Z/05-linear-regression.png) | Several bent lines instead of one straight line. |
| [Logistic regression](runs/20261222T185953Z/06-logistic-regression.png) | A hook instead of an S-curve. |
| [k-means](runs/20261222T185953Z/07-k-means-clustering.png) | Three groups, but not every group has a star in its center. |
| [PCA](runs/20261222T185953Z/08-pca.png) | The arrows do not cross in the center. Black background. |
| [Cross-validation](runs/20261222T185953Z/09-cross-validation.png) | No five equal blocks. Grey background. |
| [Gradient descent](runs/20261222T185953Z/10-gradient-descent.png) | A bowl without a ball or steps. |

## Warnings

### The startup time is too low

> [!WARNING]
> Do not use 26.69 s for planning.
>
> - The Endpoint was **restarted**, not new. The same token ending is already in a
>   [notebook saved on 15 December](../../01-consistent-media-generation-on-serverless-gpus/code/nb-first-generation-local.ipynb).
> - A restart is not faster by design. Nebius creates a new machine and downloads the image again
>   ([stop and start](https://docs.nebius.com/serverless/maintenance/stop-start)).
> - In the first run, waiting for the model alone took 54.51 s. In
>   [Homework 2](../hw2/README.md) three new Sana Endpoints needed 154 to 165 s just to reach `RUNNING`. They ran on an H100, not on an L40S.
>
> So the clock was probably started after the button was pressed.

**How much does it matter?** An estimate with 154.6 s + 54.51 s, taken from two different runs on different GPUs:

| Pictures per run | With 26.69 s | With about 209 s |
|---|---|---|
| 10 | $0.0009 | $0.0047 |
| 1000 | $0.00040 | $0.00043 |

The answer to question 7 stays about $0.0004. For ten pictures the real cost is about five times higher.

### Money and secrets

> [!CAUTION]
> - An Endpoint costs money while it is `RUNNING`, even if nobody uses it. Check with `nebius ai endpoint list`. The files here do not prove that it was stopped.
> - The numbers above are calculations. Only **Billing → Usage** shows what was really paid.
> - The token belongs in `code/.env`, which Git ignores. This repository is public.

## Still open

- [ ] Check that the Endpoint is stopped or deleted.
- [ ] Measure one real start: run the new notebook once.
- [ ] Optional: compare with a paid API. The [module page](../../01-consistent-media-generation-on-serverless-gpus/README.md#homework-1-gpu-media-worker)
      asks for this, but the form does not. Sources and formula: lesson 05, `N = ceil(F / (p - c))`, where `p` is the API price per picture.
- [ ] `metrics.json` has no exact model version and no driver version, so another machine may give other pictures.

> [!TIP]
> **For the next projects:** write down for each picture what must be visible, check it before you publish, and never let the file status stand for quality.

## Sources

| Source | Used for |
|---|---|
| [Homework 1](../../cohorts/2026/homework/01-consistent-media-generation-on-serverless-gpus/homework.md) | questions and rules |
| [Lesson 01b](../../01-consistent-media-generation-on-serverless-gpus/01-consistency.md) | seeds and consistency |
| [Lesson 02](../../01-consistent-media-generation-on-serverless-gpus/02-first-generation.md) | Endpoint, settings, what costs money |
| [Lesson 04](../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md) | Endpoint or Job |
| [Lesson 05](../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) | cost formula |
| [Nebius prices](https://docs.nebius.com/compute/resources/pricing) | price per hour |
| [Nebius stop and start](https://docs.nebius.com/serverless/maintenance/stop-start) | what a restart does |
| [My notebook](hw1-gpu-media-worker.ipynb) and [`runs/`](runs/) | all measured numbers |
