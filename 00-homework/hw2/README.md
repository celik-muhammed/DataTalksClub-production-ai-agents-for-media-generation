# Homework 2: Media Agent (my notes)

> Notes on [Homework 2](../../cohorts/2026/homework/02-multi-agent-media-workflows/homework.md)
> and [Module 2](../../02-multi-agent-media-workflows/README.md).
> Every number comes from a saved notebook output or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2026-12-31.

## TL;DR

- **What:** an agent that rents a GPU, makes a picture and stops the GPU again. A second model, the judge, checks each picture before a video is made.
- **Four of six answers are safe.** Question 5 was measured with the wrong brief. For question 2, the Job finished but the pictures were never copied.
- **Main lesson:** the judge checks only what the brief says. With the short brief it accepted a picture with a signature, and the agent made a video from it.
- **Fixed here:** a model that never answered could win the test and become the judge. Now it cannot.
- **To do:** run [`04-judge-loop.ipynb`](04-judge-loop.ipynb) once. It needs no GPU.

## My answers

Both runs are from 15 December: [2.3 notebook](../../02-multi-agent-media-workflows/code/03-gpu-tools.ipynb)
and [2.4 notebook](../../02-multi-agent-media-workflows/code/04-judge-loop.ipynb).

| # | Question | Saved result | Closest option | Status |
|---|---|---|---|---|
| 1 | Tool calls with an Endpoint | `start_endpoint`, `generate_image`, `stop_endpoint` | 3 | ✅ proven |
| 2 | Pictures from the Job | `len(options)` is 0, but the Job completed with 4 prompts | 4 | ⚠️ copy failed |
| 3 | Cost per picture | 203 s / 3600 x $2.07 / 4 = $0.0292 | $0.03 | ✅ recalculated, assumes 4 pictures |
| 4 | `PASS` with the short brief | `PASS`, `RETRY`, `PASS` | 2 | ✅ proven |
| 5 | Matches out of 15 | 10 | unknown | ❌ wrong brief, run again |
| 6 | Reviews with one batch | 2 | 2 | ✅ the number holds, but the video should not exist |

> [!NOTE]
> The form definition gives every question `answer_type: any`, so it accepts any option. A score of 7 shows that the form
> was complete. It does not show that every answer is right.

### Why question 2 shows 0

The agent first asked for 6 pictures. The tool allows 4 and refused, so the agent asked again with 4. That Job completed.
Then the copy from `s3://your-existing-bucket/...` failed, so nothing was added to `options`.
That is the example name from the settings. Either the name was wrong or the `aws` login did not work.

> [!TIP]
> The four pictures may still be there. Look before you pay for a new Job:
> ```bash
> aws s3 ls s3://your-existing-bucket/jobs/images-20261215-005738/ --endpoint-url https://storage.eu-north1.nebius.cloud
> ```

### Why question 5 is not valid

Question 5 asks for the **full** brief. The saved notebook still has the **short** one from question 4, and its cells were not run again.
With the short brief a signature is allowed, so the judge accepted that picture in the earlier run. 5 + 5 + 0 = 10 fits this exactly.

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

1. **The judge is only as good as the brief.** What you do not write down, it does not check.
2. **"No mistakes" can mean "no answer".** One judge failed with error 404 on all three pictures. It had 0 wrong `PASS`, so the ranking put it first.
3. **After a change, run every cell that depends on it.** An old brief in memory gives a clean number for the wrong question.
4. **Test the way out before you pay.** The Job was paid, and then the copy failed.
5. **A new Endpoint is slow.** It took 154.6 s to reach `RUNNING`, and the model did not answer yet.

## What was repaired

| Problem | Repair | Checked how |
|---|---|---|
| A judge that never answered won the ranking. Section 4 then stopped with error 404. | It is left out now, in [`04-judge-loop.ipynb`](04-judge-loop.ipynb) | Failed before and ran to the end after, with imitated models |
| Question 5 used the short brief | The notebook puts the full brief back and checks it | Same test |
| The Job was paid before the bucket was tested | [`03-gpu-tools.ipynb`](03-gpu-tools.ipynb) tests the bucket first (this was already there) | Ran to the end with an imitated cloud |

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

**Notebook 2.3, only if you want the four pictures. It uses a GPU and costs money.**
Set `BUCKET` in the same `.env` to your real bucket first, then use the same command with `03-gpu-tools.ipynb`.

> [!CAUTION]
> After 2.3, check `nebius ai endpoint list` and `nebius ai job list`. Nothing may be `RUNNING`.
> Never commit `.env`. This repository is public.

## Sources

| Source | Used for |
|---|---|
| [Homework 2](../../cohorts/2026/homework/02-multi-agent-media-workflows/homework.md) and [its form](../../cohorts/2026/homework/02-multi-agent-media-workflows/homework.yaml) | questions, options, scoring |
| [Lesson 2.3](../../02-multi-agent-media-workflows/03-gpu-tools.md) | Endpoint, Job, bucket errors |
| [Lesson 2.4](../../02-multi-agent-media-workflows/04-judge-loop.md) | judge, gate, "leave that model out" |
| [Lesson 05](../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) | H100 spot price of $2.07, a snapshot from November |
