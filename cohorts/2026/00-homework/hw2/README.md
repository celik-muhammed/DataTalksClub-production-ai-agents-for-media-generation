# Homework 2: Media Agent (my notes)

> Notes on [Homework 2](../../homework/02-multi-agent-media-workflows/homework.md)
> and [Module 2](../../../../02-multi-agent-media-workflows/README.md).
> Every number comes from a saved notebook output or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

> **Step by step:** [CHECKLIST.md](CHECKLIST.md) has the same as boxes to tick: how to make it, how to review it, and who does what, a person or an AI.

> **Optional:** the same steps for real pictures about machine learning stand in [`hw2-learn-media`](../hw2-learn-media/README.md). The homework does not need them.

## Contents

- [TL;DR](#tldr)
- [My answers](#my-answers)
- [Look at the pictures](#look-at-the-pictures)
- [Time and cost of the runs](#time-and-cost-of-the-runs)
- [How it works](#how-it-works)
- [What I learned](#what-i-learned)
- [What was repaired](#what-was-repaired)
- [What came of it](#what-came-of-it)
- [Run it](#run-it)
- [Troubleshooting](#troubleshooting)
- [Sources](#sources)

## TL;DR

- **What:** an agent that rents a GPU, makes a picture and stops the GPU again. A second model, the judge, checks each picture before a video is made.
- **All six answers are proven** by real runs: **3, 4, $0.03, 2, 15 and 2**. The newest run is from 1 January 2027, and the one from
  31 December gave [the same six](#verified-by-a-second-run).
- **Question 5 changed.** The old result of 10 used the wrong brief. The right run gives 15.
- **Main lesson:** the agent praised a "big bow" that is not in the picture. It never sees its own picture, so a judge must look.

![The five pictures of the newest run: one from the Endpoint, then four from the Job](pictures.jpg)

## My answers

The numbers are from the newest run, 1 January 2027: [`answers.json`](answers.json). Questions 1 to 3 come from
[`03-gpu-tools.ipynb`](03-gpu-tools.ipynb), questions 4 to 6 from [`04-judge-loop.ipynb`](04-judge-loop.ipynb).
The judge was `zai-org/GLM-5.3-Flash`, the `MODEL_NAME` of the course.

| # | Question | Saved result | Closest option |
|---|---|---|---|
| 1 | Tool calls with an Endpoint | `start_endpoint`, `generate_image`, `stop_endpoint` | **3** |
| 2 | Pictures from the Job | 4 (asked for 6, refused, then 4) | **4** |
| 3 | Cost per picture | 210.8 s / 3600 x $2.07 / 4 = $0.0303 | **$0.03** |
| 4 | `PASS` with the short brief | `PASS`, `RETRY`, `PASS` | **2** |
| 5 | Matches out of 15, full brief | 5 + 5 + 5 = 15 | **15** |
| 6 | Reviews with one batch | 2, both `RETRY`, and no video | **2** |

### Verified by a second run

Both notebooks ran again on 1 January 2027, with a new Endpoint and a new Job:

| # | 31 December | 1 January | Result |
|---|---|---|---|
| 1 | 3 calls | the same 3 calls | ✅ equal |
| 2 | 4 pictures | 4 pictures | ✅ equal |
| 3 | 213.1 s, $0.0306 | 210.8 s, $0.0303 | ✅ 1% less, still $0.03 |
| 4 | `PASS`, `RETRY`, `PASS` | `PASS`, `RETRY`, `PASS` | ✅ equal |
| 5 | 15 of 15 | 15 of 15 | ✅ equal |
| 6 | 2 reviews, both `RETRY`, no video | 2 reviews, both `RETRY`, no video | ✅ equal |

The prompts are new each time, because an AI writes them. One of the three models, MiniMax-M3.1-Flash, gave only errors. So our repair was
needed again: a model that does not answer cannot become the judge. The Endpoint was deleted and the Job ended by itself.

> [!NOTE]
> The form definition gives every question `answer_type: any`, so it accepts any option. A score of 7 shows that the form
> was complete. It does not show that every answer is right.

### What each answer shows

| # | Why this number | Why not another one |
|---|---|---|
| 1 | One tool for each step: rent, draw, stop | `finally: stop_endpoints()` is code and not a tool call, so it does not count |
| 2 | The limit `MAX_OPTIONS = 4` is in the code. The refused call started no Job | 10 would be 6 + 4, but the refused call made nothing |
| 3 | About 142 of the 211 seconds passed before the Job was `RUNNING`. Four pictures share this start | $0.10 would need a Job of about 12 minutes |
| 4 | Without the rule about text, the picture with the signature gets `PASS` | Emma's picture stays `RETRY`, because "people or faces" is still in the brief |
| 5 | With the full brief the judge was right in all 15 calls | 10 was the result with the short brief, see below |
| 6 | The first batch has two bad pictures. The second batch was refused, so nothing more could be reviewed | `card.clips` is `None`: without a `PASS` there is no video |

### Why question 5 was 10 before

Question 5 asks for the **full** brief. The run of 15 December still had the **short** one from question 4.
A signature was allowed there, which fits 5 + 5 + 0 = 10 exactly. The judge was stable, but it had the wrong rules.

> [!WARNING]
> 15 of 15 covers only three pictures. It shows that the judge is stable on them. It does not show that it is right on new topics.

### Which judge?

One call per picture, with the full brief, in the newest run:

| Model | Right | Wrong `PASS` | Tokens |
|---|---|---|---|
| `zai-org/GLM-5.3-Flash` (chosen) | 3 of 3 | 0 | 4421 |
| `nvidia/Nemotron-3.5-Super-VL` | 3 of 3 | 0 | 4840 |
| `MiniMaxAI/MiniMax-M3.1-Flash` | no answer, only errors | 0 | 0 |

## Look at the pictures

The brief asks for a red bicycle **with a big bow on its handlebars**, a green lawn, a sunny morning and balloons tied to a fence.

> [!IMPORTANT]
> The remarks are an AI's opinion. Please look yourself.

The newest run, [all five pictures](pictures.jpg):

| Picture | What you see |
|---|---|
| Endpoint | No bow |
| Job, 1 | A small bow behind the saddle, not on the handlebars |
| Job, 2 | **A big bow near the handlebars.** But the bicycle is cut off and looks broken |
| Job, 3 | No bow. Marks like a **signature** in two corners |
| Job, 4 | No bow |

The two runs of 31 December were not better: 2 of their 10 pictures had the bow where it belongs, or close to it. So in all three runs together it is
3 of 15. Marks like a signature also break "no text". The old pictures are in the history of Git: [first](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/blob/aa4a4d3/cohorts/2026/00-homework/hw2/pictures-run1.jpg),
[second](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/blob/aa4a4d3/cohorts/2026/00-homework/hw2/pictures-run2.jpg).

**The agents did not notice.** Their tools return only the path of a file, so they repeat their own prompt:

- Newest run, Endpoint: "Leo's red birthday bicycle with a big fluffy bow on its handlebars". The picture shows no bow.
- First run of 31 December, Endpoint: "a big polka-dot bow on the handlebars"
  ([saved notebook](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/blob/0fade15/00-homework/hw2/03-gpu-tools.ipynb)). The picture shows a basket.
- Second run of 31 December, Job 3: "Close-up on the oversized satin bow". The picture shows a whole bicycle without a bow.

> [!TIP]
> The Job agent of the second run also mixed sentences into its list of paths. Take the paths from the list `options`, which the code fills, never from the agent's answer.

## Time and cost of the runs

| Part | 31 Dec, first | 31 Dec, second | **1 Jan, newest** |
|---|---|---|---|
| Endpoint until `RUNNING` | 164.7 s | 154.3 s | 154.6 s |
| Endpoint, order to saved picture | 322 s | 363 s | 333 s |
| Endpoint, cost of 1 picture (estimate) | about $0.21 | about $0.23 | about $0.22 |
| Job until `RUNNING` | 142 s | 142.4 s | 142.1 s |
| Job, whole time for 4 pictures | 210 s | 213.1 s | 210.8 s |
| Job, cost of 4 pictures | $0.12 | $0.12 | $0.12 |

The price is $2.07 per hour. The Endpoint estimate uses the times in the file names, plus 41 to 46 s to stop.
The price is a snapshot from November. Only **Billing → Usage** shows what was really paid.

## How it works

```mermaid
flowchart TD
    B["Brief<br/>must show, must not show"] --> A["Media agent"]
    A -->|"up to 4 prompts"| G["Make pictures"]
    G --> J{"Judge:<br/>picture against brief"}
    J -->|"RETRY, with a fix"| A
    J -->|"PASS"| T{"Gate in code:<br/>was there a PASS?"}
    T -->|"yes"| V["Make one video"]
    T -->|"no"| X["No video"]
```

### Question 1 to 3: two ways to rent a GPU

```mermaid
sequenceDiagram
    participant A as Agent
    participant T as Tools (code)
    participant G as GPU
    Note over A,G: Question 1: an Endpoint for one picture
    A->>T: start_endpoint
    T->>G: rent, 155 s until RUNNING
    A->>T: generate_image
    T-->>A: only the path of the file, not the picture
    A->>T: stop_endpoint
    Note over T: finally: stop it also after an error
    Note over A,G: Questions 2 and 3: a Job for four pictures
    A->>T: 6 prompts
    T-->>A: refused, at most 4. Nothing is paid
    A->>T: 4 prompts
    T->>G: one Job, 210.8 s, ends by itself
    T-->>A: 4 paths, $0.0303 for each picture
```

### Question 4 and 5: the same picture, two briefs

```mermaid
flowchart LR
    P["Picture with<br/>a signature"] --> S["Short brief:<br/>no people or faces"] --> A["PASS"]
    P --> F["Full brief:<br/>also no text, no signature"] --> R["RETRY"]
```

The judge is the same in both ways. Only the rules are different, so the brief decides.

### The decisions

| Question | Decision | Why |
|---|---|---|
| **Why** a separate judge? | The agent must not grade its own work | See "Three ways to check a picture" below. |
| **Where** do the rules live? | In the code of the tools, not in the prompt | A model can ignore a prompt. It cannot pass the gate. |
| **When** an Endpoint, **when** a Job? | One picture: Endpoint. Several at once: Job | A Job loads the model once and stops by itself. |
| **Which** judge? | The model with the fewest wrong `PASS` | A wrong `PASS` pays for a long video. A wrong `RETRY` costs one more batch. |
| **How** is the money limited? | 4 pictures per batch, 2 batches, 1 video, `finally` stops the Endpoint | The limits hold even if the agent makes a mistake. |

### Three ways to check a picture

| Way | Lesson | Who looks? | Can it be skipped? |
|---|---|---|---|
| Only the file path | first agent in 2.2, and 2.3 | nobody | there is no check |
| `view_image` | end of 2.2 | the agent itself | yes, only the instruction asks for it |
| `review_image` and a gate | 2.4 | a separate judge | no, the code refuses a video without a `PASS` |

> [!CAUTION]
> Before you copy `view_image` from lesson 2.2, repair three things. It always says `image/png`, also for a `.webp` file.
> It opens every path that the agent names. And nothing limits how often the agent makes a new picture.

## What I learned

1. **An agent describes what it asked for, not what it got.** Only a judge that sees the picture can check it.
2. **The judge is only as good as the brief.** With the short brief it accepted a signature. On 15 December the agent even made a video from that picture.
3. **"No mistakes" can mean "no answer".** One judge failed with error 404 on all three pictures. It had 0 wrong `PASS`, so the ranking put it first.
4. **After a change, run every cell that depends on it.** An old brief in memory gives a clean number for the wrong question.
5. **Test the login and the bucket before you pay.** On 15 December the Job was paid, and then the copy failed.
6. **"No result" can be the right result.** In question 6 the agent stopped, made no video and said why.
7. **Starting costs more than drawing.** Four pictures in one Job were cheaper than one picture from an Endpoint.

## What was repaired

| Problem | Repair | Checked how |
|---|---|---|
| A judge that never answered won the ranking. Section 4 then stopped with error 404. | It is left out now, in [`04-judge-loop.ipynb`](04-judge-loop.ipynb) | Failed before and ran to the end after, with imitated models |
| Error 529 "System is overloaded" stopped question 4 in the run of 31 December | The judge waits and asks the **same** model again, up to about 6 minutes per call | Real client against a local server that answered 529 |
| Question 5 used the short brief | The notebook puts the full brief back and checks it | Same test |
| `aws`: "Unable to locate credentials" | [`03-gpu-tools.ipynb`](03-gpu-tools.ipynb) uses the profile `nebius` if none is set | With an imitated cloud |
| `%%time` in the cell of the media agent stops it with `'await' outside function` | Line removed | Failed before, runs after |
| `AccessError: Authentication or permission failed` in the middle of the run | The notebook tests the login first. `mediactl auth` tests it too and no longer says "Nothing to do" | Imitated cloud, and new tests of the scripts |

> [!IMPORTANT]
> These tests used **imitated** models and an imitated cloud. The real run of 31 December then went through to the end as well.
> The model was busy again (error 529), and the waiting worked.

## What came of it

| Finding here | What homework 3 does |
|---|---|
| GLM-5.3-Flash passed our test with 44 of 44 answers | It is the judge of [homework 3](../hw3/README.md) too. Nebius [removed the course's judge](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) and names the same model as its replacement |
| A judge must be tested before it decides | Two known answers are checked before a GPU is paid |
| A busy model answers with error 529 | The same model is asked again, for up to about 6 minutes |
| One look can miss a mistake | Homework 3 has only one look for each picture, so its pass rate is an estimate |

## Run it

Both notebooks are done and [verified by a second run](#verified-by-a-second-run). Run them again only if you want new results.
The [helper](../README.md#quick-rerun) gets the newest files, runs the notebook, shows what is still running, and saves the result on GitHub:

```bash
bash cohorts/2026/00-homework/rerun.sh hw2/03 real && bash cohorts/2026/00-homework/rerun.sh hw2/04
```

The same without the helper:

```bash
git pull
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2/03-gpu-tools.ipynb
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2/04-judge-loop.ipynb
nebius ai endpoint list    # nothing may be RUNNING
nebius ai job list
git add cohorts/2026/00-homework/hw2
git commit -m "HW2: run again to verify"
git push origin homework
```

The steps are in the [guide](../README.md#part-2--homework-2-media-agent).

| Notebook | GPU | Costs |
|---|---|---|
| [`03-gpu-tools.ipynb`](03-gpu-tools.ipynb) | yes | about $0.35 for the Endpoint and the Job (estimate) |
| [`04-judge-loop.ipynb`](04-judge-loop.ipynb) | no | only calls to the language models |

> [!CAUTION]
> After 2.3, check `nebius ai endpoint list` and `nebius ai job list`, or the pages
> [Endpoints](https://console.nebius.com/serverless/endpoint) and [Jobs](https://console.nebius.com/serverless/job) in the console. Nothing may be `RUNNING`.
> Never commit `.env`. This repository is public.

## Troubleshooting

### Log in again

The login at Nebius ends after some time. Then you see one of these:

- `Nebius refused to show project ...` at the start. Nothing was ordered and nothing was paid.
- `AccessError: Authentication or permission failed` in the middle of a run. After the login, look with `nebius ai endpoint list` and
  `nebius ai job list` that nothing is left `RUNNING`.

In a terminal of the same container:

```bash
nebius iam whoami --no-browser   # open the link that it prints, and log in
```

When it prints your account, restart the kernel or start the command again. If the browser cannot open the last page, look at
[the login in a container](../../../../.devcontainer/README.md#log-in-again).

### Other messages

| What you see | Why | What to do |
|---|---|---|
| `Unable to locate credentials` from `aws` | The key is in the profile `nebius`, but `aws` looks in the default one. | `export AWS_PROFILE=nebius`, then start Jupyter from the same terminal. Never `aws login`, it is for Amazon accounts. |
| `The judge is busy`, error 529 | The model has too much work. | Wait. The notebook asks the same model again, for up to about 6 minutes per answer. |
| `google/gemma-3-27b-it is unavailable on this account` | Nebius [removed the model](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026). | Use `zai-org/GLM-5.3-Flash`. |
| `no model answered all test images` | No judge passed the test, so none may decide. | Read the errors in the table above the message, then run section 2 again. |
| `NotEnoughResources` | No machine was free. It costs nothing. | Try later. |
| `The ... endpoint is STOPPED` | Nebius took the spot machine back. | Run it again, or use `pricing="on-demand"`, which costs more. |
| `Job ... ended FAILED` | The program in the Job stopped. | `nebius ai job logs <job-id>` shows why. |

Problems with the setup, the bucket or Git: [troubleshooting of all homeworks](../README.md#troubleshooting).

## Sources

| Source | Used for |
|---|---|
| [Homework 2](../../homework/02-multi-agent-media-workflows/homework.md) and [its form](../../homework/02-multi-agent-media-workflows/homework.yaml) | questions, options, scoring |
| [Lesson 2.2](../../../../02-multi-agent-media-workflows/02-agent.md) | first agent, `view_image` |
| [Lesson 2.3](../../../../02-multi-agent-media-workflows/03-gpu-tools.md) | Endpoint, Job, bucket errors, what costs money |
| [Lesson 2.4](../../../../02-multi-agent-media-workflows/04-judge-loop.md) | judge, gate, "leave that model out" |
| [Lesson 05](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) | H100 spot price of $2.07, a snapshot from November |
