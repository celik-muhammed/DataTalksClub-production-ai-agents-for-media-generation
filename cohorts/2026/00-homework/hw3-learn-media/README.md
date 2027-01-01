# Homework 3, optional part: our own project (my notes)

> **No homework needs this folder.** The homework is notebook 05 in [`hw3`](../hw3/README.md), and its answers are in [ANSWERS.md](../ANSWERS.md).
> Here are our own tests with the same tools: an extra sample, and pictures, voices and videos about machine learning that
> `learn-media` can use later. Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

## Contents

- [TL;DR](#tldr)
- [The files](#the-files)
- [What the sample showed (notebook 06)](#what-the-sample-showed-notebook-06)
- [Our own project, notebook 07](#our-own-project-notebook-07)
- [The films, notebook 08](#the-films-notebook-08)
- [Troubleshooting](#troubleshooting)
- [Still open](#still-open)

## TL;DR

- **Our own project** ([07, 07.1, 07.2](#our-own-project-notebook-07)): 200 pictures from real data, 199 good recordings, 199 videos.
  The run with all 200 cost $0.73, the small one before it $0.18, the repair of four texts $0.18, and pictures and videos $0.
- **The extra sample** ([06](#what-the-sample-showed-notebook-06)): our own study cards were stopped by our quality limit after 10 pictures, for $0.34.
- **All design, proofs and sources** of 07 and 08 are in [`PROJECT.md`](studio/PROJECT.md).

> [!NOTE]
> **The name.** The folder is called `hw3-learn-media`, because its results are meant for the project `learn-media`. It needs **no** file from that private
> repository, so everybody can run it. Only [`hw2-learn-media`](../hw2-learn-media/README.md) needs the private engine.

## The files

| File | What it does | GPU | State |
|---|---|---|---|
| [`06-factory-sample-project.ipynb`](06-factory-sample-project.ipynb) | an extra sample: 200 study cards of our own | paid with `HW3_REAL=yes` | ✅ stopped by the quality limit after 10 pictures |
| [`07-factory-project.ipynb`](07-factory-project.ipynb) | **our own project**, step 1: 200 true pictures | free | ✅ all 200 |
| [`07.1-audio-generation.ipynb`](07.1-audio-generation.ipynb) | step 2: a spoken explanation for each picture | paid with `HW3_REAL=yes` | ✅ all 200 recordings, 199 good, $0.73 and $0.18 for a repair |
| [`07.2-video-generation.ipynb`](07.2-video-generation.ipynb) | step 3: a video from picture and voice | free | ✅ [199 videos](runs/hw3-videos-tall/films.csv), about 60 minutes on our computer, $0 |
| [`08-films-project.ipynb`](08-films-project.ipynb) | one film with its own rules, an AI scene is an option | free, AI scene paid with `HW3_REAL=yes` | ✅ [one film](runs/hw3-film-9d2f19987979/example.mp4), 26.2 seconds, $0. AI scene: an experiment that is over |
| [`studio/`](studio/PROJECT.md) | the code of 07, 07.1, 07.2 and 08: pictures, texts, voice, checks, data set, videos | | tests in [`studio/tests`](studio/tests) |
| [`runs/`](runs) | the proof of each run | | |

**Shared with the homework,** so there is only one copy, in `hw3`: [`factory.py`](../hw3/factory.py) (steps, limits, judge), [`ledger.py`](../hw3/ledger.py)
(time and cost) and [`orders.py`](../hw3/orders.py) (the orders). A change there has to work for both folders: `rerun.sh check` tests both.

## What the sample showed (notebook 06)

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

### Run the sample

It works the same way. The first command shows the finished run of 10 pictures again. The second one orders a new run:

```bash
# free check
uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/06-factory-sample-project.ipynb
# real run, a new one
HW3_RUN=hw3-covers-2 HW3_REAL=yes uv run --extra notebooks python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/06-factory-sample-project.ipynb
```

## Our own project, notebook 07

Three steps, one notebook for each. Every step can run alone and reads the finished work of the step before. So you never start from
zero, and nothing is paid twice.

| Step | What it makes | Cost |
|---|---|---|
| [07](07-factory-project.ipynb) | 200 true pictures from real data: 50 posters and 150 plots | free, about 1 minute |
| [07.1](07.1-audio-generation.ipynb) | a spoken explanation for each picture, every number checked | **paid**, only with `HW3_REAL=yes`: $0.73 for all 200 |
| [07.2](07.2-video-generation.ipynb) | a video from picture and voice, with subtitles | free |

Everything about it, with the proof of each claim, is in [`PROJECT.md`](studio/PROJECT.md).

![All 50 posters](studio/sheets/all-posters.jpg)

### Copy and run

The short way, one line for each step, with the [helper](../README.md#quick-rerun):

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1
```

```bash
HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2
```

The long way, without the helper. Each block is complete: it gets the newest files, runs the notebook, and saves the result on GitHub. Copy the whole block into a
terminal, from any folder of this repository. You can run it again at any time, finished work is kept. `nothing to commit` at the end
is fine: then nothing has changed.

**07, the pictures.** Free, no account needed:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/07-factory-project.ipynb
git add cohorts/2026/00-homework/hw3-learn-media
git commit -m "HW3: our own project, pictures"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.1, the audio, a free check.** It counts what is missing, shows an estimate, and shows the finished run again:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/07.1-audio-generation.ipynb
git add cohorts/2026/00-homework/hw3-learn-media
git commit -m "HW3: our own project, audio check"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.1, the audio, for real.** All 200 recordings are in the bucket, also the
[four repaired ones](studio/PROJECT.md#the-second-run). So this orders nothing now and only shows the run. In an
empty bucket all 200 cost about $0.75 to $1.02 (estimate). `HW3_POLICY=small` before `HW3_REAL=yes` orders only 5, about $0.28:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
HW3_REAL=yes uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/07.1-audio-generation.ipynb
nebius ai job list
git add cohorts/2026/00-homework/hw3-learn-media
git commit -m "HW3: our own project, audio"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.2, one video.** Free, it cannot order anything. It reads the recording from the bucket, so you must be logged in:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/07.2-video-generation.ipynb
git add cohorts/2026/00-homework/hw3-learn-media
git commit -m "HW3: our own project, one video"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

**07.2, all videos.** One for every good recording, 199. All of them take about 60 minutes the first time. Finished videos are not made again. For a few write their names, for example
`HW3_VIDEOS=k-means-1,hierarchical-clustering`:

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
HW3_VIDEOS=all uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/07.2-video-generation.ipynb
git add cohorts/2026/00-homework/hw3-learn-media
git commit -m "HW3: our own project, all videos"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

## The films, notebook 08

One film with its own rules. The recommended settings are in [`film.toml`](studio/policies/film.toml): upright, `medium` length, no
AI scene, no cost. Use it if a film must have a fixed length, or if you want to try an AI scene at the start. For many videos at
once use 07.2.

```bash
cd "$(git rev-parse --show-toplevel)"
git pull --no-rebase --no-edit origin homework
uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/08-films-project.ipynb
git add cohorts/2026/00-homework/hw3-learn-media
git commit -m "HW3: a film from true plots"
git pull --no-rebase --no-edit origin homework
git push origin homework
```

### Five lengths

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

### The AI scene, an experiment that is over

Two paid tries on 1 January 2027, about $1.03 together. The video model works on a Spot Job, but a car on a road explains no machine
learning. So the film starts with the true plot now, and the scene is only an option (`HW3_POLICY=films-small`).

| Try | What happened |
|---|---|
| [First](runs/hw3-films-small-bf210a595fac/summary.json), $0.53 | The Job loaded 34 GB in about 14 minutes. Then [Nebius took the machine away](https://docs.nebius.com/compute/virtual-machines/preemptible): that is the risk of the low price. The limit of $0.50 was too small for two starts. Now it is $0.75. |
| [Second](runs/hw3-films-small-2-aba2bd904b05/summary.json), $0.50 | Three scenes, 172 seconds of GPU time for each one, 36.9 minutes in all. The judge refused [all three](runs/hw3-films-small-2-aba2bd904b05/scenes.jpg), mostly because of letters on the number plates. |

What we measured is in [PROJECT.md](studio/PROJECT.md#films). A person may still take a refused scene. This orders nothing:

```bash
HW3_POLICY=films-small HW3_CHOOSE=explain-a-model=2 HW3_RUN=hw3-films-small-2 HW3_REAL=yes uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/08-films-project.ipynb
```

## Troubleshooting

The login, limits, prices and what to do after an error are the same as in the homework: [troubleshooting of homework 3](../hw3/README.md#troubleshooting).
These messages belong to our own notebooks:

| What you see | Why | What to do |
|---|---|---|
| `has other rules or texts. Choose a new run name.` | The policy or the texts changed after this run began. | Put `HW3_RUN=<new name>` before the command. Recordings that are still right are used again. |
| `No good recording for: ...` in notebook 07.2 or 08 | The voice of this picture is missing or not good. | Run [notebook 07.1](#our-own-project-notebook-07) first, or choose another picture. |
| `The program ffmpeg is missing` in notebook 07.2 or 08 | The package for videos is not in the command. | Use the whole command from [above](#our-own-project-notebook-07), with `imageio-ffmpeg`. |
| a video has no sound in VS Code | VS Code [plays no AAC sound](https://code.visualstudio.com/api/extension-guides/webview), and this is the usual sound of MP4 files. The video is fine. | Open it in your browser or your video player. The examples in `runs/` have MP3 sound, so they also play in VS Code. |
| `No film for ...: 9 sentences, but only 7 pauses` | The voice made no clear stop between two sentences, so the subtitles cannot follow. | Nothing. The other videos are made. |
| `Nebius took the machine away` | A Spot machine is cheap, because Nebius may take it back at any time. | Nothing. One new Job is ordered by itself, within the limits. If it happens again, run the command later with a new `HW3_RUN`. |
| `stopped, because a program failed` | The program in the Job ended by a mistake. No second Job is ordered, because it would fail too. | Read the end of its log in section 3 of the notebook, and send it to us. After the repair use a new `HW3_RUN`. |

## Still open

- [x] `07-factory-project.ipynb`, our own project for machine learning, is built.
- [x] Its free check and the small real run.
- [x] The run with all 200: 197 good, 3 need a person ([result](studio/PROJECT.md#7-what-it-can-prove)).
- [x] `08-films-project.ipynb` with the recommended settings: [one film of 26.2 seconds](runs/hw3-film-9d2f19987979/example.mp4), $0.
- [x] Notebook 07 in three steps: pictures, audio, video.
- [x] 07.2 with the real bucket: 199 videos, one for every good recording.
- [x] Two sentences that were not exact are repaired in the pictures and texts, and the check knows `½` and words that sound the same.
- [x] Their recordings: one Job for four texts, $0.18 ([the second run](studio/PROJECT.md#the-second-run)). Then the changed videos again, $0.
- [ ] A person listens to `naive-bayes-3`, the only plot without a video. The listener wrote only "2. 2. 2. …".
- [ ] A person listens to the 20 recordings in `labels.csv`.
