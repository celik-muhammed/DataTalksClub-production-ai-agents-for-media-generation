# Module 4 for our own recordings: go or no-go? (my notes)

> The steps of [module 4](../hw4/README.md) with our [own project](../hw3-learn-media/README.md): 200 spoken explanations for pictures about machine learning. **No homework needs this folder.**
> Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results of all homeworks, the decisions with their reasons, and what the next projects can take.

> **Step by step:** [CHECKLIST.md](CHECKLIST.md) has the same as boxes to tick: how to make it, how to review it, and who does what, a person or an AI.

## Contents

- [TL;DR](#tldr)
- [What the run showed](#what-the-run-showed)
- [The big picture](#the-big-picture)
- [Run it](#run-it)
- [Where the money went](#where-the-money-went)
- [From "go with conditions" to "go"](#from-go-with-conditions-to-go)
- [What is different from hw4](#what-is-different-from-hw4)
- [The files](#the-files)
- [Troubleshooting](#troubleshooting)
- [What it cannot show](#what-it-cannot-show)
- [Sources](#sources)

## TL;DR

- **Question:** may real people get our 200 recordings?
- **Way:** the same as in module 4. Labels check the listening model, each text gets a diary with time and cost, and goals that were written down first decide.
- **Cost:** $0. One notebook reads files that are already in Git. No GPU, no login, no language model.
- **Answer:** **go.** All three goals are reached, and all five questions are green. The first answer was "go with conditions", because [the files had no AI mark](#from-go-with-conditions-to-go).
- 🟡 **One proof is weak:** only 1 of 20 labels was written without the suggestion of an AI.

## What the run showed

All three voice runs of 1 January 2027 together:

| Goal | Limit | Result | |
|---|---|---|---|
| Success rate | at least 0.90 | 0.995, 199 of 200 | ✅ |
| p95 time per text, speaking and listening | at most 10 s | 1.835 s | ✅ |
| Cost per accepted recording | at most $0.0075 | $0.005519 | ✅ |

The goals stand in [`observe.py`](../hw3-learn-media/studio/observe.py) since before the first real run, each with its reason.

- **The listening model is careful.** Labels and model agree on 16 of 20 recordings. It passed no recording that the labels refuse, and the 4 others were false alarms. A false alarm costs a repair, and a
  missed mistake would reach a learner. So this is the better side to be wrong on.
- **The newest run alone would flatter us.** It made only 4 recordings and used 196 again, so its own cost is $0.0009 for each accepted one. The honest number has all runs in it.
- **All five questions are green.** The last one was the AI mark: all 206 recordings and all 199 videos have it now.

Everything is in [`capstone_brief.md`](runs/hw3-voice-course-2-079365462d17/capstone_brief.md), one page in the form of the course.

## The big picture

```mermaid
flowchart TD
    V["hw3-learn-media<br/>3 voice runs, 200 recordings"] --> L["20 labels"]
    V --> T["A diary for each text<br/>time, cost, verdict"]
    L --> A["Is the listening<br/>model right? 16 of 20"]
    T --> G{"Goals reached?<br/>3 of 3"}
    G --> F{"Five questions<br/>5 green"}
    A --> B["The brief"]
    F --> D["Go"]
    D --> B
```

**The rule of the course:** a missed goal means no-go. Goals reached and a red row mean "go with conditions", if the row has a person and a date. Nothing red means go.

The words (label, trace, p95, SLO) are explained in the [notes of module 4](../hw4/README.md#the-big-picture).

## Run it

Free, without a login, in less than a minute. It works in the main folder of this repository, gets the newest files first and saves the result on GitHub:

```bash
git pull --ff-only origin homework && bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01
```

**Only look, save nothing on GitHub:**

```bash
NO_PUSH=1 bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01
```

**Look at the traces in your browser,** after the notebook has run. Open http://127.0.0.1:5000, choose the experiment with the name of the run, and set the time to **All time**. `Ctrl+C` stops it:

```bash
uv run --extra tracing mlflow server --backend-store-uri sqlite:///out/hw4-learn-media/mlflow.db --port 5000
```

**Label some recordings yourself,** before you look at a suggestion. This makes the weak proof stronger. Then run the notebook again:

```bash
bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media
```

## Where the money went

| Part | Cost | Share |
|---|---|---|
| start, models, waiting, interrupted Job | $0.7946 | 72.4% |
| first look with 5 recordings | $0.1841 | 16.8% |
| listen | $0.0939 | 8.5% |
| voice | $0.0256 | 2.3% |

Together $1.0982. Checking a recording costs more than speaking it, and both are small next to the start of the machine. So **checking everything is cheap, and many small Jobs are expensive.**

## From "go with conditions" to "go"

Both decisions are from 1 January 2027, with the same rule and the same goals:

| | AI mark | Decision |
|---|---|---|
| First run | no file had one | go with conditions |
| After [the marking](../hw3-learn-media/README.md#the-ai-mark-in-each-file) | 206 of 206 recordings, 199 of 199 videos, 5 of 5 example files | **go** |

Nothing was spoken or filmed again. Without the mark, the example files in Git are the old files, byte by byte.

- **Go does not mean that the law is met.** Since 2 August 2026 [the EU asks for a mark](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force). Ours is one
  layer without a signature, with a [code of the IPTC](https://cv.iptc.org/newscodes/digitalsourcetype/).
- **One thing should come before real people get the recordings:** some labels by a person alone. The rule of the course does not ask for it, but without them nobody knows how far to trust the listening model.

**Mark all files and decide again,** for example after new recordings. It costs $0, and it needs your [login](../README.md#05-log-in-to-nebius), because the recordings come from your bucket:

```bash
git pull --ff-only origin homework &&
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1 &&
HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2 &&
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/08 &&
bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01
```

## What is different from hw4

| hw4 | Here | Why |
|---|---|---|
| a judge looks at pictures | a model listens and writes down what it hears, and code compares the numbers | the product is sound |
| 10 labels for this step | the 20 labels that were already written | nothing new to do for the owner |
| goals of the course: 60 s, $0.012 | our own goals: 10 s, $0.0075 | a voice is faster and cheaper than a picture |
| one run | three runs counted together | the last one used 196 recordings again |
| three notebooks | one | nothing is paid, so there is no step to wait for |

## The files

| File | What it does |
|---|---|
| [`01-go-or-no-go.ipynb`](01-go-or-no-go.ipynb) | labels, time and cost, goals, five questions, decision |
| [`voice_run.py`](voice_run.py) | counts the runs together, compares the labels, looks for the mark. Tests in [`test_voice_run.py`](test_voice_run.py) |
| [`runs/`](runs/hw3-voice-course-2-079365462d17) | `slo.md`, `readiness.md`, `capstone_brief.md`, `evals.json` |
| [`own_run.py`](../hw4/own_run.py), [`observe.py`](../hw3-learn-media/studio/observe.py) | used again from the other folders: decision and brief, goals and traces |

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| `There is no notebook with the name hw4-learn-media/01` | Your files are older than this notebook | Use the command [above](#run-it), it begins with `git pull` |
| `Open this notebook from inside the course repository` | Jupyter was started in another folder | Use the command above |
| `No module named 'mlflow'` | The notebook was opened without the helper | Use the command above, it adds MLflow |
| The page of MLflow is empty | It shows only the last hour | Set the time to **All time** |
| The page of MLflow does not open in Docker | Only port 8888 is open there | Stop Jupyter, use `--host 0.0.0.0 --port 8888`, open http://127.0.0.1:8888 |

## What it cannot show

- **If a person trusts the listening model.** 19 of 20 labels are suggestions of an AI that the owner took over.
- **If the recordings are pleasant.** The model checks numbers and words, not the tone.
- **If the files on your computer still have their mark.** It reads the tables that the last run wrote, and the 5 example files in Git.
- **If our mark is enough for the law.** That is a question for a lawyer.

## Sources

| Source | For |
|---|---|
| [Lesson 4.4 of the course](../../../../04-evaluation-observability-production/04-production-readiness.md) | goals, five questions, the rule of the decision |
| [Our voice runs](../hw3-learn-media/runs/hw3-voice-course-2-079365462d17/README.md) | every number on this page |
| [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), [Whisper small.en](https://huggingface.co/openai/whisper-small.en) | both Apache 2.0, read on 1 January 2027 |
| [IPTC: digital source type](https://cv.iptc.org/newscodes/digitalsourcetype/) | the word for the mark |
| [Goodwin: Article 50 is in force](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force) | why a mark, a summary by a law firm |
