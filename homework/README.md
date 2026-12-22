# My Homework Guide — Production AI Agents for Generative Media (2026)

> Personal, step-by-step guide for Homeworks 1–3, written for beginners.
> Every step links to the course page it comes from. **The official homework pages always win**
> if anything here disagrees: [HW1](../cohorts/2026/homework/01-consistent-media-generation-on-serverless-gpus/homework.md) ·
> [HW2](../cohorts/2026/homework/02-multi-agent-media-workflows/homework.md) ·
> [HW3](../cohorts/2026/homework/03-batch-media-generation-at-scale/homework.md)

## TL;DR

1. **Set up once**: Docker container + `aws` and `nebius` CLIs + `.env` → [Part 0](#part-0--one-time-setup).
2. **HW1**: generate 10 assets in one GPU run, time them, compute cost per asset at N = 1000 → [Part 1](#part-1--homework-1-gpu-media-worker).
3. **HW2**: run the 2.3 and 2.4 notebooks with *Leo's bicycle* idea, answer 6 multiple-choice questions → [Part 2](#part-2--homework-2-media-agent).
4. **HW3**: 200 illustrations as Spot Jobs, interrupt one, prove nothing was redrawn, fill `summary.json` → [Part 3](#part-3--homework-3-factory-scale-challenge).
5. **After every run**: stop/delete Endpoints, Jobs, DevLabs → [Clean up](#clean-up-after-every-session). Running resources bill even when idle.

> [!WARNING]
> **Deadlines** (from [`cohort.yaml`](../cohorts/2026/cohort.yaml), all UTC):
> HW1 due **2026-12-11 23:59**, HW2 and HW3 due **2026-12-21 23:59**.
> If a date has passed, check the [course platform](https://datatalks.club/courses/production-ai-agents-generative-media/2026/homework/module1)
> to see whether late submissions are still open. The capstone (Attempt 1 due 2027-01-15) reuses this work.

## Table of contents

- [Status tracker](#status-tracker)
- [Glossary for beginners](#glossary-for-beginners)
- [Part 0 — One-time setup](#part-0--one-time-setup)
- [Part 1 — Homework 1: GPU Media Worker](#part-1--homework-1-gpu-media-worker)
- [Part 2 — Homework 2: Media Agent](#part-2--homework-2-media-agent)
- [Part 3 — Homework 3: Factory Scale Challenge](#part-3--homework-3-factory-scale-challenge)
- [Clean up after every session](#clean-up-after-every-session)
- [Troubleshooting](#troubleshooting)
- [Keeping this fork in sync](#keeping-this-fork-in-sync)
- [Safety rules](#safety-rules)

## Status tracker

Fill this in as you go. Write down **your own measured values**: the homeworks say
"any honest answer counts" (HW1, HW3), and HW2 says "select the closest option".

| HW | Question | My answer | Evidence (cell / file) |
|---|---|---|---|
| 1 | Q1 Idea (2–3 sentences) | | |
| 1 | Q2 Model | | |
| 1 | Q3 Modality | | |
| 1 | Q4 How run (Endpoint / DevLab / Job) | | |
| 1 | Q5 GPU | | |
| 1 | Q6 Median generation time (s) | | |
| 1 | Q7 Projected cost per asset at N = 1000 (USD) | | |
| 2 | Q1 Tool calls with an Endpoint | | `TOOL CALL` lines |
| 2 | Q2 Images from a Job | | `len(options)` |
| 2 | Q3 Cost per image with a Job | | `seconds / 3600 * 2.07 / len(paths)` |
| 2 | Q4 PASS count, shorter brief | | judge output |
| 2 | Q5 Matching verdicts out of 15 | | `matches` |
| 2 | Q6 Reviews with one batch | | `len(card.reviews)` |
| 3 | Q1 Elapsed minutes | | `summary.json: actual_wall_min` |
| 3 | Q2 Peak parallel Spot Jobs | | `peak_parallel_jobs` |
| 3 | Q3 Total cost incl. recovery + reviews (USD) | | `total_cost_usd` |
| 3 | Q4 Redrawn pictures | | `regenerated_count` |

## Glossary for beginners

| Word | Meaning |
|---|---|
| **Endpoint** | A GPU server that stays up and answers requests. **Bills every second it is `RUNNING`, even idle.** |
| **Job** | A GPU task that runs a script once and stops by itself. Bills only while it runs. |
| **DevLab** | A JupyterLab on a GPU. Bills at the regular price; a *stopped* DevLab still bills its disk. |
| **Spot / preemptible** | Cheaper GPU that Nebius can take back at any time. Your code must survive that (HW3). |
| **Bucket** | Nebius Object Storage, S3-compatible. The `aws` CLI talks to it. In `.env`, `BUCKET` is the **name only**, no `s3://`. |
| **Token Factory** | Nebius LLM API used by the agent and the judge. Needs `NEBIUS_API_KEY`. |
| **Fixed cost F / variable cost c** | Startup + model load are paid once per run (F); generation is paid per asset (c). Cost per asset = **F/N + c**. Source: [lesson 05](../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md#from-time-to-money). |

## Part 0 — One-time setup

**Goal:** a container where `python`, `uv`, `nebius` and `aws` all work, inside Jupyter too.
Full details: [`.devcontainer/README.md`](../.devcontainer/README.md).

### 0.1 Get the code

```bash
git clone https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation.git
cd DataTalksClub-production-ai-agents-for-media-generation
git switch homework
```

### 0.2 Start the container (PowerShell, on the host)

```powershell
$ProjectDir = (Get-Location).Path
docker run -it --gpus all `
  --mount "type=bind,source=$ProjectDir,target=/work" `
  --mount "type=volume,source=media-agents-nebius,target=/root/.nebius" `
  --mount "type=volume,source=media-agents-aws,target=/root/.aws" `
  --workdir /work --entrypoint /bin/bash `
  pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime
```

> **Why the two volumes?** Only `/work` is your repo. Without volumes, your Nebius login and
> AWS keys are lost every time the container is removed.

### 0.3 Inside the container: tools and Python

```bash
bash .devcontainer/scripts/bootstrap-plain-docker.sh    # installs aws + nebius (every new container)
curl -LsSf https://astral.sh/uv/install.sh | sh && source $HOME/.local/bin/env
uv sync --extra gpu --extra notebooks                    # course Python packages
```

### 0.4 Fill in `.env` (never commit it — it is git-ignored)

```bash
cp .devcontainer/env.example .env
# then edit .env: at least NEBIUS_PROJECT_ID
# Get it: console.nebius.com → expand the project list → ⋮ next to your project → Copy project ID
# (source: https://docs.nebius.com/iam/manage-projects#how-to-get-a-project-id)
```

Module 2 reads its own `.env` next to the code. Fields come from
[`02-.../code/.env.example`](../02-multi-agent-media-workflows/code/.env.example):

| Key | Where it comes from | Used in |
|---|---|---|
| `IMAGE_ENDPOINT`, `VIDEO_ENDPOINT`, `VIDEO_TOKEN` | Sana / Wan2.2 cookbook templates | 2.1 |
| `NEBIUS_API_KEY` | Token Factory | 2.2, 2.4, 3.3, 3.4 |
| `BUCKET` | your bucket **name** | 2.3, HW3 |
| `S3_ENDPOINT_URL` *(optional)* | only if the bucket is not in `eu-north1` | 2.3 |

### 0.5 Log in (once per volume)

```bash
bash .devcontainer/mediactl auth          # Nebius login, works without a browser
aws configure --profile nebius            # Object Storage access key + secret
```

Get the storage key as in [lesson 1.4, *Set up the CLI and the bucket*](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md#set-up-the-cli-and-the-bucket).

### 0.6 Check, then start Jupyter (every start)

```bash
bash .devcontainer/mediactl init
bash .devcontainer/mediactl doctor        # all lines should say PASS
export AWS_PROFILE=nebius                 # the notebooks call `aws s3 ...`
uv run jupyter lab --ip=0.0.0.0 --allow-root --no-browser
```

✅ **Done when:** `doctor` shows PASS for `tools`, `nebius` and `s3`.

## Part 1 — Homework 1: GPU Media Worker

**Source:** [HW1 page](../cohorts/2026/homework/01-consistent-media-generation-on-serverless-gpus/homework.md) ·
[lesson 02](../01-consistent-media-generation-on-serverless-gpus/02-first-generation.md) ·
[lesson 05](../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md)

| Step | Do this | Note |
|---|---|---|
| 1 | Pick a creative idea (card, comic, product shot, …). | You can reuse it in HW3. |
| 2 | Pick a model. **Easiest path:** Sana + the lesson 02 notebook — it records the times for you. | `code/nb-first-generation-local.ipynb` or `-devlab.ipynb` |
| 3 | Prefer a **preemptible (spot)** GPU. | Cookbook templates and the lesson 04 Job are spot by default; a DevLab is regular price. |
| 4 | Generate **10 assets in one run**: one startup, one model load, ten generations. | Same prompt or ten variations. |
| 5 | Save the assets, then **stop the Endpoint / delete the DevLab**. | |
| 6 | Record startup, model load, and each asset's time. | |
| 7 | Compute the cost with the price **your run paid** ([Nebius prices](https://nebius.com/prices)). | |

**Cost math** (from lesson 05):

```text
price_per_s = price_per_hour / 3600
F = (startup_s + load_s) * price_per_s          # fixed, once per run
c = median(generation_s) * price_per_s          # per asset
cost_per_asset(N=1000) = F / 1000 + c           # answer for Q7
```

Q6 is the **median** of your 10 generation times, in seconds.

## Part 2 — Homework 2: Media Agent

**Source:** [HW2 page](../cohorts/2026/homework/02-multi-agent-media-workflows/homework.md) ·
lessons [2.1](../02-multi-agent-media-workflows/01-environment-preparation.md) →
[2.4](../02-multi-agent-media-workflows/04-judge-loop.md) ·
notebooks [`03-gpu-tools.ipynb`](../02-multi-agent-media-workflows/code/03-gpu-tools.ipynb),
[`04-judge-loop.ipynb`](../02-multi-agent-media-workflows/code/04-judge-loop.ipynb)

> [!IMPORTANT]
> Do **not** change the spot H100, Sana, the 832×480 keyframe size or the seed in `gen.py`.
> `MAX_OPTIONS`, the reference verdicts in `CASES` and `Card(max_batches=...)` are only in the
> notebooks and lesson pages — read them before starting.

**Setup:** in the 2.3 notebook, replace Emma's idea with Leo's (copy it exactly from the HW2 page).

| Q | Notebook / section | Change | What to read |
|---|---|---|---|
| 1 | 2.3, section 1 (Endpoint agent) | Keep `finally: stop_endpoints()` | Count `TOOL CALL` lines |
| 2 | 2.3, section 2 (Job agent) | First line of `job_instructions` → ask for **6** prompts | `len(options)` after the run (the first call is refused with `ModelRetry`) |
| 3 | same run as Q2 | — | `seconds / 3600 * 2.07 / len(paths)` |
| 4 | 2.4 | "Must not show" → `people or faces`; judge = `image_judge_for(token_factory_model(MODEL_NAME))`; run once per image in `CASES` | Number of `PASS` |
| 5 | 2.4 | Put the full "Must not show" line back; run the judge 5× per image (loop on the HW page) | `matches` out of 15 |
| 6 | 2.4, section 4 | `card = Card(max_batches=1)` | `len(card.reviews)`; also look at `card.clips` |

> After every brief change, **re-run the cells from the brief down to the judge**, or the old brief stays in use.

**Learning in public (optional):** run the agent on your HW1 idea with your own judge brief; post what the judge caught or missed.

## Part 3 — Homework 3: Factory Scale Challenge

**Source:** [HW3 page](../cohorts/2026/homework/03-batch-media-generation-at-scale/homework.md) ·
[Module 3 README](../03-batch-media-generation-at-scale/README.md#run-from-your-own-nebius-account) ·
lessons [3.1](../03-batch-media-generation-at-scale/01-batch-jobs.md) ·
[3.2](../03-batch-media-generation-at-scale/02-spot-and-interruption.md) ·
[3.3](../03-batch-media-generation-at-scale/03-optimizing-cost.md) ·
[3.4](../03-batch-media-generation-at-scale/04-run-limits.md)

**You need:** credits, a bucket, a Token Factory key, and **Spot quota checked before submitting**.

1. **Prepare orders.** Start from [`kids.csv`](../examples/mediafactory/data/kids.csv) (200 rows). Keep each `id`; fill `wish`, `greeting`, `prompt`. Validate with `load_kids`. Steps: `--step text --step illustration`.
2. **Set limits before launch:** budget, deadline, minimum judge pass rate. Justify the pass rate (3.3's judge passed 12 of 25; a 70% floor stopped the recorded 3.4 run after five).
3. **Split** into groups (e.g. 8 × 25). One Spot GPU → one group at a time. Each Job: a timeout and `--preemptible --follows-spot-price`.
4. **Interrupt one group**: after a few PNGs reach the bucket, cancel that Job and wait for it to stop. Save the IDs with a complete PNG.
5. **Resume**: give the replacement Job **only the missing IDs**.
6. **Prove it**: read the IDs the replacement actually drew from its illustration timings. IDs on both lists = redraws. Check the original PNGs keep the same fingerprints (as in 3.2).
7. **Judge**: use `review_picture` from [`batch_costs.py`](../03-batch-media-generation-at-scale/code/batch_costs.py) with your own brief (code on the HW3 page). Create the judge once and reuse it.
8. **Measure**: elapsed time from the first submit to the final outcome (including waits); cost = every illustration attempt (incl. interrupted Job + replacement) + review fees.
9. **Write `summary.json`** using the template on the HW3 page. `completed_records` = distinct orders with a complete PNG; `accepted_illustrations` = those that passed the judge.

## Clean up after every session

```bash
nebius ai endpoint list      # no Endpoint should be RUNNING
nebius ai job list           # no unfinished Job
```

Delete leftovers with the "Clean up" cell from lesson 2.3. Delete DevLabs you no longer need, remove
temporary bucket data, and check **Billing → Usage** the next day.

## Troubleshooting

| Symptom | Fix | Source |
|---|---|---|
| `No project: there is no Nebius CLI profile` / `Project or region configuration is missing` | `bash .devcontainer/mediactl auth`, then restart the kernel | [2.3 failures](../02-multi-agent-media-workflows/03-gpu-tools.md#common-failures-and-recovery) |
| `FileNotFoundError: 'nebius'` or `'aws'` | `bash .devcontainer/scripts/bootstrap-plain-docker.sh`; start Jupyter from that shell | [.devcontainer README](../.devcontainer/README.md) |
| `CalledProcessError` from `aws s3 cp` | `aws configure --profile nebius`, `export AWS_PROFILE=nebius`, check `BUCKET` | 2.3 failures |
| `BUCKET` / volume / "bucket not found" errors | Bucket **name only**, no `s3://`; `aws s3 ls s3://<bucket>` | 2.3 failures |
| Endpoint `STOPPED` / connection error | Spot GPU was taken back — run again, or `pricing="on-demand"` | 2.3 failures |
| `RuntimeError: Job ... ended FAILED` | `nebius ai job logs <job-id>` | 2.3 failures |
| `SSLError: CERTIFICATE_VERIFY_FAILED` | Add an empty `REQUESTS_CA_BUNDLE=` to `.env` and rerun setup | 2.3 failures |

## Keeping this fork in sync

```bash
git fetch upstream
git push origin upstream/main:main   # fork main = upstream main
git switch homework
git merge upstream/main
```

`.gitattributes` keeps line endings LF, so these merges stay clean.

## Safety rules

- Never commit `.env`, access keys, Endpoint tokens or credential JSON files (they are git-ignored; still check `git status`).
- Never put secrets in screenshots or Learning in Public posts.
- Stop what you start. An idle Endpoint still bills.
