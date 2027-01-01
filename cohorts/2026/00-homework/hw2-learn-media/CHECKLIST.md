# Checklist 2, optional: a judge for exact pictures

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). No homework needs it. Details are in the [notes](README.md).
> It builds on the [checklist of homework 2](../hw2/CHECKLIST.md) and names only what is different. Written with the help of an AI, checked on 2027-01-01.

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

A picture of machine learning can look good and teach something wrong. So one fact becomes one yes or no question, code draws test pictures with known answers, and the judge has to pass this test before it may look at ours.

## The lessons in short

**The one question behind all of them:** Can a judge check a picture about machine learning, where one wrong dot makes the lesson wrong?

**New here?** Read from top to bottom, and then open the lesson. **Coming back?** Read only "Remember", answer the questions in your head, and then open the answer.

### An agent for real lesson pictures

- **Purpose:** Homework 2 makes a bicycle. Here the same agent makes pictures for *support vector machines*, where the content must be exact. ([notebook 03](03-gpu-tools-project.ipynb))
- **You learn:** to let an agent plan and order, while an engine keeps the limits, the receipts and the names.
- **Remember:** The report comes from the receipts and not from what the agent says.
- **In our run:** 4 pictures in one Job, about $0.30 (estimate).

<details>
<summary><b>Question:</b> Why does the limit stand in a file and not only in the notebook?</summary>

The notebook forgets everything when it starts again. Then the limit would begin again at zero.

</details>

### A judge that has to pass a test

- **Purpose:** A judge that is good at bicycles can fail at plots. So it gets a test for this subject. ([notebook 04](04-judge-loop-project.ipynb))
- **You learn:** to make questions from facts, to draw test pictures with known answers, and to let code decide.
- **Remember:** Does the judge miss something? Look first if you have asked for it.
- **In our run:** 44 of 44 right answers in the last run, after we had made the questions clearer two times.

<details>
<summary><b>Question:</b> The judge refuses a picture that looks right to you. What do you do first?</summary>

Read its answers one by one. Once our question was unclear, and the picture was right.

</details>

## Crucial lessons

1. **A judge finds only what you ask.** Four questions missed an extra group of dots, the fifth one found it.
2. **An unclear question looks like a bad picture.** We did not know if a dot *on* the line counts. We repaired the question and not the picture.
3. **Counting is its weak side.** It saw "exactly 2 rings" in a picture with three.
4. **Three looks are safer.** One of three looks missed the mistake.

## The logic

```mermaid
flowchart LR
    F["Facts"] --> Q["One question<br/>for each fact"]
    Q --> T["Code draws test pictures,<br/>right and wrong ones"]
    T --> J{"Judge answers<br/>all tests right?"}
    J -- no --> C["Clearer question,<br/>or another judge"]
    C --> T
    J -- yes --> O["Our pictures,<br/>three looks each"]
    O --> D["Code decides:<br/>all answers right?"]
```

## What you need

| What | For | Comes from |
|---|---|---|
| the private `learn-media`, in `out/learn-media` | the engine that makes the pictures | [install](README.md#install-learn-media) |
| `matplotlib>=3.9,<4`, NumPy and scikit-learn | test pictures with calculated answers | the extra `notebooks`, and `learn-media[data-science]` |
| `pydantic-ai-slim[openai,mcp]>=2.70,<3`, and `NEBIUS_API_KEY` | agent and judge | the project, and your `.env` |

Own code: [`media_tools.py`](media_tools.py) for the agent, [`judge_tools.py`](judge_tools.py) for the judge.

## Make it

- [ ] **M1 · 👥 both** Calculate the facts of the idea and name their source. *Done when:* no fact comes from the memory of a model.
- [ ] **M2 · 👥 both** Write one yes or no question for each fact, and at least one whose right answer is "no". *Done when:* a judge that always says "yes" fails.
- [ ] **M3 · 👥 both** Ask also for what must not be there: an extra group, an extra line, letters. *Done when:* each likely mistake has a question.
- [ ] **M4 · 🤖 AI** Draw test pictures by code: right ones, and one wrong one for each question. *Done when:* the answers are calculated and nobody has typed them.
- [ ] **M5 · 🤖 AI** Dry run of the agent: `bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/03`. *Done when:* the plan is shown and nothing is ordered.
- [ ] **M6 · 👤 person** Start the real run: `bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/03 real`. *Done when:* each picture has a receipt with its time and cost.

## Review it

- [ ] **R1 · 👤 person** Answer all questions for each picture in `labels-svm.json`, before you know the judge's answers or how the picture was made. *Done when:* the file is saved. An AI may not fill it in for you.
- [ ] **R2 · 🤖 AI** Test the judges: `bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/04`. *Done when:* the best one is chosen by its fewest wrong `PASS`. Ours had 44 of 44 in the last run.
- [ ] **R3 · 🤖 AI** Look at our pictures three times. *Done when:* only three right looks are a `PASS`.
- [ ] **R4 · 👥 both** Is a good picture refused? Read the answers one by one. *Done when:* you know if the picture or the question is wrong.
- [ ] **R5 · 🤖 AI** Every question changed? Ask all tests again. *Done when:* no answer to an old question is used.

## Gotchas

| Trap | What to do |
|---|---|
| Labels that an AI proposed and a person only confirmed | They are not blind. Ours are like this, so we say it and do not use them for the study |
| A call without an answer counts as a mistake | Leave it open, and ask only this one again |
| The test pictures look different from ours | Passing the test is needed, but not enough. Your own labels count too |
| A normal L40S is not free | `NotEnoughResources` costs nothing. Try later, or use `HW2_GPU=h100-spot` |
| You delete the folder `out/learn-media` | It holds the pictures, the receipts and the money that is spent. Keep it |

## Use it in another project

- The way fits every exact subject: facts, questions, test pictures, test, then real pictures. The questions belong to one idea and must be new.
- No picture passes? Then code draws it. An exact plot is better than a pretty mistake.
- `learn-media` is private. Do not copy its code into a public repository.

## Sources

| Source | For |
|---|---|
| [Lesson 2.4: test the judge before you trust it](../../../../02-multi-agent-media-workflows/04-judge-loop.md) | M4, R2 |
| [What our real runs showed](README.md#what-the-real-runs-showed) | all lessons above |
| [Why the judge is built like this](README.md#why-the-judge-is-built-like-this) | what is from the course, and what is our own addition |
| [scikit-learn: support vector machines](https://scikit-learn.org/stable/modules/svm.html) | the facts of the example |
