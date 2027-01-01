# Checklist 4: trust the judge, then decide go or no-go

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). Details are in the [notes of module 4](README.md). Module 4 has no homework.
> Written with the help of an AI, checked on 2027-01-01. Steps M2 and M3 ran for real, the steps after them only with an imitated judge.

## Contents

- [TL;DR](#tldr)
- [Crucial lessons](#crucial-lessons)
- [The logic](#the-logic)
- [What you need](#what-you-need)
- [Make it](#make-it)
- [Review it](#review-it)
- [Gotchas](#gotchas)
- [Use it in another project](#use-it-in-another-project)
- [Sources](#sources)

## TL;DR

First a person labels some pictures, then the judge looks at all. Each picture gets a trace with its time, cost and verdict. Goals that were written down **before** decide if real people may get the pictures.

## Crucial lessons

1. **Agreement and pass rate are two questions.** Agreement: is the judge right? Pass rate: are the pictures good? So they need different pictures.
2. **A label after the verdict is no label.** You would agree too easily.
3. **Not checked is not accepted.**
4. **Goals come before the numbers.** Who changes a goal afterwards has to say why.
5. **A no-go is a good result.** The check has worked before a customer saw the mistake.

## The logic

```mermaid
flowchart LR
    G["Goals<br/>written first"] --> D
    P["Finished run"] --> L["Person labels,<br/>blind"]
    L --> J["Judge looks<br/>at all"]
    J --> A["Agreement"]
    J --> T["Traces:<br/>time, cost, verdict"]
    A --> D{"Goals reached,<br/>no red row?"}
    T --> D
    D -- yes --> GO["Go"]
    D -- "goals yes, red row<br/>with owner and date" --> C["Go with<br/>conditions"]
    D -- no --> N["No-go:<br/>what first?"]
```

## What you need

| What | For | Comes from |
|---|---|---|
| `mlflow>=3.18,<3.19` | traces in a file on your computer | the [helper](../rerun.sh) adds it, or `uv run --extra tracing` |
| `pyyaml>=6.0,<7` | reads the goals | the project |
| `pillow>=13,<15`, `boto3>=1.35,<2` | pictures from the bucket | the project |
| `pydantic-ai-slim[openai,mcp]>=2.70,<3`, and `NEBIUS_API_KEY` | the judge | the project, and your `.env` |
| a finished run with fingerprints | the pictures | [homework 3](../hw3/CHECKLIST.md) |

Own code: [`own_run.py`](own_run.py). All measuring is done by the course's files in [module 4](../../../../04-evaluation-observability-production/README.md). No GPU is needed.

## Make it

- [ ] **M1 · 👤 person** Write the goals with a reason: success rate, time, cost for each accepted picture. *Done when:* they are saved before you see a result.
- [ ] **M2 · 🤖 AI** Choose the pictures for the person by chance, and take no picture twice. *Done when:* the same start number chooses the same pictures again.
- [ ] **M3 · 🤖 AI** Show picture and brief, and **not** the verdict: `bash cohorts/2026/00-homework/rerun.sh hw4/01`. *Done when:* the page with the pictures has no answer of the judge.
- [ ] **M4 · 👤 person** Write `PASS` or `RETRY` for each picture, with a reason. *Done when:* all ten are saved in `labels.csv`.
- [ ] **M5 · 👤 person** Start the judge for all others: `bash cohorts/2026/00-homework/rerun.sh hw4/01 real`. *Done when:* each picture has a verdict. Expected cost: about $0.13 (estimate), and it stops at $0.50.
- [ ] **M6 · 🤖 AI** Write one trace for each picture: text, drawing, judging, each with time and cost: `bash cohorts/2026/00-homework/rerun.sh hw4/02`. *Done when:* the sum of all traces is the cost of the run.
- [ ] **M7 · 🤖 AI** Fill in the five rows: goes on after a stop, safety, permissions, licences, AI mark: `bash cohorts/2026/00-homework/rerun.sh hw4/03`. *Done when:* each row has a proof, and each red row an owner and a date.

## Review it

- [ ] **R1 · 👤 person** Open each picture where you and the judge disagree. *Done when:* you know who was right. Your own label can be wrong too. Do not change it, write a note.
- [ ] **R2 · 👥 both** Count "you say `RETRY`, the judge says `PASS`". *Done when:* you have decided if this judge may work alone.
- [ ] **R3 · 🤖 AI** Were all labels the same? *Done when:* there are good and bad pictures among them. If not, add others before you trust the agreement.
- [ ] **R4 · 🤖 AI** Compare verdicts of identical files. *Done when:* the number of contradictions is known.
- [ ] **R5 · 👥 both** Read the list of things that fail. *Done when:* each has a next step: other words, another model, another seed, or do not order it.
- [ ] **R6 · 🤖 AI** Look at the slowest and the most expensive trace. *Done when:* you can say why.
- [ ] **R7 · 👤 person** Decide: go, go with conditions, or no-go. *Done when:* the decision and its reason stand in `slo.md` and `readiness.md`.

## Gotchas

| Trap | What to do |
|---|---|
| The pass rate looks like a grade for the judge | A low rate can mean bad pictures, a judge that is too strict, or both. Look at the pictures |
| Ten labels look exact | One other answer moves the agreement by 10 points |
| The time in the trace is short | The start of the Job is not in it. So add it to the cost |
| An example price of the course stays in the file | Use the price of your own run |
| Pictures of a stopped Job have no time | Leave the field empty. Never guess it |
| "No secrets found" | It means only that no known pattern was found |
| "For research purposes only" on the card of the model | Fine for a course, not for a product. Read the card on the day of your decision |

## Use it in another project

- **Every project needs its own labels.** A judge that is right about Christmas cards can be wrong about plots.
- Write the trace while the run is going, not afterwards as we did here. Then no time is missing.
- Fill in the course's [one-page brief](../../../../04-evaluation-observability-production/code/capstone_brief.md). It is made for the Capstone.
- Plan the AI mark from the beginning: a text next to the picture, a visible label, or data in the file.

## Sources

| Source | For |
|---|---|
| [Lesson 4.1: labels and judge](../../../../04-evaluation-observability-production/01-evaluating-media-quality.md) | M2 to M5, R1 to R3 |
| [Lesson 4.3: traces](../../../../04-evaluation-observability-production/03-tracing-mlflow.md) | M6, R6 |
| [Lesson 4.4: ready or not](../../../../04-evaluation-observability-production/04-production-readiness.md) | M1, M7, R7 |
| [MLflow: tracing](https://mlflow.org/docs/latest/genai/tracing/) | how traces work |
