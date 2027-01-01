# My Homework Guide — Production AI Agents for Generative Media (2026)

> Personal, step-by-step guide for Homeworks 1–3 and the lessons of Module 4, written for beginners.
> Every step links to the course page it comes from. **The official homework pages always win**
> if anything here disagrees: [HW1](../homework/01-consistent-media-generation-on-serverless-gpus/homework.md) ·
> [HW2](../homework/02-multi-agent-media-workflows/homework.md) ·
> [HW3](../homework/03-batch-media-generation-at-scale/homework.md)

> **New here, or a new chat?** [START-HERE.md](START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

## TL;DR

1. **Set up once** (~20 min): container → `.env` → Nebius login → bucket → storage key → [`mediactl setup`](../../../.devcontainer/README.md#quick-start) says `Ready` → [Part 0](#part-0--one-time-setup).
2. **HW1**: generate 10 assets in one GPU run, time them, compute cost per asset at N = 1000 → [Part 1](#part-1--homework-1-gpu-media-worker).
3. **HW2**: run the 2.3 and 2.4 notebooks with *Leo's bicycle* idea, answer 6 multiple-choice questions → [Part 2](#part-2--homework-2-media-agent).
4. **HW3**: 200 illustrations as Spot Jobs, interrupt one, prove nothing was redrawn, fill `summary.json` → [Part 3](#part-3--homework-3-factory-scale-challenge).
5. **Module 4** has no homework. We repeat its lessons with our 200 pictures of HW3: is the judge right, where did the time go, go or no-go → [hw4](hw4/README.md).
6. **After every run**: stop/delete Endpoints, Jobs, DevLabs → [Clean up](#clean-up-after-every-session). Running resources bill even when idle.

**State on 1 January 2027:** all three homeworks are done and run a second time to verify. Our own project has 200 pictures, 200 good recordings
(one of them judged by a person) and 199 videos → [Where everything is](#where-everything-is).

> [!WARNING]
> **Deadlines** (from [`cohort.yaml`](../cohort.yaml), all UTC):
> The homeworks were due on 2026-12-11 (HW1) and 2026-12-21 (HW2 and HW3). **These dates have passed.** The form of HW3 is closed.
> The projects are next. Their attempts close on **11 January, 18 January and 1 February 2027**, each at 23:00 UTC.

## Table of contents

| | Section | What's inside |
|---|---|---|
| 🧭 | [START-HERE.md](START-HERE.md) | one page for a new chat: results, decisions, numbers, traps |
| ☑️ | [CHECKLIST.md](CHECKLIST.md) | how to make and review media, step by step, for people and AIs. Each homework has its own list |
| 🗂️ | [Where everything is](#where-everything-is) | notes and notebooks of each homework |
| ⚡ | [Quick rerun](#quick-rerun) | one line to copy for each notebook, and [one to check the logic](#check-the-logic-without-an-account) |
| 📋 | [ANSWERS.md](ANSWERS.md), [Status tracker](#status-tracker) | all 17 answers, with their proof |
| 📖 | [Glossary for beginners](#glossary-for-beginners) | Endpoint, Job, Spot, F/N + c |
| 🛠️ | [Part 0 — One-time setup](#part-0--one-time-setup) | container, CLIs, login, bucket, keys |
| 1️⃣ | [Part 1 — Homework 1](#part-1--homework-1-gpu-media-worker) | 10 assets, cost at N = 1000 |
| 2️⃣ | [Part 2 — Homework 2](#part-2--homework-2-media-agent) | agent + GPU tools + judge |
| 3️⃣ | [Part 3 — Homework 3](#part-3--homework-3-factory-scale-challenge) | 200 orders, interrupt, resume |
| 🧹 | [Clean up](#clean-up-after-every-session) | stop what bills |
| 🩺 | [Troubleshooting](#troubleshooting) | setup + notebook errors |
| ✅ | [Submission checklist](#submission-checklist) | before you submit |
| 🔄 | [Keeping this fork in sync](#keeping-this-fork-in-sync) | upstream merges |
| 🔒 | [Safety rules](#safety-rules) | secrets and costs |
| ➡️ | [What comes next](#what-comes-next) | Module 4, capstone |
| 🔗 | [References](#references) | all sources |

---

## Where everything is

> [!NOTE]
> This folder was `00-homework` before. That name is now a link to `cohorts/2026/00-homework`, so old commands still open and run
> the files. Only Git needs the real place: write `git add cohorts/2026/00-homework`, not `git add 00-homework/hw3`.
> If `00-homework` is a small text file on your computer, Git did not make the link. Repair:
> `git config core.symlinks true && rm 00-homework && git checkout -- 00-homework`

**Two kinds of folders.** What the course asks for is separate from our own tests:

| Folder | What is in it | Needed for the homework? |
|---|---|---|
| `hw1`, `hw2`, `hw3` | only the course: its lessons, the homeworks and our answers | **yes** |
| [`hw4`](hw4/README.md) | only the course: the lessons of module 4, with our run of homework 3 | no, module 4 has none. The projects need it |
| [`hw2-learn-media`](hw2-learn-media/README.md) | homework 2 tried with the engine of `learn-media`. It needs that private repository | no |
| [`hw3-learn-media`](hw3-learn-media/README.md) | our own project: pictures, voices and videos about machine learning. It needs no private repository | no |
| [`hw4-learn-media`](hw4-learn-media/README.md) | module 4 for the 200 recordings of our own project | no |

`hw3-learn-media` uses `factory.py`, `ledger.py` and `orders.py` of `hw3`, so there is only one copy of them.

**The course:**

| Homework | Notes | Notebooks | State |
|---|---|---|---|
| 1 | [hw1/README.md](hw1/README.md) | [our run](hw1/hw1-gpu-media-worker.ipynb) | ✅ done |
| 2, course | [hw2/README.md](hw2/README.md) | [03 GPU tools](hw2/03-gpu-tools.ipynb), [04 judge](hw2/04-judge-loop.ipynb) | ✅ done |
| 3, lessons | [hw3/README.md](hw3/README.md) | [01](hw3/01-batch-jobs.ipynb), [02](hw3/02-spot-resume.ipynb), [03](hw3/03-batch-costs.ipynb), [04](hw3/04-run-limits.ipynb) | ✅ done |
| **3, the homework** | [answers](hw3/README.md#my-answers) | [**05 factory, course orders**](hw3/05-factory-course.ipynb): 200 pictures, run two times | ✅ done |
| 4, lessons, no homework | [hw4/README.md](hw4/README.md) | [01 quality](hw4/01-media-quality.ipynb), [02 traces](hw4/02-tracing-mlflow.ipynb), [03 go or no-go](hw4/03-production-readiness.ipynb) | ✅ done: [no-go](hw4/README.md#what-the-run-showed), 102 of 200 passed |

**All answers on one page:** [ANSWERS.md](ANSWERS.md).

**Optional.** No homework needs this part:

| What | Notes | Notebooks | State |
|---|---|---|---|
| Our own project | [notes](hw3-learn-media/README.md#our-own-project-notebook-07) | [07 pictures](hw3-learn-media/07-factory-project.ipynb), [07.1 audio](hw3-learn-media/07.1-audio-generation.ipynb), [07.2 video](hw3-learn-media/07.2-video-generation.ipynb): 200 true pictures, a voice for each one, every number checked, then videos ([all about it](hw3-learn-media/studio/PROJECT.md)) | ✅ all 200 recordings, 199 good and 1 judged by a person, 199 videos, $1.10 for all three voice runs |
| Module 4 for our recordings | [notes](hw4-learn-media/README.md) | [01 go or no-go](hw4-learn-media/01-go-or-no-go.ipynb): labels, time and cost, decision | ✅ done: [go](hw4-learn-media/README.md#what-the-run-showed), all goals reached, and every file says that its voice is from an AI |
| One film | [notes](hw3-learn-media/README.md#the-films-notebook-08) | [08 film](hw3-learn-media/08-films-project.ipynb): one film with its own rules, an AI scene is an option | ✅ done, [its film](hw3-learn-media/runs/hw3-film-9d2f19987979/example.mp4), $0 |
| Extra sample of homework 3 | [notes](hw3-learn-media/README.md#what-the-sample-showed-notebook-06) | [06 factory, our own cards](hw3-learn-media/06-factory-sample-project.ipynb): stopped by our quality limit | ✅ done |
| A test with `learn-media`, a private repository | [notes](hw2-learn-media/README.md) | [03 pictures](hw2-learn-media/03-gpu-tools-project.ipynb), [04 decision](hw2-learn-media/04-judge-loop-project.ipynb) | ✅ done |

Each notebook has its contents at the top and "What this run showed" or "Our notes" at the end.

**How one homework leads to the next:**

```mermaid
flowchart LR
    A["HW1<br/>the start costs more<br/>than the pictures"] --> B["HW2<br/>one Job for many,<br/>a judge looks"]
    B --> C["HW3<br/>big Jobs, samples,<br/>limits in code"]
    C --> M["Module 4<br/>labels, traces,<br/>go or no-go"]
    M --> D["The three<br/>course projects"]
```

---

## Quick rerun

**First, after each start of the container:** this line installs what is missing, asks for the login only if it is gone, and checks everything.
At the end it must say `Ready`. [What its lines mean](../../../.devcontainer/README.md#quick-start).

```bash
bash .devcontainer/mediactl setup && export AWS_PROFILE=nebius
```

**Then** one line for each notebook. Copy it into a terminal in the main folder of the repository. [`rerun.sh`](rerun.sh) gets the newest files,
runs the notebook, and saves the result on GitHub. If the notebook stops with an error, nothing is saved.

> [!TIP]
> **Nothing orders a GPU without the word `real`.** No container yet? [Start one](../../../.devcontainer/README.md#quick-start).

> [!NOTE]
> **`There is no notebook with the name …`?** Your files are older than the notebook. Put `git pull --ff-only origin homework &&` before the line.
> The newest script finds new names by itself, so you need this at most one time.

### Check the logic without an account

For you, for another chat and for every reader: one line runs all tests in one to five minutes. It needs no GPU, no login and no private repository,
and it changes nothing:

```bash
bash cohorts/2026/00-homework/rerun.sh check
```

It calculates [all answers](ANSWERS.md) again from the raw times, files and verdicts of the real runs. It calculates numbers of our posters a second
time with separate code. It also plays interruptions, limits, busy judges and lost machines with an imitated cloud. What it cannot show: if a real GPU or
a real judge works today.

### One line for each notebook

**The course**

| Copy this line | Notebook | Cost |
|---|---|---|
| `bash cohorts/2026/00-homework/rerun.sh hw1 real` | homework 1, ten pictures | about $0.07, 5 minutes |
| `bash cohorts/2026/00-homework/rerun.sh hw2/03 real` | homework 2, GPU tools | about $0.35 |
| `bash cohorts/2026/00-homework/rerun.sh hw2/04` | homework 2, judge | no GPU, a few calls to a language model |
| `bash cohorts/2026/00-homework/rerun.sh hw3/01 real` | lesson: one Job, then two | paid |
| `bash cohorts/2026/00-homework/rerun.sh hw3/02 real` | lesson: cancel and go on | paid |
| `bash cohorts/2026/00-homework/rerun.sh hw3/03` | lesson: orders per Job | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw3/04` | lesson: limits | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw3/05` | **homework 3**, free check. It also shows the finished run again | no GPU, a few calls to the judge |
| `HW3_RUN=hw3-course-3 bash cohorts/2026/00-homework/rerun.sh hw3/05 real` | **homework 3**, a new full run | about $1.55, 20 minutes |
| `bash cohorts/2026/00-homework/rerun.sh label hw3` | homework 3, if you want: judge its 20 pictures yourself and compare. Needs `hw4/01` once before | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw4/01` | module 4: shows 10 pictures for [your labels](hw4/README.md#run-it) | $0 |
| `bash cohorts/2026/00-homework/rerun.sh label` | module 4: a page in your browser to label these 10 pictures | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw4/01 real` | module 4: the judge looks at all pictures. It needs your 10 labels first | no GPU, about $0.13 (estimate), at most $0.50 |
| `bash cohorts/2026/00-homework/rerun.sh hw4/02` | module 4: time and cost of each picture | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw4/03` | module 4: go or no-go | $0 |

**Module 4 and the labels, to copy one by one.** Everything here costs $0. Each line gets the newest files first and saves your result on GitHub.

1. Time and cost of each picture, then go or no-go:

```bash
bash cohorts/2026/00-homework/rerun.sh hw4/02 && bash cohorts/2026/00-homework/rerun.sh hw4/03
```

2. Label the 20 judged pictures of homework 3, and compare yourself with the judge:

```bash
bash cohorts/2026/00-homework/rerun.sh label hw3
```

3. Listen to the 20 recordings of our own project:

```bash
bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media
```

**The page does not open, and you work in the container of [0.2](#02-start-the-container)?** Only port 8888 is open there. Stop Jupyter, then use one of these lines:

```bash
bash cohorts/2026/00-homework/rerun.sh label hw3 --host 0.0.0.0 --port 8888
```

```bash
bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media --host 0.0.0.0 --port 8888
```

**Optional: our own project, in `hw3-learn-media`**

| Copy this line | Notebook | Cost |
|---|---|---|
| `bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media` | a page in your browser to listen to 20 recordings and label them | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/06` | extra sample, free check. It also shows the finished run again | no GPU, a few calls to the judge |
| `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07` | our 200 pictures | $0, about 1 minute |
| `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1` | our audio, free check. It also shows the finished run again | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1 real` | our audio. It orders only what is missing. Nothing is missing now, so it only shows the finished run | $0 now |
| `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2` | one video | $0 |
| `HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2` | a video for every good recording | $0. All 199 take about 60 minutes the first time. Finished videos are not made again |
| `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/08` | one film with its own rules | $0 |
| `bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01` | module 4 for our 200 recordings: go or no-go | $0 |

**To copy one by one:**

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2
```

```bash
HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/08
```

**Module 4 for our recordings:** go or no-go, $0, no login, less than a minute ([what it shows](hw4-learn-media/README.md)):

```bash
git pull --ff-only origin homework && bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01
```

**Put the AI mark into all recordings and videos,** then decide again. Done on 1 January 2027, and a new run does no harm. $0, nothing is ordered or made again ([what it does](hw3-learn-media/README.md#the-ai-mark-in-each-file)):

```bash
git pull --ff-only origin homework &&
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1 &&
HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2 &&
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/08 &&
bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01
```

**Optional: with the private repository `learn-media`.** No homework needs it. The project `learn-media` is built and reviewed in
[its own repository](https://github.com/celik-muhammed/learn-media). These two notebooks only show how homework 2 and its engine work together:

| Copy this line | Notebook | Cost |
|---|---|---|
| `bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/03` | homework 2, our pictures ([needs one more folder](hw2-learn-media/README.md#run-it)) | dry run. With `real` about $0.18 |
| `bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/04` | homework 2, our decision (the same folder) | no GPU, about 30 calls to language models |

- **Show this list in the terminal:** `bash cohorts/2026/00-homework/rerun.sh`
- **Only run, save nothing on GitHub:** put `NO_PUSH=1` before the line.
- **After a new run, delete the old one:** [only the newest run is kept](#only-the-newest-run-is-kept).
- **Another setting of a notebook** also goes before the line, for example `HW3_SHAPE=wide`.
- The costs are from our own runs or are estimates. The price of today is on the [price page](https://nebius.com/spot-prices).

### Only the newest run is kept

Decided by the owner on 1 January 2027. The folders `runs/` hold the newest proof of each result. What the older runs showed stays written in the notes, and their
files stay in the history of Git.

```mermaid
flowchart LR
    A["New run<br/>gets its own folder"] --> B["Compare it with<br/>the run before"]
    B --> C["Put the new numbers<br/>into the pages"]
    C --> D["git rm the old folder"]
    D --> E["rerun.sh check<br/>compares pages and files"]
```

| Result | Kept here | Deleted, [still in the history](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/aa4a4d3/cohorts/2026/00-homework) |
|---|---|---|
| Homework 1 | `20270101T000815Z` | three runs of 22 December, one of 31 December |
| Homework 2 | `answers.json` and `pictures.jpg` of 1 January | two picture sheets of 31 December |
| Homework 3 | `hw3-course-2` | `hw3-course-1`, the same 200 pictures |
| Our voices | `hw3-voice-course-2`. Also the run with all 200 before it: only that one proves the interruption, and a test uses it | the first look with 5 recordings |
| Our videos | `hw3-videos-tall`, `hw3-film` | an older copy of the same film |
| Experiments | the last try of the AI scene, the 10 study cards | the first try of the AI scene, which Nebius had stopped |

To delete an old run yourself:

```bash
git rm -r cohorts/2026/00-homework/hw3/runs/<name>
git commit -m "Delete an old run"
git push origin homework
```

---

## Status tracker

The questions in full, how each number was measured, and the text for the form: [ANSWERS.md](ANSWERS.md). The homeworks say
"any honest answer counts" (HW1, HW3), and HW2 says "select the closest option".

| HW | Question | My answer | Evidence (cell / file) |
|---|---|---|---|
| 1 | Q1 Idea (2–3 sentences) | Cover pictures for the topics of Learn-AI | [answers.json](hw1/runs/20270101T000815Z/answers.json), notes in [hw1](hw1/README.md) |
| 1 | Q2 Model | Sana 1.6B | same file |
| 1 | Q3 Modality | Image | same file |
| 1 | Q4 How run (Endpoint / DevLab / Job) | Endpoint | same file |
| 1 | Q5 GPU | L40S | same file |
| 1 | Q6 Median generation time (s) | 1.84 | same file |
| 1 | Q7 Projected cost per asset at N = 1000 (USD) | 0.000423 | same file |
| 2 | Q1 Tool calls with an Endpoint | 3 | [answers.json](hw2/answers.json), notes in [hw2](hw2/README.md) |
| 2 | Q2 Images from a Job | 4 | same file |
| 2 | Q3 Cost per image with a Job | $0.03 (0.0303) | same file |
| 2 | Q4 PASS count, shorter brief | 2 | same file |
| 2 | Q5 Matching verdicts out of 15 | 15 | same file |
| 2 | Q6 Reviews with one batch | 2, no video | same file |
| 3 | Q1 Elapsed minutes | 19.70 | [summary.json](hw3/runs/hw3-course-2-7469c71d0c3a/summary.json), notes in [hw3](hw3/README.md) |
| 3 | Q2 Peak parallel Spot Jobs | 4 | same file |
| 3 | Q3 Total cost incl. recovery + reviews (USD) | 1.5512 | same file |
| 3 | Q4 Redrawn pictures | 0 | same file |

### Run everything again to verify it

One homework at a time. Start the next one only when the last one is pushed and compared. All three cost about $2 (estimate).

| Homework | Must be the same | May change | Verified |
|---|---|---|---|
| 1 | the 10 pictures | times and cost a little | ✅ [1 January 2027](hw1/README.md#verified-by-a-second-run) |
| 2 | Q1, Q2 and Q5 | the pictures, and some verdicts, because an AI writes the prompts and judges | ✅ [1 January 2027](hw2/README.md#verified-by-a-second-run), all six answers equal |
| 3 | Q2, Q4 and the 200 pictures | minutes and cost a little, and some verdicts | ✅ [1 January 2027](hw3/README.md#verified-by-a-second-run), all 200 pictures identical |

**Homework 1,** about 5 minutes, at most $0.07:

```bash
bash cohorts/2026/00-homework/rerun.sh hw1 real
```

**Homework 2,** about $0.35. The second notebook needs no GPU:

```bash
bash cohorts/2026/00-homework/rerun.sh hw2/03 real && bash cohorts/2026/00-homework/rerun.sh hw2/04
```

**Homework 3,** about 20 minutes and $1.55. It needs a new name. With the old name it only shows the finished run:

```bash
HW3_RUN=hw3-course-3 bash cohorts/2026/00-homework/rerun.sh hw3/05 real
```

After each run the lists must show nothing that is `RUNNING`.

**An old Endpoint is still running?** On 1 January 2027 one from December was, and a running GPU costs money all the time. **Stop** it.
It keeps its settings, and the GPU is not billed while it is stopped. Mounted volumes still are
([Nebius docs](https://docs.nebius.com/serverless/maintenance/stop-start)):

```bash
nebius ai endpoint list
nebius ai endpoint stop --id <endpoint-id>
# start it again later: nebius ai endpoint start --id <endpoint-id>
# only if you never need it again: nebius ai endpoint delete --id <endpoint-id>
```

---

## Glossary for beginners

| Word | Meaning |
|---|---|
| **[Endpoint](https://console.nebius.com/serverless/endpoint)** | A GPU server that stays up and answers requests. **Bills every second it is `RUNNING`, even idle.** |
| **[Job](https://console.nebius.com/serverless/job)** | A GPU task that runs a script once and stops by itself. Bills only while it runs. |
| **DevLab** | A JupyterLab on a GPU. Bills at the regular price; a *stopped* DevLab still bills its disk. |
| **[Spot](https://nebius.com/spot-prices) / preemptible** | Cheaper GPU that Nebius can take back at any time. Your code must survive that (HW3). |
| **Bucket** | Nebius Object Storage, S3-compatible. The `aws` CLI talks to it. In `.env`, `BUCKET` is the **name only**, no `s3://`. |
| **[Token Factory](https://tokenfactory.nebius.com/)** | Nebius LLM API used by the agent and the judge. Needs `NEBIUS_API_KEY`. [Examples](https://docs.tokenfactory.nebius.com/api-reference/examples/overview). |
| **Fixed cost F / variable cost c** | Startup + model load are paid once per run (F); generation is paid per asset (c). Cost per asset = **F/N + c**. Source: [lesson 05](../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md#from-time-to-money). |

---

## Part 0 — One-time setup

> **Goal:** one container where `python`, `uv`, `nebius` and `aws` all work, inside Jupyter too.
> **Time:** about 20 minutes the first time, 1 minute after that.
> **Details:** [`.devcontainer/README.md`](../../../.devcontainer/README.md)

| # | Step | How often |
|---|---|---|
| 0.1 | [Get the code](#01-get-the-code) | once |
| 0.2 | [Start the container](#02-start-the-container) | every session |
| 0.3 | [Install tools and Python packages](#03-install-tools-and-python-packages) | every new container |
| 0.4 | [Create `.env` with your project ID](#04-create-env-with-your-project-id) | once |
| 0.5 | [Log in to Nebius](#05-log-in-to-nebius) | once per volume |
| 0.6 | [Create a bucket](#06-create-a-bucket) | once |
| 0.7 | [Storage key for the `aws` CLI](#07-storage-key-for-the-aws-cli) | once per volume |
| 0.8 | [Check and start Jupyter](#08-check-and-start-jupyter) | every session |

### 0.1 Get the code

```bash
git clone https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation.git
cd DataTalksClub-production-ai-agents-for-media-generation
git switch homework
```

### 0.2 Start the container

Run on the **host**, from the repo folder. PowerShell:

```powershell
$ProjectDir = (Get-Location).Path
docker run -it --gpus all `
  -p 127.0.0.1:8888:8888 `
  --mount "type=bind,source=$ProjectDir,target=/work" `
  --mount "type=volume,source=media-agents-nebius,target=/root/.nebius" `
  --mount "type=volume,source=media-agents-aws,target=/root/.aws" `
  --workdir /work --entrypoint /bin/bash `
  pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime
```

<details>
<summary>Bash / macOS / Linux version</summary>

```bash
docker run -it --gpus all \
  -p 127.0.0.1:8888:8888 \
  --mount "type=bind,source=$PWD,target=/work" \
  --mount "type=volume,source=media-agents-nebius,target=/root/.nebius" \
  --mount "type=volume,source=media-agents-aws,target=/root/.aws" \
  --workdir /work --entrypoint /bin/bash \
  pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime
```
</details>

> [!NOTE]
> - `-p 127.0.0.1:8888:8888` lets your browser reach Jupyter, only from your own machine.
> - The two **volumes** keep your Nebius login and AWS keys when the container is removed.
>   Only `/work` (the repo) is your files; everything else in the container is thrown away.
> - No local GPU? Drop `--gpus all`. The course GPUs run on Nebius, not on your laptop.

### 0.3 Install tools and Python packages

```bash
bash .devcontainer/scripts/bootstrap-plain-docker.sh       # aws, nebius and uv into /usr/local/bin
uv sync --inexact --extra notebooks                         # course packages into /work/.venv
source /work/.venv/bin/activate
```

✅ `which aws nebius uv python` prints four paths.

Only the lessons that run a model on **your own** GPU need torch too: add `--extra gpu` (several GB). Our homeworks use the GPUs of Nebius.

**uv warns that `VIRTUAL_ENV` does not match?** This is harmless. `.venv` was made when the folder had another path, and in the container the same
folder is called `/work`. uv uses the right `.venv` anyway. This makes it new, and repairs start files like `jupyter` too. It may load the large
packages again, so do it only when nothing is running:

```bash
cd /work
deactivate
rm -rf .venv
uv sync --extra notebooks
source .venv/bin/activate
```

### 0.4 Create `.env` with your project ID

```bash
cp -n .devcontainer/env.example .env       # git-ignored: never commit it
cp -n 02-multi-agent-media-workflows/code/.env.example 02-multi-agent-media-workflows/code/.env
```

`-n` keeps a file that is already there. Open `.env` and set `NEBIUS_PROJECT_ID`. To find it: [console.nebius.com](https://console.nebius.com)
→ expand the project list → **⋮** next to your project → **Copy project ID**
([Nebius docs](https://docs.nebius.com/iam/manage-projects#how-to-get-a-project-id)).

Then open `02-multi-agent-media-workflows/code/.env` and set `NEBIUS_API_KEY`, the key of the agent and the judge. You make it at
[Token Factory](https://tokenfactory.nebius.com/).

> [!TIP]
> **Which `.env`?** The notebooks of homework 2, 3 and 4 read only `02-multi-agent-media-workflows/code/.env`.
> `mediactl` reads `/work/.env` first, then `*/.env`, then `*/code/.env`. The **first** file with a value wins, and an empty line counts
> as not set. So `BUCKET` has to be **the same** in both files. `mediactl doctor` compares them.
> Module 1 scripts do **not** load `.env` by themselves (see
> [`01-.../code/.env.example`](../../../01-consistent-media-generation-on-serverless-gpus/code/.env.example));
> load it into your shell with `set -a; source <file>; set +a`.

### 0.5 Log in to Nebius

```bash
bash .devcontainer/mediactl auth           # no browser needed; open the printed link on your host
nebius config get parent-id                # must equal your NEBIUS_PROJECT_ID
nebius ai endpoint list                    # works (empty is fine) = login OK
```

> **Why the Nebius CLI?** The course library `nebius-serverless` reads your project from the CLI
> profile ([2.3 Setup](../../../02-multi-agent-media-workflows/03-gpu-tools.md#setup)), and the notebook
> helpers call `nebius` themselves (`agent_endpoints()`, cleanup, `nebius ai job logs`).

### 0.6 Create a bucket

Names are shared by everyone, so pick a unique one (lowercase, digits, `-`).
Course reference: [lesson 1.4](../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md#set-up-the-cli-and-the-bucket).

```bash
nebius storage bucket list                         # already have one? reuse it
nebius storage bucket create --name <your-unique-bucket>
for f in .env 02-multi-agent-media-workflows/code/.env; do   # name only, no s3://
  sed -i '/^BUCKET=/d' "$f" && printf '\nBUCKET=%s\n' '<your-unique-bucket>' >> "$f"
done
```

`BucketAlreadyExists` → the name belongs to another account; add a suffix and try again.

### 0.7 Storage key for the `aws` CLI

The notebooks copy Job results with `aws s3 cp`, so `aws` needs a key. Keys belong to a
**service account** that is in the **`editors`** group. Source:
[service accounts](https://docs.nebius.com/iam/service-accounts/manage) ·
[access keys](https://docs.nebius.com/iam/service-accounts/access-keys).

> [!IMPORTANT]
> Replace `<...>` with **real values**. Typing `<tenant-id>` literally makes bash fail with
> `syntax error near unexpected token 'newline'`. Run all of 0.7 in **one** shell: the variables
> are lost when the shell closes.

**a) Service account**

```bash
nebius iam service-account create --name course-sa
export SA_ID=$(nebius iam service-account get-by-name --name course-sa --format jsonpath='{.metadata.id}')
echo "SA_ID=$SA_ID"                          # serviceaccount-...
```

**b) Add it to `editors`**

```bash
nebius iam v2 tenant list                     # copy the tenant metadata.id (tenant-...)
export TENANT_ID=<tenant-...>
export EDITORS_ID=$(nebius iam group get-by-name --name editors --parent-id "$TENANT_ID" --format jsonpath='{.metadata.id}')
echo "EDITORS_ID=$EDITORS_ID"                 # group-... ; stop if empty
nebius iam group-membership create --parent-id "$EDITORS_ID" --member-id "$SA_ID"
```

**c) Access key → `aws` profile `nebius`** (the secret never appears on screen)

```bash
export KEY_ID=$(nebius iam v2 access-key create --account-service-account-id "$SA_ID" \
  --description 'AWS CLI key' --format jsonpath='{.metadata.id}')
echo "KEY_ID=$KEY_ID"                          # must not be empty
aws configure set aws_access_key_id \
  "$(nebius iam v2 access-key get --id "$KEY_ID" --format jsonpath='{.status.aws_access_key_id}')" --profile nebius
aws configure set aws_secret_access_key \
  "$(nebius iam v2 access-key get --id "$KEY_ID" --format jsonpath='{.status.secret}')" --profile nebius
aws configure list --profile nebius            # keys show as ****XXXX
```

> Use `iam v2 access-key`: the old `iam access-key` command is deprecated
> ([CLI reference](https://docs.nebius.com/cli/reference/iam/access-key/create)).

### 0.8 Check and start Jupyter

```bash
bash .devcontainer/mediactl init               # writes Nebius S3 endpoint + region into ~/.aws
bash .devcontainer/mediactl doctor             # PASS tools, nebius, s3, notebooks, api-key
export AWS_PROFILE=nebius                      # notebooks run `aws s3 ...`
uv run python -m jupyterlab --ip=0.0.0.0 --port=8888 --allow-root --no-browser
```

Open the `http://127.0.0.1:8888/lab?token=...` link that Jupyter prints.

✅ **Part 0 is done when** `doctor` prints only PASS. A `WARN` beside `notebooks` or `api-key` means: homework 1 works, but 2 to 4 do not yet.

<details>
<summary><b>Every-session checklist</b> (after the first time)</summary>

```bash
# host
docker run ...                                   # 0.2
# container
bash .devcontainer/mediactl setup && export AWS_PROFILE=nebius   # programs, packages, login, settings, check
uv run python -m jupyterlab --ip=0.0.0.0 --port=8888 --allow-root --no-browser
```
</details>

---

## Part 1 — Homework 1: GPU Media Worker

**Source:** [HW1 page](../homework/01-consistent-media-generation-on-serverless-gpus/homework.md) ·
[lesson 02](../../../01-consistent-media-generation-on-serverless-gpus/02-first-generation.md) ·
[lesson 05](../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md)

| Step | Do this | Note |
|---|---|---|
| 1 | Pick a creative idea (card, comic, product shot, …). | You can reuse it in HW3. |
| 2 | Pick a model. **Easiest path:** [Sana](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers) + the lesson 02 notebook — it records the times for you. | `code/nb-first-generation-local.ipynb` or `-devlab.ipynb` |
| 3 | Prefer a **preemptible (spot)** GPU ([live prices](https://nebius.com/spot-prices)). | Cookbook templates and the lesson 04 Job are spot by default; a DevLab is regular price. |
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

### HW1 run log

| Run | Date | Endpoint | Startup | Model load | Median gen (s) | Notes |
|---|---|---|---|---|---|---|
| 1 | 2026-12-22 | Sana, L40S, restarted (token `…X25W`) | not recorded | 54.51 s (wait in step 2) | **1.84** | First call 5.79 s (warm-up outlier), others 1.77–1.95 s. Stopped at step 5: no clock cell yet, so no Q7. Notebook replaced by run 2. |
| 2 | 2026-12-22 | Sana, L40S, restarted | 19.37 s (wrong) | 7.32 s | 1.87 | The clock was started by hand, too late. |
| 3 | 2027-01-01 | Sana, L40S, new, ordered by code | 150.95 s | 37.60 s | **1.86** | Q7 = $0.000428. At most $0.064 for the run. |
| 4 | 2027-01-01 | Sana, L40S, new, ordered by code | 156.65 s | 37.32 s | **1.84** | **Use these numbers.** Run again to verify: 10 of 10 files identical, Q7 = $0.000423. At most $0.068. |


---

## Part 2 — Homework 2: Media Agent

**Source:** [HW2 page](../homework/02-multi-agent-media-workflows/homework.md) ·
lessons [2.1](../../../02-multi-agent-media-workflows/01-environment-preparation.md) →
[2.4](../../../02-multi-agent-media-workflows/04-judge-loop.md) ·
notebooks [`03-gpu-tools.ipynb`](../../../02-multi-agent-media-workflows/code/03-gpu-tools.ipynb),
[`04-judge-loop.ipynb`](../../../02-multi-agent-media-workflows/code/04-judge-loop.ipynb)

> [!IMPORTANT]
> Do **not** change the spot H100, [Sana](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers), the 832×480 keyframe size or the seed in `gen.py`.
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

### Pull, run and push the judge notebook

Run this in the main folder of the repository. It answers Q4, Q5 and Q6. It needs no GPU, only your
`NEBIUS_API_KEY` in `02-multi-agent-media-workflows/code/.env`.

**1. Pull**

```bash
git switch homework
git status
git pull
```

If `git status` lists changed files, run `git stash` before `git pull`. It puts your changes aside, and
`git stash pop` brings them back later.

**2. Run**

```bash
uv sync --extra notebooks
uv run python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2/04-judge-loop.ipynb
```

Or open the notebook in Jupyter and choose **Restart Kernel and Run All Cells**.

**3. Push the results**

```bash
git add cohorts/2026/00-homework/hw2/04-judge-loop.ipynb cohorts/2026/00-homework/hw2/answers.json
git commit -m "HW2: real run of the judge notebook"
git push
```

> [!CAUTION]
> Never commit `.env`. This repository is public. More notes: [hw2/README.md](hw2/README.md).

**Learning in public (optional):** run the agent on your HW1 idea with your own judge brief; post what the judge caught or missed.

---

## Part 3 — Homework 3: Factory Scale Challenge

**Source:** [HW3 page](../homework/03-batch-media-generation-at-scale/homework.md) ·
[Module 3 README](../../../03-batch-media-generation-at-scale/README.md#run-from-your-own-nebius-account) ·
lessons [3.1](../../../03-batch-media-generation-at-scale/01-batch-jobs.md) ·
[3.2](../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md) ·
[3.3](../../../03-batch-media-generation-at-scale/03-optimizing-cost.md) ·
[3.4](../../../03-batch-media-generation-at-scale/04-run-limits.md)

> [!IMPORTANT]
> The course's judge, `google/gemma-3-27b-it`, does not exist in Token Factory any more. Nebius
> [removed it](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) on 21 December 2026. Our notebooks 05 and 06 use
> the replacement `zai-org/GLM-5.3-Flash`. More: [hw3/README.md](hw3/README.md#what-was-repaired).

**You need:** credits, a bucket, a [Token Factory](https://tokenfactory.nebius.com/) key, and **Spot quota checked before submitting**.
Look at the [live spot price](https://nebius.com/spot-prices) before the run, and watch the run on the [Jobs page](https://console.nebius.com/serverless/job).

1. **Prepare orders.** Start from [`kids.csv`](../../../examples/mediafactory/data/kids.csv) (200 rows, without texts). We took the [list of module 1](../../../01-consistent-media-generation-on-serverless-gpus/assets/kids.csv), which has the texts already. Keep each `id`; fill `wish`, `greeting`, `prompt`. Validate with `load_kids`. Steps: `--step text --step illustration`.
2. **Set limits before launch:** budget, deadline, minimum judge pass rate. Justify the pass rate (3.3's judge passed 12 of 25; a 70% floor stopped the recorded 3.4 run after five).
3. **Split** into groups (e.g. 8 × 25). One Spot GPU → one group at a time. Each Job: a timeout and `--preemptible --follows-spot-price`.
4. **Interrupt one group**: after a few PNGs reach the bucket, cancel that Job and wait for it to stop. Save the IDs with a complete PNG.
5. **Resume**: give the replacement Job **only the missing IDs**.
6. **Prove it**: read the IDs the replacement actually drew from its illustration timings. IDs on both lists = redraws. Check the original PNGs keep the same fingerprints (as in 3.2).
7. **Judge**: use `review_picture` from [`batch_costs.py`](../../../03-batch-media-generation-at-scale/code/batch_costs.py) with your own brief (code on the HW3 page). Create the judge once and reuse it.
8. **Measure**: elapsed time from the first submit to the final outcome (including waits); cost = every illustration attempt (incl. interrupted Job + replacement) + review fees.
9. **Write `summary.json`** using the template on the HW3 page. `completed_records` = distinct orders with a complete PNG; `accepted_illustrations` = those that passed the judge.

### Pull, run and push the homework 3 notebooks

Run these from the repository folder. First get the newest files:

```bash
git pull
```

**1. The course notebooks.** 01 and 02 start paid GPU Jobs. Run them one after the other:

```bash
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/01-batch-jobs.ipynb
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/02-spot-resume.ipynb
```

03 and 04 replay the course's recorded example. They are free and start no GPU:

```bash
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/03-batch-costs.ipynb
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/04-run-limits.ipynb
```

**2. The homework notebook, 05.** The first command only checks login, bucket, judge and today's price. The second one is the
real run and costs about $1.55. Use a new name each time:

```bash
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-course.ipynb
HW3_RUN=hw3-course-3 HW3_REAL=yes uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-course.ipynb
```

The extra sample, 06, has the same two commands in its [notes](hw3-learn-media/README.md#run-the-sample). The commands of our own
project, 07, are [there too](hw3-learn-media/README.md#our-own-project-notebook-07).

**Watch the Jobs** in a second terminal, or on the [Jobs page](https://console.nebius.com/serverless/job):

```bash
watch -n 10 nebius ai job list
nebius ai job cancel <job-id>     # only if you stop a notebook early
```

**3. Save the results:**

```bash
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: notebooks run"
git push origin homework
```

---

## Clean up after every session

```bash
nebius ai endpoint list      # no Endpoint should be RUNNING
nebius ai job list           # no unfinished Job
```

The same in the browser: [Endpoints](https://console.nebius.com/serverless/endpoint) and [Jobs](https://console.nebius.com/serverless/job).

Delete leftovers with the "Clean up" cell from lesson 2.3. Delete DevLabs you no longer need, remove
temporary bucket data, and check **Billing → Usage** the next day.

---

## Troubleshooting

Messages of one homework: [homework 1](hw1/README.md#troubleshooting) · [homework 2](hw2/README.md#troubleshooting) ·
[homework 3](hw3/README.md#troubleshooting). The container: [.devcontainer](../../../.devcontainer/README.md#troubleshooting).

### Log in again

This is the most common one. The login at Nebius ends after some time, and the notebooks stop **before** they order anything:

```bash
nebius iam whoami --no-browser   # open the link that it prints, and log in
```

When it prints your account, start the same command again.

### Do `nebius` and `aws` work?

They have two different logins, so one can work while the other fails. This changes nothing and costs nothing:

```bash
nebius iam whoami --no-browser   # the login: prints your account
aws s3 ls --profile nebius       # the storage key: prints your buckets
bash .devcontainer/mediactl doctor   # all together, also the .env of the notebooks
```

Something fails? [Six single checks, a diagram and the messages of both programs](../../../.devcontainer/README.md#do-nebius-and-aws-work).

### Git

| Symptom | Cause | Fix |
|---|---|---|
| `nothing to commit, working tree clean` after a run | the run stopped with an error, so the notebook was not saved | read the last lines of the error, repair it, run again |
| `git push`: `rejected ... fetch first` | somebody else pushed before you | `git pull --no-rebase origin homework`, then `git push origin homework` |
| `CONFLICT (content)` in a notebook | two computers, or you and an AI, changed the same notebook | To keep your version: `git merge --abort`, then `git pull --no-rebase --no-edit -X ours origin homework`, then `git push origin homework` |
| `git pull`: `Your local changes ... would be overwritten by merge` | a file is changed here and on GitHub | `git diff` shows your changes. To keep them: `git stash`, `git pull`, `git stash pop` |
| `git add` refuses `00-homework/...`: `beyond a symbolic link` | `00-homework` is only a link | write `git add cohorts/2026/00-homework` |

### Setup (Part 0)

| Symptom | Cause | Fix |
|---|---|---|
| `NEBIUS_PROJECT_ID: Set NEBIUS_PROJECT_ID (environment or .env)` | `.env` missing or the key is empty | [0.4](#04-create-env-with-your-project-id) |
| `syntax error near unexpected token 'newline'` | a `<placeholder>` was pasted literally | replace every `<...>` with a real value |
| `Invalid nid format '--format'` / `'' is invalid for memberId` | a variable was empty, so the next flag became its value | `echo` each variable; re-run in the same shell |
| `BucketAlreadyExists` | another account owns that name | add a unique suffix ([0.6](#06-create-a-bucket)) |
| `command tenant is deprecated` warning | old CLI command | use `nebius iam v2 tenant list` |
| Browser can't open `localhost:8888` | port not published | add `-p 127.0.0.1:8888:8888` ([0.2](#02-start-the-container)) |
| `aws`: `Unable to locate credentials` | `aws` looks in the default profile, but the key is in the profile `nebius` | `export AWS_PROFILE=nebius`. Do not use `aws login`: it is for Amazon accounts |
| ``warning: `VIRTUAL_ENV=…/.venv` does not match the project environment path `.venv` `` | Harmless: uv uses the right `.venv`. The folder had another path when `.venv` was made, for example outside of the container, and inside it is called `/work` | Nothing, `rerun.sh` shows it no more. Or make `.venv` new: [0.3](#03-install-tools-and-python-packages) |
| `Failed to spawn: jupyter` (os error 2) | the start file of Jupyter in `.venv` is missing or names a folder that is gone, for example after a move | `python -m nbconvert` in place of `jupyter nbconvert`; full repair: `uv sync --extra notebooks --reinstall` |
| `AccessError: Authentication or permission failed` | the login has probably expired, or the profile has the wrong project | [log in again](#log-in-again), then start Jupyter again from the same shell. `nebius config get parent-id` must show your project |
| Login / keys gone after restart | container started without the volumes | use both `--mount type=volume` lines ([0.2](#02-start-the-container)) |

### Notebooks (Parts 1–3)

| Symptom | Fix | Source |
|---|---|---|
| `No project: there is no Nebius CLI profile` / `Project or region configuration is missing` | `bash .devcontainer/mediactl auth`, then restart the kernel | [2.3 failures](../../../02-multi-agent-media-workflows/03-gpu-tools.md#common-failures-and-recovery) |
| `FileNotFoundError: 'nebius'` or `'aws'` | run `bash .devcontainer/mediactl setup`; start Jupyter from that shell | [.devcontainer README](../../../.devcontainer/README.md) |
| `CalledProcessError` from `aws s3 cp` | `export AWS_PROFILE=nebius`; check `BUCKET`; `mediactl doctor` | 2.3 failures |
| `BUCKET` / volume / "bucket not found" errors | bucket **name only**, no `s3://`; `aws s3 ls s3://<bucket>` | 2.3 failures |
| Endpoint `STOPPED` / connection error | spot GPU was taken back: run again, or `pricing="on-demand"` | 2.3 failures |
| `RuntimeError: Job ... ended FAILED` | `nebius ai job logs <job-id>` | 2.3 failures |
| `NotEnoughResources` | no free GPU: retry later or on-demand | 2.3 failures |
| `google/gemma-3-27b-it is unavailable on this account` | the model was removed: use `zai-org/GLM-5.3-Flash`, as in [`factory.py`](hw3/factory.py) | [Nebius notice](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) |
| Error 529 `System is overloaded` | the model is busy: our notebooks wait and ask the same model again | [hw2 notes](hw2/README.md#what-was-repaired) |
| `SSLError: CERTIFICATE_VERIFY_FAILED` | add an empty `REQUESTS_CA_BUNDLE=` to `.env`, rerun setup | 2.3 failures |
| `Invalid value for '--kids'` in Job logs | `kids.csv` not at that bucket path | [1.4 what breaks](../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md#what-breaks-and-how-to-fix-it) |

---

## Keeping this fork in sync

```bash
git fetch upstream
git push origin upstream/main:main   # fork main = upstream main
git switch homework
git merge upstream/main
```

`.gitattributes` keeps line endings LF, so these merges stay clean.

---

## Safety rules

- Never commit `.env`, access keys, Endpoint tokens or credential JSON files (they are git-ignored; still check `git status`).
- Never put secrets in screenshots or Learning in Public posts.
- Stop what you start. An idle Endpoint still bills.

---

## Submission checklist

For each homework, before you press submit:

- [ ] Every question answered from **your own run** (HW2: closest option).
- [ ] Notebooks with outputs committed and pushed to `homework`; link ready.
- [x] HW3: `summary.json` filled (template on the [HW3 page](../homework/03-batch-media-generation-at-scale/homework.md#summaryjson-template)).
- [ ] Learning in Public post link (optional; example posts are at the end of each homework page).
- [ ] `git status` shows **no** `.env`, keys or credentials files.
- [ ] [Clean up](#clean-up-after-every-session) done; nothing `RUNNING`.

Submit: [module1](https://datatalks.club/courses/production-ai-agents-generative-media/2026/homework/module1) ·
[module2](https://datatalks.club/courses/production-ai-agents-generative-media/2026/homework/module2) ·
[module3](https://datatalks.club/courses/production-ai-agents-generative-media/2026/homework/module3)

---

## What comes next

- **The three projects:** what each one can take from here is in [START-HERE.md](START-HERE.md#6-what-each-project-can-take).
- **After 1 February 2027** Nebius no longer supports one command that the course's code uses as a rescue. What it means: [START-HERE.md](START-HERE.md#5-traps-that-we-already-paid-for).
- **Module 4:** [evaluation, observability, production](../../../04-evaluation-observability-production/README.md). Our copy is in [hw4](hw4/README.md) and is
  done. The course's files still name the removed judge `google/gemma-3-27b-it`, ours use its replacement.
- **Capstone**: [projects/README.md](../../../projects/README.md) · [ideas](../../../projects/ideas.md) ·
  [proposal template](../../../projects/proposal-template.md). The attempts close on **11 January, 18 January and 1 February 2027**, each at 23:00 UTC ([cohort.yaml](../cohort.yaml)).

---

## References

| Topic | Link |
|---|---|
| Course repo (upstream) | <https://github.com/DataTalksClub/production-ai-agents-for-media-generation> |
| Cohort dates and deadlines | [cohorts/2026/README.md](../README.md) · [cohort.yaml](../cohort.yaml) |
| Container kit | [.devcontainer/README.md](../../../.devcontainer/README.md) |
| Nebius project ID | <https://docs.nebius.com/iam/manage-projects#how-to-get-a-project-id> |
| Service accounts + `editors` | <https://docs.nebius.com/iam/service-accounts/manage> |
| Access keys (Object Storage) | <https://docs.nebius.com/iam/service-accounts/access-keys> |
| Serverless AI Cookbook templates | <https://github.com/nebius/serverless-ai-cookbook/blob/main/templates/README.md> |

### Sites

| Site | What for |
|---|---|
| [nebius.com](https://nebius.com/) | product pages |
| [Nebius console](https://console.nebius.com/) | Jobs, Endpoints, buckets, quotas, billing |
| [Jobs in the console](https://console.nebius.com/serverless/job) | watch the Jobs of homework 2 and 3 |
| [Endpoints in the console](https://console.nebius.com/serverless/endpoint) | watch the Endpoints of homework 1 and 2 |
| [Nebius prices](https://nebius.com/prices) | normal prices per hour |
| [Nebius spot prices](https://nebius.com/spot-prices) | live spot prices. They can change every 15 minutes, so look right before a run |
| [How spot prices work](https://docs.nebius.com/signup-billing/spot-prices) | read them with the CLI or the API |
| [Token Factory](https://tokenfactory.nebius.com/) | language models for the agent and the judge, and the key `NEBIUS_API_KEY` |
| [Token Factory examples](https://docs.tokenfactory.nebius.com/api-reference/examples/overview) | how to call it for text, pictures, embeddings and files |
| [Tavily](https://app.tavily.com/) | web search for agents. Not found in the course files, kept for our projects |

### Models on Hugging Face

| Model | Makes | Where the course uses it |
|---|---|---|
| [Sana 1.6B, diffusers](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers) | pictures | **homework 1, 2 and 3**: this is the version that the code loads |
| [Wan2.2 I2V A14B](https://huggingface.co/Wan-AI/Wan2.2-I2V-A14B-Diffusers) | video from a picture | lesson 1.4, step `clip` |
| [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M) | speech | lesson 1.4, step `greeting` |
| [ACE-Step 1.5](https://huggingface.co/ACE-Step/Ace-Step1.5) | music | in the model list of module 1 |
| [Qwen-Image-Edit-2511](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) | changes a picture | in the model list of module 1 |
| [Gemma 3 27B](https://huggingface.co/google/gemma-3-27b-it) | text, looks at pictures | the old judge of module 3. Nebius [removed it](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) from Token Factory on 21 December 2026. Our notebooks 05 and 06 use GLM-5.3-Flash |

The names come from [`models.py`](../../../01-consistent-media-generation-on-serverless-gpus/code/models.py) and
[`module2.py`](../../../03-batch-media-generation-at-scale/code/module2.py). More links, not found in the course files:

- [Sana 1.6B, original version](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px) and
  [all models of its makers](https://huggingface.co/Efficient-Large-Model). Our code needs the diffusers version above.
- [Qwen2.5-Omni 7B](https://huggingface.co/Qwen/Qwen2.5-Omni-7B): understands text, pictures, sound and video, and answers with
  text or speech.
