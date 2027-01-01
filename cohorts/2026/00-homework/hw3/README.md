# Homework 3: Factory Scale Challenge (my notes)

> Notes on [Homework 3](../../homework/03-batch-media-generation-at-scale/homework.md)
> and [Module 3](../../../../03-batch-media-generation-at-scale/README.md).
> Every number comes from a saved notebook output or a linked page. Where something is an estimate
> or an opinion, the text says so. Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

## Contents

- [TL;DR](#tldr)
- [My answers](#my-answers)
- [The files](#the-files)
- [Verified by a second run](#verified-by-a-second-run)
- [What the course notebooks showed](#what-the-course-notebooks-showed)
- [The sample and the homework run](#the-sample-and-the-homework-run)
- [Our own project, notebook 07](#our-own-project-notebook-07)
- [Run it](#run-it)
- [Troubleshooting](#troubleshooting)
- [What was repaired](#what-was-repaired)
- [What I learned](#what-i-learned)
- [Still open](#still-open)
- [Sources](#sources)

## TL;DR

> [!IMPORTANT]
> **The notebook for the homework is [`05-factory-course.ipynb`](05-factory-course.ipynb).** `01` to `04` are the lessons, and
> [`06-factory-sample-project.ipynb`](06-factory-sample-project.ipynb) is only an extra sample with our own orders.

- **What:** 200 pictures, drawn by several Spot Jobs at the same time. One Job is interrupted on purpose, and nothing may
  be drawn twice.
- **State: done on 1 January 2027.** All 200 orders have a picture, after 20.62 minutes and for about $1.55. 4 Jobs
  worked at the same time, and nothing was drawn twice. 11 of 20 judged pictures passed.
- **Verified:** a [second run](#verified-by-a-second-run) gave the same 200 pictures, byte for byte.
- **Before that,** our own study cards were stopped by our quality limit after 10 pictures.
- **Main lesson:** the start is the price. One picture took about 400 s, 25 pictures in two Jobs about 7 minutes.
- **Our own project** ([07, 07.1, 07.2](#our-own-project-notebook-07)) is done too: 200 pictures from real data, 197 good recordings, 197 videos.
  The run with all 200 cost $0.73, the small one before it $0.18, and pictures and videos $0.
- **The judge changed:** Nebius removed the course's judge on 21 December, see [below](#what-was-repaired).

## My answers

The form closed on 22 December, so these answers are practice. All three homeworks on one page: [ANSWERS.md](../ANSWERS.md).

| # | Question | Field in [`summary.json`](runs/hw3-course-1-f491fec28dde/summary.json) | **Answer: notebook 05** | Sample, notebook 06, stopped |
|---|---|---|---|---|
| 1 | Minutes from the first order to the end | `actual_wall_min` | **20.62** | 10.01 |
| 2 | Most Spot Jobs at the same time | `peak_parallel_jobs` | **4** | 1 |
| 3 | Whole cost with recovery and judge | `total_cost_usd` | **$1.5486** | $0.3446 |
| 4 | Pictures drawn again | `regenerated_count` | **0** | 0 |

The cost is an estimate: the time of each Job from its order to its end, at $2.50 per hour, plus $0.0127 for the judge. The
proof is in [`evidence.json`](runs/hw3-course-1-f491fec28dde/evidence.json). The sample has its own
[`summary.json`](runs/hw3-covers-1-dc024968f588/summary.json) and [`evidence.json`](runs/hw3-covers-1-dc024968f588/evidence.json).

## The files

| File | What it does | GPU | State |
|---|---|---|---|
| [`01-batch-jobs.ipynb`](01-batch-jobs.ipynb) | the course: one Job, then two at the same time | paid | ✅ real run |
| [`02-spot-resume.ipynb`](02-spot-resume.ipynb) | the course: cancel a Job and go on | paid | ✅ real run |
| [`03-batch-costs.ipynb`](03-batch-costs.ipynb) | the course: how many orders per Job? | free | ✅ recorded example |
| [`04-run-limits.ipynb`](04-run-limits.ipynb) | the course: stop when too few pictures pass | free | ✅ recorded example |
| [`05-factory-course.ipynb`](05-factory-course.ipynb) | **the homework**: the 200 orders of the course | paid with `HW3_REAL=yes` | ✅ two full runs, all 200 pictures |
| [`06-factory-sample-project.ipynb`](06-factory-sample-project.ipynb) | an extra sample: 200 study cards of our own | paid with `HW3_REAL=yes` | ✅ stopped by the quality limit after 10 pictures |
| [`07-factory-project.ipynb`](07-factory-project.ipynb) | **our own project**, step 1: 200 true pictures | free | ✅ all 200 |
| [`07.1-audio-generation.ipynb`](07.1-audio-generation.ipynb) | step 2: a spoken explanation for each picture | paid with `HW3_REAL=yes` | ✅ all 200 recordings, 197 good, 18.2 minutes, $0.73 |
| [`07.2-video-generation.ipynb`](07.2-video-generation.ipynb) | step 3: a video from picture and voice | free | ✅ [197 videos](runs/hw3-videos-tall/films.csv), 60 minutes on our computer, $0 |
| [`08-films-project.ipynb`](08-films-project.ipynb) | one film with its own rules, an AI scene is an option | free, AI scene paid with `HW3_REAL=yes` | 🟡 the new settings wait for their first saved run. AI scene: an experiment that is over |
| [`studio/`](studio/PROJECT.md) | the code of 07, 07.1, 07.2 and 08: pictures, texts, voice, checks, data set, videos | | tests in [`studio/tests`](studio/tests) |
| [`ledger.py`](ledger.py) | time, cost and limits of a run, for 05 to 08 | | tested with all |
| [`factory.py`](factory.py) | the steps, the limits, the judge and the proof | | tests in [`test_factory.py`](test_factory.py) |
| [`orders.py`](orders.py), [`orders.csv`](orders.csv) | the 200 orders | | tests in [`test_orders.py`](test_orders.py) |

## Verified by a second run

Notebook 05 ran again on 1 January 2027 with a new name, so everything was ordered and drawn again
([`summary.json`](runs/hw3-course-2-7469c71d0c3a/summary.json), [`evidence.json`](runs/hw3-course-2-7469c71d0c3a/evidence.json)):

| Evidence | First run | Second run | Result |
|---|---|---|---|
| 1. Minutes | 20.62 | 19.70 | ✅ 4% less |
| 2. Jobs at the same time | 4 | 4 | ✅ equal |
| 3. Cost | $1.5486 | $1.5512 | ✅ nearly the same |
| 4. Drawn again | 0 | 0 | ✅ equal |
| 200 pictures | | | ✅ all byte-identical |
| Judge, 20 pictures | 11 passed | 11 passed | ⚠️ the same number, but 4 verdicts changed |

**The pictures are repeatable, the judge is not.** `k02` and `k74` changed from `PASS` to `RETRY`, and `k158` and `k179` from
`RETRY` to `PASS`, although the files are the same. So a pass rate from one look can be different next time.

## What the course notebooks showed

| Notebook | Result |
|---|---|
| 01 | 25 of 25 pictures. Both Jobs worked at the same time for 182.5 s |
| 02 | 5 pictures saved before the cancel, 20 drawn after it, none twice |
| 03 (recorded) | one accepted picture costs $0.2034 with 1 order per Job, and $0.0087 with 25 orders per Job |
| 04 (recorded) | stopped after 5 pictures: 3 passed (60%), 70% were needed |

**The times of one real Job,** 13 pictures on a Spot H100:

| Part | Seconds | Share |
|---|---:|---:|
| from the order until the start | 213 | 53% |
| worker: load the model and draw | 186 | 47% |
| together | 400 | 100% |

## The sample and the homework run

### What the sample showed (notebook 06)

20 topics times 10 animals. Each picture shows a scene that helps to remember the topic, for example *a fox walking in
the middle of a wide street between two rows of houses* for support vector machines. Scenes and no diagrams, because in
[homework 1](../hw1/README.md) none of ten diagrams was right (an AI's opinion).

![The ten pictures that the judge saw](runs/hw3-covers-1-dc024968f588/judged.jpg)

Order: `k01` to `k05` above, `k06` to `k10` below. The judge gave `PASS` to `k02` and `k04`.

| What went wrong | Pictures |
|---|---|
| a wrong number of things | `k01` four houses, not three · `k05` two baskets, not three · `k07` four pies, not five |
| an action or a detail is missing | `k03` the fork is not clear · `k06` no long shadow · `k08` the lens is not over the footprints · `k10` the rope |
| something that nobody ordered | `k09` a child · `k06`, `k08` and `k10` small marks like a signature |

- **The judge is strict, but mostly right** (an AI's opinion after a look at all ten).
- **It is not perfect:** it saw a small round mark in `k03` and refused it, but did not name a similar one in `k04`.
- **The orders are too hard for this model.** It draws one animal in one place well. It does not count well.

### The homework run: the orders of the course (notebook 05)

Decided by the owner on 1 January 2027. [Notebook 05](05-factory-course.ipynb) uses the course's
[`kids.csv`](../../../../01-consistent-media-generation-on-serverless-gpus/assets/kids.csv) with its 200 prompts, and the checklist of lesson 3.3 for the judge. Each
picture has one gift and nothing to count.

**It has a free look into the future:** notebook 01 drew the first 25 of the same orders. The judge looks at these saved pictures
first. If fewer than 4 of the first 10 pass, no Job is ordered.

**The first look, on 1 January 2027: 0 of 25 passed, so nothing was ordered.** Sana paints a small signature into the bottom
right corner of every picture, and the checklist forbids signatures. The course's
[example run](../../../../04-evaluation-observability-production/04-production-readiness.md) had the same result and says:
"rewording the prompt will not fix it: the image step needs to change".

**What we change** (the owner's decision): a strip of 7% is cut off the right and the bottom, and the
rest is enlarged to the old size, before the judge looks. The
checklist stays as strict as it was, and the drawn picture stays unchanged in the bucket. The next free check showed that it
is enough.

**The second look, with trimmed pictures: 12 of 25 passed, and 7 of the first 10.** So the paid run could start.

### What the full run showed

![The 20 pictures that the judge saw](runs/hw3-course-1-f491fec28dde/judged.jpg)

| Job | Pictures | Waited for the start | Worked |
|---|---:|---:|---:|
| group 1, cancelled by us | 10 | 219 s | 286 s, with the pause and the cancel |
| rest of group 1 | 40 | 215 s | 209 s |
| group 2 | 50 | 215 s | 216 s |
| group 3 | 50 | 210 s | 216 s |
| group 4 | 50 | 208 s | 218 s |

- **Nearly half of the GPU cost was waiting:** 1,065 of 2,212 seconds passed before a Job started.
- **The interruption worked.** 10 pictures were saved, the next Job drew only the other 40, and the 10 files are unchanged.
- **11 of 20 judged pictures passed** (55%): 7 of the first 10, and 4 of the second 10. The other 180 were not judged.
- **200 orders are only 89 different pictures.** The course's list has 89 different gifts. Orders with the same gift have the
  same prompt, and Sana drew exactly the same file for them.
- **The judge contradicted itself.** `k74` and `k179` are the same file with the same checklist. One got `PASS` and the other
  `RETRY`. So one look is not enough for a hard decision. In [homework 2](../hw2/README.md) we ask three times.

All 200 pictures: [`all.jpg`](runs/hw3-course-1-f491fec28dde/all.jpg)

### Does it do what the homework asks?

| The homework wants | Where it happens |
|---|---|
| 200 orders with ID, `wish`, `greeting` and `prompt` | the course's file, checked by `course()` in [`orders.py`](orders.py) and by the worker's `load_kids` |
| budget, deadline and pass rate before the start | `Limits`: $3, 60 minutes, 4 of the first 10 |
| groups, a timeout, `--preemptible --follows-spot-price` | 4 groups of 50, 15 minutes, ordered with the course's own `submit` |
| cancel one Job after some pictures and wait until it stops | group 1, after 10 saved pictures |
| the next Job gets only the missing IDs | 40 orders in `group-1-rest` |
| prove it with the worker's own times and with fingerprints | `generated_on_resume`, `regenerated_count`, `evidence.json` |
| at least one picture judged with your brief | two samples of 10, with `review_picture` |
| cost of every Job, also the interrupted one, plus the judge | `total_cost_usd` |
| one `summary.json` for the whole run | written at the end, also after a stop |

**Three things differ from the course:**

1. **The judge** is `zai-org/GLM-5.3-Flash`, because Nebius removed the course's model. Its instructions, its checklist and the
   form of its answer are the course's.
2. **The cut of 7%** on the right and at the bottom, where Sana paints a signature. Only the judge and the reader see the
   trimmed copy, the drawn picture stays as it is in the bucket.
3. **The list.** The homework page starts from [`examples/mediafactory/data/kids.csv`](../../../../examples/mediafactory/data/kids.csv) and wants you to
   write the three texts. We took the [list of module 1](../../../../01-consistent-media-generation-on-serverless-gpus/assets/kids.csv), where the
   course has already written them. It has the same 200 IDs and names, but from `k25` on most ages and gifts are different.

### The plan

```mermaid
flowchart TD
    O["200 orders"] --> A["Job 1 draws 10"]
    A --> X["We cancel it<br/>= the interruption"]
    X --> J{"4 of these<br/>10 pass?"}
    J -- no --> S["Stop"]
    J -- yes --> P["4 Jobs at the same time:<br/>40 missing + 3 x 50"]
    P --> M{"Pictures missing?"}
    M -- "yes, once" --> P2["One more Job"]
    M -- no --> R["Judge looks<br/>at 10 others"]
    P2 --> R
    R --> Z["summary.json<br/>evidence.json"]
```

| Question | Decision | Why |
|---|---|---|
| **What** do we draw? | the course's 200 orders, one gift in each picture | Nothing to count. Our own scenes had failed in the [sample](#what-the-sample-showed-notebook-06). |
| **How many** Jobs? | 4 groups of 50 | Each Job pays its own start, so never one Job per picture. |
| **When** does the judge look? | after the cancel | A waiting GPU costs money. |
| **Which** judge? | GLM-5.3-Flash | Nebius names it as the replacement, and it passed our test in [homework 2](../hw2/README.md). |
| **Where** is the proof? | in the bucket and in `evidence.json` | Fingerprints show that no saved picture has changed. |
| **How** is the money limited? | $3, 60 minutes, no start above $3 per hour, 15 minutes per Job | The limits stand in code. The last one also holds when the computer is off. |

The reason for each limit stands in [notebook 05, part C](05-factory-course.ipynb#limits).

## Run it

### The homework, notebook 05

**1. The free check.** It orders nothing. It tests the login, the bucket, the price and the judge:

```bash
git pull
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-course.ipynb
```

**2. The real run,** about 20 minutes and $1.55. It needs a new name each time. With an old name it only shows the finished run.
The command shows nothing until its end:

```bash
HW3_RUN=hw3-course-3 HW3_REAL=yes uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/05-factory-course.ipynb
```

**3. Watch it** on the [Jobs page](https://console.nebius.com/serverless/job), or in a second terminal:

```bash
watch -n 10 nebius ai job list
```

First you see one Job, which ends as `CANCELLED`. That is the planned interruption. After a short pause for the judge, four
Jobs run at the same time.

**4. Save it.** First look that no Job is open:

```bash
nebius ai job list
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: our factory run"
git push origin homework
```

> [!IMPORTANT]
> After an error run the same command again. It goes on with the same run, and nothing is ordered, drawn or judged twice.
> What each message means is in [Troubleshooting](#troubleshooting).

### The sample, notebook 06

It works the same way. The first command shows the finished run of 10 pictures again. The second one orders a new run:

```bash
# free check
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/06-factory-sample-project.ipynb
# real run, a new one
HW3_RUN=hw3-covers-2 HW3_REAL=yes uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/06-factory-sample-project.ipynb
```

> [!CAUTION]
> At the end no Job may be open: `nebius ai job list`. Never commit `.env`. This repository is public.

### Our own project, notebook 07

Three steps, one notebook for each. Every step can run alone and reads the finished work of the step before. So you never start from
zero, and nothing is paid twice.

| Step | What it makes | Cost |
|---|---|---|
| [07](07-factory-project.ipynb) | 200 true pictures from real data: 50 posters and 150 plots | free, about 1 minute |
| [07.1](07.1-audio-generation.ipynb) | a spoken explanation for each picture, every number checked | **paid**, only with `HW3_REAL=yes`: $0.73 for all 200 |
| [07.2](07.2-video-generation.ipynb) | a video from picture and voice, with subtitles | free |

Everything about it, with the proof of each claim, is in [`PROJECT.md`](studio/PROJECT.md).

![All 50 posters](studio/sheets/all-posters.jpg)

#### Copy and run

The short way, one line for each step, with the [helper](../README.md#quick-rerun):

```bash
bash cohorts/2026/00-homework/rerun.sh hw3/07
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw3/07.1
```

```bash
HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3/07.2
```

The long way, without the helper. Each block is complete: it gets the newest files, runs the notebook, and saves the result on GitHub. Copy the whole block into a
terminal, from any folder of this repository. You can run it again at any time, finished work is kept. `nothing to commit` at the end
is fine: then nothing has changed.

**07, the pictures.** Free, no account needed:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/07-factory-project.ipynb
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: our own project, pictures"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.1, the audio, a free check.** It counts what is missing, shows an estimate, and shows the finished run again:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/07.1-audio-generation.ipynb
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: our own project, audio check"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.1, the audio, for real.** The first 200 recordings are in the bucket and are used again. So this orders only the
[four new ones](studio/PROJECT.md#the-second-run), about $0.28 (estimate). After that it orders nothing and only shows the run. In an
empty bucket all 200 cost about $0.75 to $1.02 (estimate). `HW3_POLICY=small` before `HW3_REAL=yes` orders only 5, about $0.28:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
HW3_REAL=yes uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/07.1-audio-generation.ipynb
nebius ai job list
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: our own project, audio"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.2, one video.** Free, it cannot order anything. It reads the recording from the bucket, so you must be logged in:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/07.2-video-generation.ipynb
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: our own project, one video"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.2, all videos.** One for every good recording, 197. Our run took 60 minutes. Finished videos are not made again. For a few write their names, for example
`HW3_VIDEOS=k-means-1,hierarchical-clustering`:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
HW3_VIDEOS=all uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/07.2-video-generation.ipynb
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: our own project, all videos"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

### The films, notebook 08

One film with its own rules. The recommended settings are in [`film.toml`](studio/policies/film.toml): upright, `medium` length, no
AI scene, no cost. Use it if a film must have a fixed length, or if you want to try an AI scene at the start. For many videos at
once use 07.2.

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/08-films-project.ipynb
git add cohorts/2026/00-homework/hw3
git commit -m "HW3: a film from true plots"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

#### Five lengths

A film has one of five lengths. `length` in [the policy of notebook 08](studio/policies/film.toml) names it, and a film that does not fit is refused
before a GPU is ordered. Without this line it is `medium`. Notebook 07.2 does not refuse: it only writes the name into its table.

| Name | Seconds | Where the value comes from | What fits in |
|---|---|---|---|
| `bumper` | 5-6 | YouTube [bumper ads](https://support.google.com/youtube/answer/2375464?hl=en): at most 6 s | one sentence |
| `short` | 7-15 | LinkedIn: [7 to 15 s are most often watched to the end](https://business.linkedin.com/marketing-solutions/success/best-practices/video-ad-tips) | one plot, **most of our 150** |
| **`medium`** | **16-34** | TikTok: [21 to 34 s work best](https://ads.tiktok.com/business/en/guides/video-advertising-guide). LinkedIn: about 30 s | one poster, **all of our 50** |
| `long` | 35-60 | YouTube Shorts ads: [below 60 s](https://support.google.com/google-ads/answer/16041697?hl=en-AU) | two posters |
| `extended` | 61-180 | the most for [YouTube Shorts](https://support.google.com/youtube/answer/15424877?hl=en) and for the [recommendations of Instagram](https://creators.instagram.com/blog/instagram-recommendations-eligibility-tips-creators) | a small lesson |

- **The seconds** come from the platforms (read on 1 January 2027). Most of them are written for ads. The borders between them are our
  choice.
- **The names:** we found no common standard with five names. `bumper` is the word of YouTube. `short`, `medium` and `long` are used by
  [YouTube](https://developers.google.com/youtube/data/reference/rest/v3/search/list) and LinkedIn, but with other limits. `extended`
  is our word.

#### The AI scene, an experiment that is over

Two paid tries on 1 January 2027, about $1.03 together. The video model works on a Spot Job, but a car on a road explains no machine
learning. So the film starts with the true plot now, and the scene is only an option (`HW3_POLICY=films-small`).

| Try | What happened |
|---|---|
| [First](runs/hw3-films-small-bf210a595fac/summary.json), $0.53 | The Job loaded 34 GB in about 14 minutes. Then [Nebius took the machine away](https://docs.nebius.com/compute/virtual-machines/preemptible): that is the risk of the low price. The limit of $0.50 was too small for two starts. Now it is $0.75. |
| [Second](runs/hw3-films-small-2-aba2bd904b05/summary.json), $0.50 | Three scenes, 172 seconds of GPU time for each one, 36.9 minutes in all. The judge refused [all three](runs/hw3-films-small-2-aba2bd904b05/scenes.jpg), mostly because of letters on the number plates. |

What we measured is in [PROJECT.md](studio/PROJECT.md#films). A person may still take a refused scene. This orders nothing:

```bash
HW3_POLICY=films-small HW3_CHOOSE=explain-a-model=2 HW3_RUN=hw3-films-small-2 HW3_REAL=yes uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3/08-films-project.ipynb
```

## Troubleshooting

### Log in again

The login at Nebius ends after some time. Then you see `Log in again in a terminal: nebius iam whoami --no-browser`.
Nothing was ordered and nothing was paid. In a terminal of the same container:

```bash
nebius iam whoami --no-browser   # open the link that it prints, and log in
```

When it prints your account, start the same command again. If the browser cannot open the last page, look at
[the login in a container](../../../../.devcontainer/README.md#log-in-again).

### Other messages

| What you see | Why | What to do |
|---|---|---|
| any error in the middle of a run | All open Jobs are cancelled. What is in the bucket stays. | Run the same command again. It goes on where it was. |
| `This run is over, nothing is ordered` | This run name is finished. | Nothing, if you only want to read it. For a new run use a new name, such as `HW3_RUN=hw3-course-3`. |
| `stopped by the quality limit`, `quality: ...` or `stopped by the limit of ...` | A limit for quality, time or money has stopped the run. A real result and no error. | Save it and look at the first pictures or recordings. |
| `Nothing started: a GPU hour costs ...` | The spot price is above our limit. Nothing was ordered. | Try again later. |
| `No clear price ...` | The price page and the Nebius CLI gave no single price. For the L40S of the films this was a mistake of ours until 1 January 2027: its price is fixed, so it is in no live list. Then `git pull` is enough. | Look at the [live prices](https://nebius.com/spot-prices) and put `HW3_PRICE=<price>` before the command. |
| `Not started: too few of the saved pictures passed` | The free check says that the paid run would stop. Only in notebook 05. | Look at the pictures first. Nothing was paid. |
| `has other rules or texts. Choose a new run name.` | The policy or the texts changed after this run began. | Put `HW3_RUN=<new name>` before the command. Recordings that are still right are used again. |
| `No good recording for: ...` in notebook 07.2 or 08 | The voice of this picture is missing or not good. | Run [notebook 07.1](#our-own-project-notebook-07) first, or choose another picture. |
| `The program ffmpeg is missing` in notebook 07.2 or 08 | The package for videos is not in the command. | Use the whole command from [above](#our-own-project-notebook-07), with `imageio-ffmpeg`. |
| a video has no sound in VS Code | VS Code [plays no AAC sound](https://code.visualstudio.com/api/extension-guides/webview), and this is the usual sound of MP4 files. The video is fine. | Open it in your browser or your video player. The examples in `runs/` have MP3 sound, so they also play in VS Code. |
| `No film for ...: 9 sentences, but only 7 pauses` | The voice made no clear stop between two sentences, so the subtitles cannot follow. | Nothing. The other videos are made. |
| `Nebius took the machine away` | A Spot machine is cheap, because Nebius may take it back at any time. | Nothing. One new Job is ordered by itself, within the limits. If it happens again, run the command later with a new `HW3_RUN`. |
| `stopped, because a program failed` | The program in the Job ended by a mistake. No second Job is ordered, because it would fail too. | Read the end of its log in section 3 of the notebook, and send it to us. After the repair use a new `HW3_RUN`. |
| the computer goes off | The cloud does not notice it. | Each Job ends by itself at its time limit. Look at `nebius ai job list`, then run the same command again. |

Problems with the setup, the bucket or Git: [troubleshooting of all homeworks](../README.md#troubleshooting).

## What was repaired

| Problem | Repair | Checked how |
|---|---|---|
| `google/gemma-3-27b-it is unavailable on this account`. Nebius [removed the model](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) on 21 December 2026 | Our notebook uses `zai-org/GLM-5.3-Flash`. The old name stays as a comment, and the files of the course are unchanged | the real model gave two right answers on 1 January 2027 |
| A judge could be wrong, and we would see it only after the first paid Job | The judge must first give two right answers about a known picture | same tests |
| The public price page refused our program: `HTTP Error 403: Forbidden` | The program says its name now. If the page still refuses, the Nebius CLI reads the same prices | tests with an imitated page and CLI, the next free check shows it |
| A busy judge (error 529) would stop the run | The same judge is asked again, for up to about 6 minutes | same tests |

> [!NOTE]
> The old model is also named in the files of [module 4](../../../../04-evaluation-observability-production/README.md). They need the
> same change before you use the judge there.

## What I learned

1. **The start is the price.** More than half of a Job with 13 pictures was waiting for the machine.
2. **Jobs at the same time save time, but no money.** Each one pays its own start.
3. **The saved picture is the checkpoint.** What is missing in the bucket is what must be ordered.
4. **`COMPLETED` does not mean good.** Several pictures in notebook 01 miss their gift (an AI's opinion).
5. **A model in the cloud can disappear.** Test the judge before you rent a GPU.
6. **A small sample saves money.** Ten pictures for $0.34 showed that 200 would be a waste.
7. **Do not order numbers from this model.** "Three houses" gave four.
8. **Do not weaken the check, repair the picture.** A cut of 7% took the pass rate of 25 pictures from 0 to 48%.
9. **Look for equal orders first.** 89 pictures would have been enough for these 200 orders.
10. **One look of a judge can be luck.** In the second run 4 of 20 verdicts changed for the same files.

## Still open

- [x] The new judge answers right.
- [x] The free check reads the price: $2.50 per hour on 1 January 2027.
- [x] The first real run and its four answers.
- [x] The first free check of notebook 05: 0 of 25 passed, because of the painted signature.
- [x] The same free check with trimmed pictures: 12 of 25 passed.
- [x] The full run with all 200, and a second one to verify it.
- [x] `07-factory-project.ipynb`, our own project for machine learning, is built.
- [x] Its free check and the small real run.
- [x] The run with all 200: 197 good, 3 need a person ([result](studio/PROJECT.md#7-what-it-can-prove)).
- [ ] `08-films-project.ipynb` with the new settings: built and tested, but its outputs are not saved yet. Run `rerun.sh hw3/08`, it is free.
- [x] Notebook 07 in three steps: pictures, audio, video.
- [x] 07.2 with the real bucket: 197 videos, one for every good recording.
- [x] Two sentences that were not exact are repaired in the pictures and texts, and the check knows `½` and words that sound the same.
- [ ] Their recordings: one Job for four texts, `rerun.sh hw3/07.1 real` ([the second run](studio/PROJECT.md#the-second-run)). Then the videos again, free.
- [ ] A person listens to the 20 recordings in `labels.csv`.
- [ ] A short text for a post.

## Sources

| Source | Used for |
|---|---|
| [Homework 3](../../homework/03-batch-media-generation-at-scale/homework.md) | questions, rules, `summary.json` |
| [Lesson 3.1](../../../../03-batch-media-generation-at-scale/01-batch-jobs.md) | groups and Jobs at the same time |
| [Lesson 3.2](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md) | cancel, go on, fingerprints |
| [Lesson 3.3](../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md) | cost of an accepted picture |
| [Lesson 3.4](../../../../03-batch-media-generation-at-scale/04-run-limits.md) | limits |
| [Spot prices](https://nebius.com/spot-prices) | price of today |
| [GLM-5.3-Flash](https://nebius.com/models/zai-org/GLM-5.3-Flash.md) | price of the judge |
| [Removed models](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) | why the judge changed |
