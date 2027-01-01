# Checklist 1: one GPU, ten pictures, the real cost

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). Details and proof are in the [notes of homework 1](README.md).
> Written with the help of an AI, checked on 2027-01-01.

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

Rent a GPU by code, make ten pictures with one style, measure every second, and delete the GPU. Then look at the pictures: they can be fast, cheap and still wrong.

## Crucial lessons

1. **The start costs more than the work.** 193.97 s to start, 1.84 s for one picture.
2. **A seed repeats a picture.** It does not make ten pictures match.
3. **Let code take the time.** Our first start time, taken by hand, was about seven times too low.
4. **The median hides the slow first picture,** so write both down.

## The logic

```mermaid
flowchart LR
    O["Order the GPU,<br/>the clock starts"] --> R["Wait until the<br/>model answers"]
    R --> G["Make 10 pictures,<br/>time each one"]
    G --> D["Delete the GPU,<br/>always"]
    D --> C["Cost per picture<br/>= F / N + c"]
    G --> L["Look: does it<br/>show the topic?"]
```

`F` is what one start costs, `N` is the number of pictures, `c` is what one more picture costs.

## What you need

| What | For | Comes from |
|---|---|---|
| `nebius-serverless>=0.2.1,<0.3` and the Nebius CLI | order and delete the Endpoint | the project, and the [setup](../README.md#03-install-tools-and-python-packages) |
| `requests>=2.31,<3`, `pillow>=13,<15` | ask for a picture and save it | the project |
| the extra `notebooks` | run the notebook | `uv run --extra notebooks` |
| a spot L40S, `1gpu-8vcpu-32gb`, $0.75 per hour | the model Sana | [prices](https://docs.nebius.com/compute/resources/pricing) |

The model itself runs in the course's container. You install no PyTorch on your computer. Own code: [`gpu_run.py`](gpu_run.py).

## Make it

- [ ] **M1 · 👤 person** Choose the idea and ten topics. *Done when:* each topic says what must be visible.
- [ ] **M2 · 👥 both** Choose the model. *Done when:* its licence is read and it fits into the memory of the GPU.
- [ ] **M3 · 👥 both** Endpoint or Job? Requests come one by one: Endpoint. All orders are known: Job. *Done when:* the reason is written down ([picture](README.md#endpoint-or-job)).
- [ ] **M4 · 🤖 AI** Write one style text, and keep seed, size and steps the same for all ten. *Done when:* all settings are saved next to the pictures.
- [ ] **M5 · 🤖 AI** Start the clock in the same line of code that orders the GPU. *Done when:* nobody presses a button.
- [ ] **M6 · 🤖 AI** Delete the GPU also after an error. *Done when:* a test makes the run fail and the GPU is gone ([tests](test_gpu_run.py)).
- [ ] **M7 · 👤 person** Look at the price of today and start the run: `bash cohorts/2026/00-homework/rerun.sh hw1 real`. *Done when:* ten PNG files and `metrics.json` are saved.
- [ ] **M8 · 👤 person** Look at `nebius ai endpoint list`. *Done when:* nothing with the name `hw1-sana-` is there.

## Review it

- [ ] **R1 · 🤖 AI** Compare the files with the run before. *Done when:* the same seed gave byte-identical files, or the difference is explained.
- [ ] **R2 · 👤 person** Look at each picture in full size: does it show its topic? *Done when:* all ten have a yes or a no.
- [ ] **R3 · 👤 person** Put the ten next to each other. *Done when:* you know which ones do not fit to the style. In our run three ignored the white background.
- [ ] **R4 · 🤖 AI** Calculate the cost again from the raw times. *Done when:* it is equal to `answers.json` ([test](../test_answers.py)).
- [ ] **R5 · 👥 both** Compare the cost for 10 and for 1000 pictures. *Done when:* you can say how much of it is the start.

## Gotchas

| Trap | What to do |
|---|---|
| A restarted Endpoint starts faster than a new one | Measure a new one, or say what you have measured |
| No L40S is free | Wait, or use `HW1_GPU=h100 HW1_PRICE=<price>` with the price of today |
| The computer goes off in the middle | The Endpoint can stay and cost money. Look at the list, then delete only the one of this run |
| The form accepts every answer | A full score says nothing about the pictures |
| A picture model paints a diagram | It looks right from far away. Let code draw it |

## Use it in another project

- Take [`gpu_run.py`](gpu_run.py): it orders, measures and always deletes.
- Measure once with your own model, then use `F / N + c` to choose how many pieces go into one run.
- Keep the list of things that must be visible (M1). It becomes the brief of the judge in [homework 2](../hw2/CHECKLIST.md).

## Sources

| Source | For |
|---|---|
| [Homework 1](../../homework/01-consistent-media-generation-on-serverless-gpus/homework.md) | the task |
| [Lesson 1: which model and GPU](../../../../01-consistent-media-generation-on-serverless-gpus/01-landscape.md) | M2 |
| [Lesson 1b: what "consistent" means](../../../../01-consistent-media-generation-on-serverless-gpus/01-consistency.md) | M4, R3 |
| [Lesson 2: first picture, and what costs money](../../../../01-consistent-media-generation-on-serverless-gpus/02-first-generation.md) | M8 |
| [Lesson 4: Endpoint or Job](../../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md) | M3 |
| [Lesson 5: cost](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) | R4, R5 |
