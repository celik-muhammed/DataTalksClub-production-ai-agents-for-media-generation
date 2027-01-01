# Checklist 1: one GPU, ten pictures, the real cost

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). Details and proof are in the [notes of homework 1](README.md).
> Written with the help of an AI, checked on 2027-01-01.

## Contents

- [TL;DR](#tldr)
- [The lessons in short](#the-lessons-in-short)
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

## The lessons in short

**The one question behind all of them:** How do I get one picture from a rented GPU, and what does it really cost?

**New here?** Read from top to bottom, and then open the lesson. **Coming back?** Read only "Remember", answer the questions in your head, and then open the answer.

### 1.1 Which model for which job?

- **Purpose:** Before you rent anything, you choose. A wrong choice costs money later. ([lesson](../../../../01-consistent-media-generation-on-serverless-gpus/01-landscape.md))
- **You learn:** what goes into a model and what comes out (text, picture, sound, video), and six questions for each piece: task, model, GPU, licence, what drives the cost, and is a ready-made service simpler?
- **Remember:** First the task, then the model, then the GPU on which it fits **and** one piece costs the least. A faster GPU can be cheaper.
- **In our run:** the task was text to picture, the model Sana, the GPU an L40S.

<details>
<summary><b>Question:</b> Why is a video so much more expensive than a picture?</summary>

It has many pictures, and the model makes more steps. So check the still picture first, and make a video only from a good one.

</details>

### 1.1b What does "consistent" mean?

- **Purpose:** "The pictures should match" can mean five different things. Each one needs another tool. ([lesson](../../../../01-consistent-media-generation-on-serverless-gpus/01-consistency.md))
- **You learn:** the five kinds: the same file again, the same person, no flicker in a video, the same look in all pieces, the same voice.
- **Remember:** A seed repeats a picture. It does not keep a person or a style.
- **In our run:** all ten pictures had seed 7 and one style, and three still ignored the white background.

<details>
<summary><b>Question:</b> You want the same girl in a new scene. What do you give the model?</summary>

Her picture, not only a description of her. This is called a reference image.

</details>

### 1.2 The first picture

- **Purpose:** You rent a GPU, get one picture, and give the GPU back. ([lesson](../../../../01-consistent-media-generation-on-serverless-gpus/02-first-generation.md))
- **You learn:** how to start an Endpoint, how to wait until the model answers, what must stay the same to get the same file, and how to stop it.
- **Remember:** `RUNNING` means that the machine is on. It does not mean that the model is ready. And it costs money also while nobody asks.
- **In our run:** the machine needed 156.65 s, and the model 37.32 s more.

<details>
<summary><b>Question:</b> You forgot to write down the seed. What have you lost?</summary>

You cannot make this picture again. A setting that nobody has saved cannot be repeated.

</details>

### 1.3 Containers

- **Purpose:** A program that runs on your laptop can fail in the cloud, because the cloud sees only what is in its container. ([lesson](../../../../01-consistent-media-generation-on-serverless-gpus/03-containers.md))
- **You learn:** what belongs into the package (system, libraries with fixed versions, your code) and what comes only at the start (model files, secrets, the bucket).
- **Remember:** The container is thrown away at the end. What is not in the bucket is gone. And a secret never goes into the package.
- **In our run:** we used the ready container of the course, so we built none.

<details>
<summary><b>Question:</b> The Job has ended well, but there is no picture. What is the first thing to check?</summary>

Where it was saved. A folder inside the container disappears with it. The picture has to go into the bucket.

</details>

### 1.4 Endpoint or Job?

- **Purpose:** The same model can wait for questions, or work through a list and stop. This decides what you pay while nothing happens. ([lesson](../../../../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md))
- **You learn:** an Endpoint is for somebody who waits for each answer. A Job is for a list, and it ends by itself.
- **Remember:** Does a person wait for every single piece? No? Then take a Job.
- **In our run:** homework 1 used an Endpoint to learn it. From homework 2 on we use Jobs for many pictures.

<details>
<summary><b>Question:</b> 200 pictures until tomorrow, and nobody waits for a single one. Endpoint or Job?</summary>

A Job. All orders are known, the model is loaded once, and nothing has to be stopped by hand.

</details>

### 1.5 What does it cost?

- **Purpose:** A price for one hour does not say what one picture costs. You measure it. ([lesson](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md))
- **You learn:** to divide the cost into a part that you pay once for each run (`F`) and a part for each picture (`c`), and to compare it with a ready-made service.
- **Remember:** Cost for one picture = `F / N + c`. Few pictures: the start decides. Many pictures: the drawing decides.
- **In our run:** with ten pictures the start was 91% of the cost.

<details>
<summary><b>Question:</b> Four machines at the same time instead of one. Is that cheaper?</summary>

No, only faster. Each machine pays its own start.

</details>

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
