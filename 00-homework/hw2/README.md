# Homework 2: Media Agent (my notes)

> Notes on [Homework 2](../../cohorts/2026/homework/02-multi-agent-media-workflows/homework.md)
> and [Module 2](../../02-multi-agent-media-workflows/README.md).
> Every number comes from a saved notebook output or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2026-12-31.

## TL;DR

- **What:** an agent that rents a GPU, makes a picture and stops the GPU again. A second model, the judge, checks each picture before a video is made.
- **Five of six answers are safe.** Questions 1 to 3 were run again on 31 December, with real pictures and a real cost.
- **Main lesson:** the agent praised a "big bow" that is not in the picture. It never sees its own picture, so a judge must look.
- **To do:** run [`04-judge-loop.ipynb`](04-judge-loop.ipynb) once, for question 5. It needs no GPU.

![The five pictures of the run on 31 December](pictures.jpg)

## My answers

Questions 1 to 3 are from the run on 31 December: [notebook](03-gpu-tools.ipynb) and [`answers.json`](answers.json).
Questions 4 to 6 are from the run on 15 December: [course notebook](../../02-multi-agent-media-workflows/code/04-judge-loop.ipynb).

| # | Question | Saved result | Closest option | Status |
|---|---|---|---|---|
| 1 | Tool calls with an Endpoint | `start_endpoint`, `generate_image`, `stop_endpoint` | 3 | ✅ same in both runs |
| 2 | Pictures from the Job | 4 (asked for 6, refused, then 4) | 4 | ✅ proven |
| 3 | Cost per picture | 210 s / 3600 x $2.07 / 4 = $0.0302 | $0.03 | ✅ proven |
| 4 | `PASS` with the short brief | `PASS`, `RETRY`, `PASS` | 2 | ✅ proven |
| 5 | Matches out of 15 | 10 | unknown | ❌ wrong brief, run again |
| 6 | Reviews with one batch | 2 | 2 | ✅ the number holds, but the video should not exist |

> [!NOTE]
> The form definition gives every question `answer_type: any`, so it accepts any option. A score of 7 shows that the form
> was complete. It does not show that every answer is right.

### Why question 5 is not valid

Question 5 asks for the **full** brief. The saved course notebook still has the **short** one from question 4, and its cells were not run again.
With the short brief a signature is allowed, so the judge accepted that picture in the earlier run. 5 + 5 + 0 = 10 fits this exactly.

## Look at the pictures

The brief asks for a red bicycle **with a big bow on its handlebars**, a green lawn, a sunny morning and balloons tied to a fence.

> [!IMPORTANT]
> The remarks are an AI's opinion. Please look yourself.

| Picture | Bow on the handlebars? |
|---|---|
| Endpoint | No. It is a basket with a bow pattern. |
| Job, 1 | **Yes** |
| Job, 2 | No bow |
| Job, 3 | No bow |
| Job, 4 | No bow, but a red basket |

About the Endpoint picture the agent wrote: "It shows Leo's wished-for red bicycle with a big polka-dot bow on the handlebars".
Its tool returns only the path of the file. The agent repeated its own prompt and never looked at the picture.

## Time and cost of the run

| Part | Endpoint | Job |
|---|---|---|
| Until `RUNNING` | 164.7 s | 142 s |
| Whole time | about 6 minutes, 1 picture | 210 s, 4 pictures |
| Cost at $2.07 per hour | about $0.21 (estimate) | $0.12 |

The Endpoint estimate uses the times in the file names: 322 s from the order to the saved picture, plus 41 s to stop.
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

| Question | Decision | Why |
|---|---|---|
| **Why** a second model as judge? | The agent must not grade its own work | It wants to finish. The judge has one job. |
| **Where** do the rules live? | In the code of the tools, not in the prompt | A model can ignore a prompt. It cannot pass the gate. |
| **When** an Endpoint, **when** a Job? | One picture: Endpoint. Several at once: Job | A Job loads the model once and stops by itself. |
| **Which** judge? | The model with the fewest wrong `PASS` | A wrong `PASS` pays for a long video. A wrong `RETRY` costs one more batch. |
| **How** is the money limited? | 4 pictures per batch, 2 batches, 1 video, `finally` stops the Endpoint | The limits hold even if the agent makes a mistake. |

## What I learned

1. **An agent describes what it asked for, not what it got.** Only a judge that sees the picture can check it.
2. **The judge is only as good as the brief.** With the short brief it accepted a signature, and the agent made a video from that picture.
3. **"No mistakes" can mean "no answer".** One judge failed with error 404 on all three pictures. It had 0 wrong `PASS`, so the ranking put it first.
4. **After a change, run every cell that depends on it.** An old brief in memory gives a clean number for the wrong question.
5. **Test the login and the bucket before you pay.** On 15 December the Job was paid, and then the copy failed.
6. **Starting costs more than drawing.** Four pictures in one Job were cheaper than one picture from an Endpoint.

## What was repaired

| Problem | Repair | Checked how |
|---|---|---|
| A judge that never answered won the ranking. Section 4 then stopped with error 404. | It is left out now, in [`04-judge-loop.ipynb`](04-judge-loop.ipynb) | Failed before and ran to the end after, with imitated models |
| Question 5 used the short brief | The notebook puts the full brief back and checks it | Same test |
| `aws`: "Unable to locate credentials" | [`03-gpu-tools.ipynb`](03-gpu-tools.ipynb) uses the profile `nebius` if none is set | With an imitated cloud |
| `%%time` in the cell of the media agent stops it with `'await' outside function` | Line removed | Failed before, runs after |
| `AccessError: Authentication or permission failed` in the middle of the run | The notebook tests the login first. `mediactl auth` tests it too and no longer says "Nothing to do" | Imitated cloud, and new tests of the scripts |

> [!IMPORTANT]
> These tests used **imitated** models and an imitated cloud. They show that the code works. They say nothing about the real answers.

## Run it

**Notebook 2.4, needed for question 5. No GPU, only calls to the language models (about 40).**

1. Get the newest branch: `git switch homework && git pull`
2. Check that `02-multi-agent-media-workflows/code/.env` has your `NEBIUS_API_KEY`.
3. Run it from the main folder of the repository:

   ```bash
   uv sync --extra notebooks
   uv run jupyter nbconvert --to notebook --execute --inplace 00-homework/hw2/04-judge-loop.ipynb
   ```

4. Read the results in `00-homework/hw2/answers.json`, then save them:

   ```bash
   git add 00-homework/hw2/04-judge-loop.ipynb 00-homework/hw2/answers.json
   git commit -m "HW2: real run of the judge notebook" && git push
   ```

**Notebook 2.3 is done.** Run it again only if you want new pictures: it uses a GPU and costs money.

> [!CAUTION]
> After 2.3, check `nebius ai endpoint list` and `nebius ai job list`. Nothing may be `RUNNING`.
> Never commit `.env`. This repository is public.

## Sources

| Source | Used for |
|---|---|
| [Homework 2](../../cohorts/2026/homework/02-multi-agent-media-workflows/homework.md) and [its form](../../cohorts/2026/homework/02-multi-agent-media-workflows/homework.yaml) | questions, options, scoring |
| [Lesson 2.3](../../02-multi-agent-media-workflows/03-gpu-tools.md) | Endpoint, Job, bucket errors, what costs money |
| [Lesson 2.4](../../02-multi-agent-media-workflows/04-judge-loop.md) | judge, gate, "leave that model out" |
| [Lesson 05](../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) | H100 spot price of $2.07, a snapshot from November |
