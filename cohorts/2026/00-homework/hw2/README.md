# Homework 2: Media Agent (my notes)

> Notes on [Homework 2](../../homework/02-multi-agent-media-workflows/homework.md)
> and [Module 2](../../../../02-multi-agent-media-workflows/README.md).
> Every number comes from a saved notebook output or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2026-12-31.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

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
- [Optional: a test with learn-media](#optional-a-test-with-learn-media)
- [Sources](#sources)

## TL;DR

- **What:** an agent that rents a GPU, makes a picture and stops the GPU again. A second model, the judge, checks each picture before a video is made.
- **All six answers are proven** by real runs on 31 December: **3, 4, $0.03, 2, 15 and 2**. A second run on 1 January 2027
  gave [the same six](#verified-by-a-second-run).
- **Question 5 changed.** The old result of 10 used the wrong brief. The right run gives 15.
- **Main lesson:** the agent praised a "big bow" that is not in the picture. It never sees its own picture, so a judge must look.

![The five pictures of the second run on 31 December](pictures-run2.jpg)

## My answers

The numbers in this table are from 31 December. [`answers.json`](answers.json) holds the second run of 1 January 2027. Questions 1 to 3 come from
[`03-gpu-tools.ipynb`](03-gpu-tools.ipynb), questions 4 to 6 from [`04-judge-loop.ipynb`](04-judge-loop.ipynb).
The judge was `zai-org/GLM-5.3-Flash`, the `MODEL_NAME` of the course.

| # | Question | Saved result | Closest option |
|---|---|---|---|
| 1 | Tool calls with an Endpoint | `start_endpoint`, `generate_image`, `stop_endpoint` | **3** |
| 2 | Pictures from the Job | 4 (asked for 6, refused, then 4) | **4** |
| 3 | Cost per picture | 213.1 s / 3600 x $2.07 / 4 = $0.0306 | **$0.03** |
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
| 3 | About 142 of the 213 seconds passed before the Job was `RUNNING`. Four pictures share this start | $0.10 would need a Job of about 12 minutes |
| 4 | Without the rule about text, the picture with the signature gets `PASS` | Emma's picture stays `RETRY`, because "people or faces" is still in the brief |
| 5 | With the full brief the judge was right in all 15 calls | 10 was the result with the short brief, see below |
| 6 | The first batch has two bad pictures. The second batch was refused, so nothing more could be reviewed | `card.clips` is `None`: without a `PASS` there is no video |

### Why question 5 was 10 before

Question 5 asks for the **full** brief. The run of 15 December still had the **short** one from question 4.
A signature was allowed there, which fits 5 + 5 + 0 = 10 exactly. The judge was stable, but it had the wrong rules.

> [!WARNING]
> 15 of 15 covers only three pictures. It shows that the judge is stable on them. It does not show that it is right on new topics.

### Which judge?

One call per picture, with the full brief:

| Model | Right | Wrong `PASS` | Tokens |
|---|---|---|---|
| `zai-org/GLM-5.3-Flash` (chosen) | 3 of 3 | 0 | 4604 |
| `nvidia/Nemotron-3.5-Super-VL` | 3 of 3 | 0 | 5296 |
| `MiniMaxAI/MiniMax-M3.1-Flash` | no answer, only errors | 0 | 0 |

## Look at the pictures

The brief asks for a red bicycle **with a big bow on its handlebars**, a green lawn, a sunny morning and balloons tied to a fence.

> [!IMPORTANT]
> The remarks are an AI's opinion. Please look yourself.

| Picture | [First run](pictures-run1.jpg) | [Second run](pictures-run2.jpg) |
|---|---|---|
| Endpoint | No bow, a basket with a bow pattern | Bow, a little below the handlebars |
| Job, 1 | **Bow on the handlebars** | No bow |
| Job, 2 | No bow | Big bow at the back wheel. A mark like a **signature** in the corner |
| Job, 3 | No bow | No bow |
| Job, 4 | No bow, a red basket | No bow |

So 2 of 10 pictures have the bow where it belongs, or close to it. The mark in the corner also breaks "no text".

**The agents did not notice.** Their tools return only the path of a file, so they repeat their own prompt:

- First run, Endpoint: "a big polka-dot bow on the handlebars"
  ([saved notebook](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/blob/0fade15/00-homework/hw2/03-gpu-tools.ipynb)). The picture shows a basket.
- Second run, Job 3: "Close-up on the oversized satin bow". The picture shows a whole bicycle without a bow.

> [!TIP]
> The second Job agent also mixed sentences into its list of paths. Take the paths from the list `options`, which the code fills, never from the agent's answer.

## Time and cost of the runs

| Part | First run | Second run |
|---|---|---|
| Endpoint until `RUNNING` | 164.7 s | 154.3 s |
| Endpoint, order to saved picture | 322 s | 363 s |
| Endpoint, cost of 1 picture (estimate) | about $0.21 | about $0.23 |
| Job until `RUNNING` | 142 s | 142.4 s |
| Job, whole time for 4 pictures | 210 s | 213.1 s |
| Job, cost of 4 pictures | $0.12 | $0.12 |

The price is $2.07 per hour. The Endpoint estimate uses the times in the file names, plus 41 s to stop.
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
| `NotEnoughResources` | No machine was free. It costs nothing. | Try later. In the optional part: [`HW2_GPU=h100-spot`](#run-the-test-with-learn-media). |
| `The ... endpoint is STOPPED` | Nebius took the spot machine back. | Run it again, or use `pricing="on-demand"`, which costs more. |
| `Job ... ended FAILED` | The program in the Job stopped. | `nebius ai job logs <job-id>` shows why. |
| `There is no open job ...` or `The cloud still knows ...` | Messages of `media_tools.py close`. | See "Job deleted by hand?" in [Run the test with learn-media](#run-the-test-with-learn-media). |

Problems with the setup, the bucket or Git: [troubleshooting of all homeworks](../README.md#troubleshooting).

## Optional: a test with learn-media

> [!NOTE]
> **The homework does not need this part.** It uses the engine of `learn-media`, a private project that is built and reviewed in
> [its own repository](https://github.com/celik-muhammed/learn-media). So only its owner can run these two notebooks. Everybody can read their
> saved outputs, and `bash cohorts/2026/00-homework/rerun.sh check` runs the tests of the judge without it.

The homework is the exercise. The same steps, used for real pictures about machine learning, stand in their own files:

| File | What it does | State |
|---|---|---|
| [`03-gpu-tools-project.ipynb`](03-gpu-tools-project.ipynb) | an agent makes pictures for *support vector machines* | ✅ real run on 31 December: 4 pictures, one job, about $0.30 (estimate) |
| [`media_tools.py`](media_tools.py) | the three tools of the agent, one limit, a log | 33 tests in [`test_media_tools.py`](test_media_tools.py) |
| [`04-judge-loop-project.ipynb`](04-judge-loop-project.ipynb) | tests a judge, compares it with a person, decides | ✅ three real runs on 31 December. Decision: picture `e56e0b` is accepted, see [what the runs showed](#what-the-real-runs-showed) |
| [`judge_tools.py`](judge_tools.py) | test pictures with known answers, the judge, the decision | 30 tests in [`test_judge_tools.py`](test_judge_tools.py) |
| [`labels-svm.json`](labels-svm.json) | the answers of the person | proposed by an AI, confirmed by the owner. For the study a person has to answer first |

### The process

```mermaid
flowchart LR
    F["1. Facts<br/>computed, with source"] --> W["2. Wave<br/>agent, limit, job"]
    W --> L["3. Labels<br/>by a person"]
    L --> J["4. Judge<br/>measured against the labels"]
    J --> D{"5. All questions<br/>right?"}
    D -->|yes| R["Record with receipt"]
    D -->|"no, tries left"| W
    D -->|"no, none left"| X["Exact plot by code"]
```

| Lesson of the homework | What our project does |
|---|---|
| The agent praised a bow that was not there | The agent never describes a picture. The report comes from receipts |
| A limit in the code held, a limit in the prompt did not | One limit for all waves together, saved in files, open jobs counted with their worst case |
| Starting costs more than drawing | One job for many ideas. A finished picture is never made again |
| An old brief gave a clean number for the wrong question | Prompt, plot, seed and model give a picture its name, so a change gives a new name |
| The judge knows only the brief | Each idea has its own yes or no questions, and one right answer must be "no" |
| 15 of 15 on three pictures proves little | A person labels first, without knowing how the picture was made |

**Why not [Sana](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers) as in the homework?** learn-media already has an engine with jobs, limits and receipts, and it uses FLUX.2 klein.
A second engine would repeat all of that. This way we also compare "words alone" with "words and exact plot", which is the
question of the research project, and the pilot of learn-media can take these pictures over.

### Run the test with learn-media

learn-media is a private repository, so clone it once, on your computer, in the main folder of this repository. `out/` is ignored by git:

```bash
git clone --branch claude/nebius-pilot https://github.com/celik-muhammed/learn-media out/learn-media
```

Then the [helper](../README.md#quick-rerun) has one line for each step: the dry run, the real run, and the judge.

```bash
bash cohorts/2026/00-homework/rerun.sh hw2/03p
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw2/03p real
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw2/04p
```

The same without the helper, and what it means:

**Dry run.** No GPU, no money, only some calls to the language model:

```bash
uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2/03-gpu-tools-project.ipynb
```

**Real run.** About $0.18 (an estimate), never more than $1.56 for its one job:

```bash
HW2_REAL=yes uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2/03-gpu-tools-project.ipynb
```

**No machine free?** Then the job waits for about 30 minutes, ends with `NotEnoughResources` and costs nothing. The notebook
stops and says so. Put `HW2_GPU=h100-spot` before the same command to use an H100 spot machine: about $0.25 (an estimate from
the price of November). A spot price has no upper limit, so look at the
[price of today](https://nebius.com/spot-prices) first.

**Job deleted by hand?** Then the notebook stops, because it cannot know what the job has cost. Look at the cost under
**Billing → Usage** and close the job in the book, here with $0:

```bash
uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python cohorts/2026/00-homework/hw2/media_tools.py close hw2-21f906f3-002 --usd 0 --why "deleted before it got a machine"
```

It refuses to close a job that the cloud still knows.

**What is it doing?** In a second terminal: `tail -f out/learn-media/runs/hw2-progress.txt`

**Notebook 04, the judge.** No GPU, about 30 calls to language models. First write your answers into `labels-svm.json`,
because the judge's answers about our pictures stay hidden until then:

```bash
uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2/04-judge-loop-project.ipynb
```

> [!NOTE]
> **Notebook 04 starts no Job and no Endpoint**, so the Jobs and Endpoints pages of Nebius show nothing. It runs on your
> computer and sends the pictures to language models in Nebius [Token Factory](https://tokenfactory.nebius.com/). Only notebook 03 starts a GPU Job.

**What is it doing?** In a second terminal, count the saved answers:

```bash
watch -n 2 'grep -c "\"model\"" cohorts/2026/00-homework/hw2/judge-memory.json'
```

The file keeps the answers of earlier runs, so look at how much the number grows. After a change of the questions,
a full run adds 30:

| Step | New answers |
|---|---|
| first model, 9 test pictures | 9 |
| second model, 9 test pictures | 9 |
| the best model, your 4 pictures, 3 times each | 12 |

- **The number stands still:** the model is probably busy. The notebook asks again, for up to about 6 minutes per answer.
- **You stopped it:** saved answers are not lost. Start the same command again, and only the missing ones are asked.
- **It ends below 30:** an answer is missing, no judge passed the test, or the questions did not change.

### Why the judge is built like this

| Choice | Reason | Source |
|---|---|---|
| Test the judge on pictures with known answers | "test a judge on images with known verdicts before you trust it" | [lesson 2.4](../../../../02-multi-agent-media-workflows/04-judge-loop.md) |
| Fewest wrong `PASS` first, then right answers, then tokens | a wrong `PASS` is the worse mistake | lesson 2.4 |
| One pinned model, no fallback | a fallback is "a model you didn't test" | lesson 2.4 |
| Rules in code | "Nothing in the prompt makes it do that" | lesson 2.4 |
| A model with an error cannot win | "leave that model out: it can't be your judge" | lesson 2.4 |
| The test pictures are drawn by code | our own addition: the right answers are computed, so no label can be wrong by opinion | [`judge_tools.py`](judge_tools.py) |
| The judge only answers questions, code gives the verdict | our own addition: we see which question failed | [`judge_tools.py`](judge_tools.py) |

### What the real runs showed

| Finding | What it means |
|---|---|
| Only `GLM-5.3-Flash` may judge: 29 of 31 test answers right. `Nemotron-3.5-Super-VL` had 26 and refused a right picture | The test finds differences that three pictures did not show |
| GLM said "exactly 2 rings" for the picture with three | It refused that picture only because of a second, also wrong, answer. So counting is its weak side |
| Picture `ce435b` got `PASS` three times, but it has an extra group of dots | Our four questions did not ask about extra dots. Repaired with a fifth question and a test picture with an extra group. In the second run GLM found the extra group in the test picture and in all three looks at `ce435b` |
| One call gave no answer, and our code counted that as a mistake of the picture | Repaired: it stays `OPEN`, and only this answer is asked again |
| Second run: the good picture `e56e0b` got `RETRY`, because one of three looks said that dots are between the dashed lines | The judge meant the two ringed dots **on** the dashed lines. It made the same mistake with the correct test picture `right-2`. Question 3 did not say if such dots count, so we changed the question, not the picture: "A dot on a dashed line does not count." |
| Third run: GLM gave 44 of 44 right test answers, `e56e0b` got `PASS` three times, and the other three pictures got `RETRY` | The clearer question works. Nine test pictures and one idea are still a small test |
| Third run: one of three looks did not see the extra group in `ce435b` | One look is not enough. The rule "all three looks must be right" caught it |

> [!NOTE]
> The test pictures look like exact plots. A judge that passes this test can still be wrong about hand-drawn pictures.
> That is why your own answers count as well.

> [!IMPORTANT]
> Keep the folder `out/learn-media`. Its `store/` and `runs/` hold the pictures, the receipts and the money that is spent.
> Without `runs/` the limit begins again at zero.

## Sources

| Source | Used for |
|---|---|
| [Homework 2](../../homework/02-multi-agent-media-workflows/homework.md) and [its form](../../homework/02-multi-agent-media-workflows/homework.yaml) | questions, options, scoring |
| [Lesson 2.2](../../../../02-multi-agent-media-workflows/02-agent.md) | first agent, `view_image` |
| [Lesson 2.3](../../../../02-multi-agent-media-workflows/03-gpu-tools.md) | Endpoint, Job, bucket errors, what costs money |
| [Lesson 2.4](../../../../02-multi-agent-media-workflows/04-judge-loop.md) | judge, gate, "leave that model out" |
| [Lesson 05](../../../../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md) | H100 spot price of $2.07, a snapshot from November |
