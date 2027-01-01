# Checklist 4, our own project: may real people get the recordings?

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). Details are in the [notes](README.md). No homework needs this.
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

Module 4 works for sound too. Only the judge, the goals and the licences are new. Measuring and deciding stay the same, and it costs $0.

## The lessons in short

**The one question behind all of them:** Is our own work ready for real people?

**New here?** Do the [list of module 4](../hw4/CHECKLIST.md) first. **Coming back?** Read only "Remember", answer the questions in your head, and then open the answer.

### Is the listening model right?

- **Purpose:** A model checked all recordings. Somebody has to check the model. ([the lesson of the course](../../../../04-evaluation-observability-production/01-evaluating-media-quality.md))
- **You learn:** to count the two kinds of mistakes alone: a false alarm, and a mistake that was missed.
- **Remember:** A missed mistake reaches a learner. A false alarm costs only a repair.
- **In our run:** 16 of 20 agree, 4 false alarms, nothing missed. But only 1 of 20 labels came without the help of an AI.

<details>
<summary><b>Question:</b> The model agrees with 16 of 20. Is it a bad model?</summary>

Not for this job. All four differences are false alarms, so it is too careful and not too kind. To be sure, a person has to label alone.

</details>

### What did it cost, honestly?

- **Purpose:** The last run was very cheap, because it used old work again. ([the lesson of the course](../../../../04-evaluation-observability-production/03-tracing-mlflow.md))
- **You learn:** to add all runs that made one product, and to count each piece of work once.
- **Remember:** Ask "what would it cost to make all of this?", not "what did the last run cost?".
- **In our run:** $1.0982 for 199 good recordings is $0.005519 for each. The last run alone would say $0.0009.

<details>
<summary><b>Question:</b> Which part should become cheaper first?</summary>

The start. It is 72.4% of the cost, and speaking is only 2.3%. So put more texts into one Job.

</details>

### Go, or go with conditions?

- **Purpose:** All goals are reached, and still something is missing. ([the lesson of the course](../../../../04-evaluation-observability-production/04-production-readiness.md))
- **You learn:** to say "yes, but first this", with a person and a date.
- **Remember:** A red row without a person and a date is a no-go.
- **In our run:** first go with conditions, because no file had an AI mark. After all files got it, the same notebook said go.

<details>
<summary><b>Question:</b> The brief says "voice by AI". Why is this not enough?</summary>

A file travels alone. Who gets only the recording never sees our brief. So the mark has to be inside of the file.

</details>

## Crucial lessons

1. **Use the same rule for your own work.** It is easy to be strict with pictures of others.
2. **Goals were in the code before the first real run.** So nobody could make them fit.
3. **Work that is used again hides its price.** Count all runs.
4. **Checking everything was cheap.** Listening to all recordings cost $0.0939.
5. **Mark files when they are made.** Later it is an extra step for every file.

## The logic

```mermaid
flowchart LR
    R["All saved runs"] --> N["Numbers,<br/>each work once"]
    L["Labels"] --> A["Two kinds<br/>of mistakes"]
    N --> G{"Goals<br/>reached?"}
    G -- no --> X["No-go"]
    G -- yes --> F{"Red row?"}
    F -- no --> Y["Go"]
    F -- "yes, with person<br/>and date" --> C["Go with<br/>conditions"]
    F -- "yes, without" --> X
    A --> B["The brief"]
    C --> B
```

## What you need

| What | For | Comes from |
|---|---|---|
| `mlflow>=3.18,<3.19` | traces in a file on your computer | the [helper](../rerun.sh) adds it |
| finished voice runs | the numbers | [hw3-learn-media](../hw3-learn-media/CHECKLIST.md), already in Git |
| `labels.csv` with answers | the check of the listening model | `bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media` |

No GPU, no key and no login.

## Make it

- [ ] **M1 · 👤 person** Write the goals with a reason, before the first real run. *Done when:* they are saved in Git earlier than the first result.
- [ ] **M2 · 👤 person** Label some recordings **before** you look at a suggestion. *Done when:* the notes of these labels do not begin with "After the AI's proposal".
- [ ] **M3 · 🤖 AI** Count all runs of the product together: `bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01`. *Done when:* the parts of the cost add up to the whole cost.
- [ ] **M4 · 🤖 AI** Give each of the five questions a proof. *Done when:* each row names a file, a number or a source.
- [ ] **M5 · 👤 person** Agree with the person and the date of each red row, or change them. *Done when:* both are real and not only a proposal.
- [ ] **M6 · 🤖 AI** Put the mark into the files. *Done when:* the row "AI-content marking" is green without a change of the notebook.

## Review it

- [ ] **R1 · 👤 person** Listen to each recording where label and model disagree. *Done when:* you know who was right.
- [ ] **R2 · 🤖 AI** Compare the cost with the files of every run. *Done when:* no run is missing, also not the small first one.
- [ ] **R3 · 🤖 AI** Read the cards of the models again on the day of the decision. *Done when:* each licence has a date.
- [ ] **R4 · 👥 both** Read the brief as somebody who knows nothing. *Done when:* it says what is made, for whom, what is open, and who repairs it.
- [ ] **R5 · 👤 person** Decide. *Done when:* you can say the decision and its condition in one sentence.

## Gotchas

| Trap | What to do |
|---|---|
| The newest run looks almost free | It used old work again. Count all runs |
| The newest run was never stopped, so "goes on after a stop" has no proof | Take the proof from the run that was stopped |
| 199 of 200 looks like the word of a person | It is the word of the listening model. The labels say how far to trust it |
| A tool that changes sound files removes the mark | Look for the mark in the **last** file, after every other step |
| The time has no start of the Job in it | The start is in the cost. Say so next to the number |

## Use it in another project

- Take [`voice_run.py`](voice_run.py) as an example for a product that several runs made together.
- The functions `decide`, `trust` and `readiness` in [`own_run.py`](../hw4/own_run.py) take your own title and words.
- **Write your own goals.** 10 s and $0.0075 are right for short recordings, and not for pictures or films.
- Plan the mark before the first paid run.

## Sources

| Source | For |
|---|---|
| [Checklist of module 4](../hw4/CHECKLIST.md) | the same steps with pictures |
| [Our goals](../hw3-learn-media/studio/observe.py) | M1 |
| [IPTC: digital source type](https://cv.iptc.org/newscodes/digitalsourcetype/) | M6 |
| [The brief of this run](runs/hw3-voice-course-2-079365462d17/capstone_brief.md) | M4, R4 |
