# Checklist 2: an agent that makes media, and a judge that can say no

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). Details and proof are in the [notes of homework 2](README.md).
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

The agent may plan and order. It may not decide if the result is good. A second model looks at the picture, and code blocks the expensive video until there is a `PASS`.

## Crucial lessons

1. **An agent tells you what it ordered, not what it got.** Its tools give back only the path of a file.
2. **A limit in the prompt is a wish. A limit in the code is a limit.** The agent asked for 6 pictures, the code allowed 4.
3. **The brief decides.** The same picture got `PASS` with a short brief and `RETRY` with the full one.
4. **A wrong `PASS` is worse than a wrong `RETRY`.** It pays for a long video.
5. **"No video" can be the right result.**

## The logic

```mermaid
flowchart LR
    B["Brief<br/>must show,<br/>must not show"] --> A["Agent<br/>plans, orders"]
    A --> G["Tools in code<br/>with limits"]
    G --> J{"Judge sees<br/>the picture"}
    J -- "RETRY and a fix" --> A
    J -- PASS --> V["One video"]
    G -- "limit reached" --> S["Stop, and<br/>say why"]
```

## What you need

| What | For | Comes from |
|---|---|---|
| `pydantic-ai-slim[openai,mcp]>=2.70,<3`, `pydantic>=2.7,<3` | the agent, the tools, and an answer of the judge that code can read | the project |
| `nebius-serverless>=0.2.1,<0.3`, the Nebius CLI, `boto3>=1.35,<2` | Endpoint, Job and bucket | the project and the [setup](../README.md#part-0--one-time-setup) |
| `python-dotenv>=1.2.4` | reads `.env` with `NEBIUS_API_KEY` and `BUCKET` | the project |
| a judge that can see pictures, here `zai-org/GLM-5.3-Flash` | the review | [why this one](README.md#which-judge) |

## Make it

- [ ] **M1 · 👥 both** Write the brief as two lists, "must show" and "must not show". *Done when:* each line can be seen in one picture. Words such as "cozy" stay out.
- [ ] **M2 · 🤖 AI** Make one tool for each step: start, make, stop. *Done when:* each tool also gives back an error that the agent can understand.
- [ ] **M3 · 🤖 AI** Put every limit into the tools: pictures for each batch, batches, one review for each picture, one video. *Done when:* a test asks for too much and nothing is ordered.
- [ ] **M4 · 🤖 AI** Write the gate: no video without a `PASS`. *Done when:* it is tested without any model.
- [ ] **M5 · 🤖 AI** Put several pictures into one Job. *Done when:* the start is paid once.
- [ ] **M6 · 🤖 AI** Stop the Endpoint in `finally`. *Done when:* it is gone also after an error.
- [ ] **M7 · 🤖 AI** Test login, key and bucket before the GPU is ordered. *Done when:* a missing key stops the run before it costs money.
- [ ] **M8 · 👤 person** Start the run with the GPU: `bash cohorts/2026/00-homework/rerun.sh hw2/03 real`. *Done when:* the pictures are saved and nothing is `RUNNING`.

## Review it

- [ ] **R1 · 👤 person** Look at each picture against the brief, before the judge. *Done when:* your answers are written down.
- [ ] **R2 · 👥 both** Compare what the agent says with the picture. *Done when:* each wrong sentence is noted. Never publish the text of the agent as a description.
- [ ] **R3 · 🤖 AI** Test each possible judge with three kinds of pictures: a good one, one with a clear mistake, one with a small mistake in a corner. *Done when:* you have the number of wrong `PASS` for each.
- [ ] **R4 · 🤖 AI** Choose the judge: first the fewest wrong `PASS`, then the most right answers, then the fewest tokens. *Done when:* a judge that did not answer is out.
- [ ] **R5 · 🤖 AI** Ask the same judge several times with the **full** brief. *Done when:* you know if it is stable. 15 of 15 on three pictures is a start and no proof for new topics.
- [ ] **R6 · 👤 person** Look at the video once from start to end. *Done when:* you have seen it. In this lesson the judge looks only at the picture.

## Gotchas

| Trap | What to do |
|---|---|
| The short brief of an earlier cell is still in the memory | Run the notebook from the top. This gave us 10 instead of 15 |
| A second judge jumps in when the first is busy | Do not do that. You would get verdicts from a model that you did not test. Ask the same one again |
| The agent mixes sentences into its list of files | Take the paths from the list that the code fills |
| The agent asks the judge again until it says `PASS` | One review for each picture, in code |
| `Unable to locate credentials` | `export AWS_PROFILE=nebius` |
| The model is not available any more | Look at the [list of removed models](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) |

## Use it in another project

- Keep the roles apart: the agent plans, tools do, the judge looks, code decides.
- Save the state in a file. In the lesson it is only in the memory, so a restart sets all limits back to zero.
- For exact subjects such as plots, ask single questions and not one big one. How we did it: [checklist of hw2-learn-media](../hw2-learn-media/CHECKLIST.md).

## Sources

| Source | For |
|---|---|
| [Homework 2](../../homework/02-multi-agent-media-workflows/homework.md) | the task |
| [Lesson 2.2: the agent](../../../../02-multi-agent-media-workflows/02-agent.md) | M2 |
| [Lesson 2.3: GPU tools](../../../../02-multi-agent-media-workflows/03-gpu-tools.md) | M3, M5, M6 |
| [Lesson 2.4: the judge](../../../../02-multi-agent-media-workflows/04-judge-loop.md) | M1, M4, R3, R4 |
