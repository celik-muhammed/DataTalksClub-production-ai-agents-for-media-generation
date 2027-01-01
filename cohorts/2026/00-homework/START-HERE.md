# Start here: what the homeworks and module 4 found

> **For a new chat or a new reader.** After this page you do not have to search: it says what is done, what was decided and why, which numbers
> are measured, and what the next projects can take. Written by an AI, checked on 1 January 2027. Every number has a link to its
> proof, and [`test_start_here.py`](test_start_here.py) compares the numbers of section 3 with the files.

| Contents | |
|---|---|
| [1. What is true now](#1-what-is-true-now) | [5. Traps that we already paid for](#5-traps-that-we-already-paid-for) |
| [2. What was decided, and why](#2-what-was-decided-and-why) | [6. What each project can take](#6-what-each-project-can-take) |
| [3. Numbers to plan with](#3-numbers-to-plan-with) | [7. The way into a scikit-plots site](#7-the-way-into-a-scikit-plots-site) |
| [4. Code that works](#4-code-that-works) | [8. Rules for every chat](#8-rules-for-every-chat) |

**You want to make or review media yourself?** [CHECKLIST.md](CHECKLIST.md) has the steps to tick, for people and for AIs, and one more list for each homework.

**The one idea behind everything: code owns the facts, a model owns only looks and voice, and a check that can fail stands between
them and the reader.**

```mermaid
flowchart LR
    H1["HW1<br/>fast and cheap pictures,<br/>but none was right"] --> H2["HW2<br/>a tested judge looks,<br/>code decides"]
    H2 --> H3["HW3<br/>200 in Spot Jobs,<br/>nothing paid twice"]
    H3 --> M["Module 4<br/>is the judge right,<br/>go or no-go?"]
    H3 --> P["Our project 07<br/>code draws, AI speaks,<br/>code makes the video"]
    M --> N
    P --> N["The three projects<br/>and scikit-plots sites"]
```

## 1. What is true now

| Part | State | Details |
|---|---|---|
| Homework 1, 2, 3 | ✅ done, and run a second time to verify | [all 17 answers](ANSWERS.md), [hw1](hw1/README.md), [hw2](hw2/README.md), [hw3](hw3/README.md) |
| Module 4, lessons only, with our pictures of homework 3 | ✅ done, result **no-go**: 102 of 200 passed, $0.016383 for each accepted picture. 14 of 52 pictures got different verdicts from the same judge | [hw4](hw4/README.md#what-the-run-showed) |
| Project 07: 200 pictures from real data | ✅ done, $0 | [07](hw3-learn-media/07-factory-project.ipynb) |
| Project 07.1: 200 spoken explanations | ✅ 200 good: 199 by the listener, 1 by a person | [07.1](hw3-learn-media/07.1-audio-generation.ipynb), [result](hw3-learn-media/runs/hw3-voice-course-2-079365462d17/README.md) |
| Project 07.2: 199 videos | ✅ done, $0 | [07.2](hw3-learn-media/07.2-video-generation.ipynb), [table](hw3-learn-media/runs/hw3-videos-tall/films.csv) |
| Module 4 for our 200 recordings | ✅ done, $0, result **go**: all three goals reached, $0.005519 for each accepted recording, and all 206 recordings and 199 videos say in the file that an AI made the voice. Weak: only 1 of 20 labels is by a person alone | [hw4-learn-media](hw4-learn-media/README.md#what-the-run-showed) |
| Notebook 08: one film with its own rules | ✅ done, 26.2 seconds, $0 | [08](hw3-learn-media/08-films-project.ipynb), [its film](hw3-learn-media/runs/hw3-film-9d2f19987979/example.mp4) |
| Optional, needs the private `learn-media`: pictures of one idea, judged | ✅ 1 of 4 accepted | [result](hw2-learn-media/result-svm.json) |

**Folders:** `hw1`, `hw2`, `hw3` and `hw4` hold only what the course asks for. `hw2-learn-media`, `hw3-learn-media` and `hw4-learn-media` hold our own tests, and no homework needs them.
Only `hw2-learn-media` needs the private repository.

**Still open**

- Labels by a person alone. The 10 labels of [module 4](hw4/README.md#what-the-run-showed) and the 20 of [homework 3](hw3/README.md) are an AI's answers that the owner looked at and took
  over. So nobody knows yet how often the judge agrees with an independent person. **Each project needs about 10 labels that a person writes before any AI gives an answer.**
- Later, if wanted: a small visible AI sign in the videos ([why not now](hw3-learn-media/README.md#12-what-it-cannot-do-and-what-is-open)). The mark for programs is done.
- The video of `naive-bayes-3`, the only plot without one. The listener wrote only "2. 2. 2. …", and the owner heard that the recording is right
  ([why](hw3-learn-media/studio/PROJECT.md#the-second-run)). The program must first learn to accept this answer. It costs $0.
- The listening model against a person. The 20 labels are written, 19 of them with the suggestions of an AI. Real own answers are still missing:
  [`labels.csv`](hw3-learn-media/runs/hw3-voice-course-2-079365462d17/labels.csv), with the page `rerun.sh label hw3-learn-media`. So far: its 16 "right" agree with the labels, and its 4 "wrong" were all false alarms.
- The research run with 1,600 recordings, about $2.75 (estimate).
- A short public post, which is optional for the homeworks.

**Where the files are**

| What | Where | In Git? |
|---|---|---|
| Texts and facts of the 200 records | [`hw3-learn-media/studio/records.jsonl`](hw3-learn-media/studio/records.jsonl) | yes |
| The 200 pictures | `out/studio/posters`, `out/studio/plots` | no, [07](hw3-learn-media/07-factory-project.ipynb) draws them again in 1 minute |
| The recordings | the owner's bucket, and `out/studio/<run>/audio` | only some samples |
| The 199 videos with subtitle files | `out/studio/hw3-videos-tall/films` on the owner's computer | one example, and the table |
| Proof of each run | `hw1/runs`, `hw3/runs`, `hw4/runs`, `hw3-learn-media/runs`, `hw4-learn-media/runs` | yes |

## 2. What was decided, and why

Do not open these again without a new reason. "Owner" means that the owner of this repository decided it.

| Decision | Why | By |
|---|---|---|
| Code draws every diagram, no picture model does | None of ten diagrams from words alone was right (an AI's opinion, [pictures](hw1/README.md#look-at-the-pictures)) | owner |
| Real data only, nothing invented, nothing only for decoration | It has to help real learners. An earlier set of painted covers was thrown away | owner |
| Each picture gets a spoken explanation | It uses a GPU for something that helps, and its numbers can be checked | owner |
| Video is the third step after picture and voice, made by code | The same picture and the same voice, so it cannot show another number | owner |
| **No AI scene in the films** | A car on a road explains no machine learning. The judge had also refused [all three tries](hw3-learn-media/runs/hw3-films-small-2-aba2bd904b05/scenes.jpg) | owner |
| A film shows its question and its plot from the first second | The apps say that the first 3 seconds count ([sources](hw3-learn-media/studio/PROJECT.md#films)) | owner |
| Upright 9:16, five named lengths, `medium` is 16 to 34 seconds | Values from the platforms ([table](hw3-learn-media/README.md#five-lengths)) | owner |
| Three steps in three notebooks | Each can run alone, so only 07.1 can cost money | owner |
| The homework itself stays loyal to the course | Notebook 05 has the course's orders, prompts and checklist. Own ideas are in 06, 07 and 08 | owner |
| The judge is `zai-org/GLM-5.3-Flash` | Nebius [removed](https://docs.tokenfactory.nebius.com/model-deprecations-december-2026) the course's `google/gemma-3-27b-it` and names this one as its replacement. It passed [our test](hw2-learn-media/README.md#what-the-real-runs-showed) | test |
| Three looks of the judge for a hard decision | One look changed [4 of 20 verdicts](hw3/README.md#verified-by-a-second-run) for the same files | test |
| The check is never made weaker, the picture is repaired | Cutting off 7% took the pass rate of 25 pictures from 0 to 12 | owner |

## 3. Numbers to plan with

All are measured in our own runs. Costs are time multiplied by the price of that day, the bill can differ.

| What | Number | Proof |
|---|---|---|
| New Endpoint on a spot L40S, until the model answers | 156.65 s + 37.32 s | [answers.json](hw1/runs/20270101T000815Z/answers.json) |
| One Sana picture, 512 x 512, L40S, median | 1.84 s | same file |
| One picture, if one run makes 1000 | $0.000423 | same file |
| Job on a spot H100, from order to start | 208 to 219 s | [hw3](hw3/README.md#what-the-full-run-showed) |
| 200 Sana pictures, 4 Jobs at once, one interrupted, with judge | 19.7 min, $1.5512, 0 drawn twice | [summary.json](hw3/runs/hw3-course-2-7469c71d0c3a/summary.json) |
| 200 recordings with Kokoro, each one heard by Whisper | 18.24 min, $0.7341, 0 made twice. 4 of them were there from a small run before ($0.1841) | [summary.json](hw3-learn-media/runs/hw3-voice-course-b7f38ec2977e/summary.json) |
| 4 new recordings with repaired texts, 196 used again | 4.74 min, $0.18, 0 made twice | [summary.json](hw3-learn-media/runs/hw3-voice-course-2-079365462d17/summary.json) |
| Good recordings | 196 at once, 3 after a repair, 1 open | same file |
| One text, after the models are loaded, median | 0.12 s to speak, 0.44 s to listen | [metadata.csv](hw3-learn-media/runs/hw3-voice-course-b7f38ec2977e/metadata.csv) |
| 199 videos by code, without a GPU | 60 min for the first 197 on the owner's computer, 4.4 min for 9 new or changed ones, $0 | [notebook 07.2](hw3-learn-media/07.2-video-generation.ipynb) |
| Length of a video | 9.9 to 30.7 s | [films.csv](hw3-learn-media/runs/hw3-videos-tall/films.csv) |
| 3 clips of 5 s with Wan2.2-TI2V-5B, spot L40S | 36.86 min, $0.5013 | [summary.json](hw3-learn-media/runs/hw3-films-small-2-aba2bd904b05/summary.json) |
| of this: download and load the model, and then one clip | about 580 s, and 172 s | [PROJECT.md](hw3-learn-media/studio/PROJECT.md#films) |
| Judge on 9 pictures with known answers, newest questions | 44 of 44 | [result-svm.json](hw2-learn-media/result-svm.json) |

**What follows from them**

1. **The start is the price.** Put as much as possible into one Job. With ten pictures the start is 91% of the cost.
2. **More Jobs save time, never money.** Each one pays its own start.
3. **Remove equal orders first.** Same prompt and same seed gave the same file: the course's 200 orders are only 89 different pictures.
4. **Prices change.** Spot prices have no upper limit, only the L40S has a [fixed one](https://nebius.com/preemptible-vms). So look at the price before a run, and
   set a highest price in code.

## 4. Code that works

Everything here has tests that need no GPU and no account. Run them all with one line: `bash cohorts/2026/00-homework/rerun.sh check`. "Any topic" means that the file knows nothing about machine learning.

| You need | Take | Any topic? |
|---|---|---|
| Order Jobs, go on after a stop, hold limits, repair only what is bad | [`run.py`](hw3-learn-media/studio/run.py), [`plan.py`](hw3-learn-media/studio/plan.py) | yes |
| Names made from the content, so nothing is paid twice | [`plan.py`](hw3-learn-media/studio/plan.py), [`store.py`](hw3-learn-media/studio/store.py) | yes |
| Time, cost, events, and "why did the Job end?" | [`ledger.py`](hw3/ledger.py) | yes |
| All rules of a run in one file | [`policy.py`](hw3-learn-media/studio/policy.py), [`policies/`](hw3-learn-media/studio/policies) | yes |
| Write numbers as words, and compare heard numbers with ordered ones | [`speech.py`](hw3-learn-media/studio/speech.py), [`checks.py`](hw3-learn-media/studio/checks.py) | yes, English only |
| Speak and listen in one GPU Job | [`worker.py`](hw3-learn-media/studio/worker.py) | yes |
| Turn picture, recording and text into a film with subtitles | [`film.py`](hw3-learn-media/studio/film.py), [`films.py`](hw3-learn-media/studio/films.py) | the cut follows the layout of our posters |
| Publish a data set with failures, labels and checksums | [`release.py`](hw3-learn-media/studio/release.py) | yes |
| Compare two ways, with an interval over topics | [`study.py`](hw3-learn-media/studio/study.py) | yes |
| Draw posters and plots from real data | [`pictures/`](hw3-learn-media/studio/pictures) | machine learning |
| Test a judge on pictures with known answers, then ask yes or no questions | [`judge_tools.py`](hw2-learn-media/judge_tools.py) | the questions belong to one idea |
| Measure an Endpoint and always delete it | [`gpu_run.py`](hw1/gpu_run.py) | yes |
| Cut off painted signatures, find the live price | [`factory.py`](hw3/factory.py) | yes |
| Let a person label pictures, recordings or videos in the browser, without seeing the opinion of an AI first | [`label.py`](hw4/label.py), [`label.html`](hw4/label.html) | yes |
| Write labels, traces, goals and a go or no-go for a finished run | [`own_run.py`](hw4/own_run.py) with the files of module 4 | pictures and sound, one judge |
| Write "made by AI" into a WAV or MP4 file, without changing sound or picture | [`mark.py`](hw3-learn-media/studio/mark.py) | yes |
| Count several runs that made one product together | [`voice_run.py`](hw4-learn-media/voice_run.py) | our voice runs, as an example |
| Run any notebook again | [`rerun.sh`](rerun.sh), [list](README.md#quick-rerun) | |

The design and its reasons are in [PROJECT.md](hw3-learn-media/studio/PROJECT.md), section 3.

## 5. Traps that we already paid for

| Trap | What to do |
|---|---|
| `COMPLETED` and "file saved" say nothing about quality | Check the content, and make sure that the check can fail |
| An agent praises what it ordered and not what it got | It never grades its own work. A judge sees the file |
| The judge knows only its questions | Ask about every fact, also about things that must **not** be there. In HW2 an extra group of dots passed until a fifth question asked |
| A judge that only returns errors can win a ranking | No answer is never a pass and never a win |
| A speech check that compares the text with itself always passes | A second model listens, and it never sees the text ([why](hw3-learn-media/studio/PROJECT.md#2-why)) |
| Picture models count badly and paint signatures | Ask for one thing, never "three houses". Look into the corners |
| A car in a generated scene has letters on its number plate | No things with writing in a scene |
| A Spot machine can go away at any time | Read `state_details.code` ([list](https://docs.nebius.com/serverless/lifecycle)). `Preempted`: order the rest once more. `ContainerFailed`: our own mistake, do not order again |
| A clock that a person starts is wrong | Code takes all times. Our old startup time was seven times too low |
| The price list on the web has no L40S and may refuse programs | [`factory.spot_price`](hw3/factory.py) has the way around it |
| Nebius takes at most 64 KiB in one file with an order | Put long lists into the bucket |
| `nebius ai job get-by-name` is [supported only until 1 February 2027](https://docs.nebius.com/cli/release-notes) | Use `nebius ai job list --filter 'metadata.name = "<name>"'`. The course's [`batch_jobs.py`](../../../03-batch-media-generation-at-scale/code/batch_jobs.py) still has the old command, but only for one rare case: a run stopped after the order and before its ID was saved. After that day such a run stops with an error, and nothing is ordered twice. Then look for the Job in the console. Normal runs do not use it. It is the course's file, so we did not change it |
| The notebooks read `02-multi-agent-media-workflows/code/.env`, not the `.env` of the main folder | Write `BUCKET` into both. [`mediactl doctor`](../../../.devcontainer/README.md#quick-start) compares them |
| The same notebook changes in two places | Pull before a run. [`rerun.sh`](rerun.sh) does it |
| Same prompt, other GPU or version | We saw identical files only on the same kind of machine |

## 6. What each project can take

Each project keeps its own question, its own design file and its own repository. **Its design file wins over this page.** This table only says
what the homeworks already answered, so that nobody builds it twice.

| | learn-media | learn-media-study | ml-answer-factory |
|---|---|---|---|
| Its job | checked media for the lessons of a real site | does an exact plot help the picture model? | questions of beginners, answered with a card |
| **Already answered here** | voice with a second listener, 200 for $0.73. Films by code for $0 | how to test a judge, blind labels, interval over topics | how to run 200 orders in Spot Jobs and prove that nothing was made twice |
| **Can take** | `speech.py`, `checks.py`, `worker.py`, `film.py`, `films.py` | `judge_tools.py`, `study.py`, `release.py` | the ideas of `run.py`, `ledger.py` and `policy.py`. It builds its own code from the course |
| **Has to change** | an opening scene by AI is in its plan. Here the owner threw it out, so ask before building it | questions about every fact, and three looks for each picture | ask for scenes with one thing and no numbers |
| **Must not copy** | our 200 records as "its" result. They are our own project here | our verdicts as labels. A person has to label first, without seeing them | our records, or the two look like the same work |
| **Still unknown** | does a reader understand the lesson better? | the answer of the study | does the same figure stay the same over 100 pictures? |

**Against the course's criteria:** project 07 alone is no complete Standard project, because it has no agent and no pictures from a
GPU. The check is in [PROJECT.md, section 11](hw3-learn-media/studio/PROJECT.md#11-does-it-fit-the-courses-criteria).

**Dates:** the attempts close on 11 January, 18 January and 1 February 2027, each at 23:00 UTC ([cohort.yaml](../cohort.yaml), the
same as on the course platform on 30 December). The course's [capstone page](../projects/capstone.md) still names earlier days: 7, 15 and 29 January. Look at the
platform before you plan.

## 7. The way into a scikit-plots site

For a review of the Sphinx extension
[`_sphinx_ai_learn`](https://github.com/scikit-plots/scikit-plots/tree/main/scikitplot/_externals/_sphinx_ext/_sphinx_ai_learn) together with these results.
Read on 1 January 2027, version [`a59d655`](https://github.com/scikit-plots/scikit-plots/tree/a59d655/scikitplot/_externals/_sphinx_ext/_sphinx_ai_learn). Nothing of this was
tried with our files yet.

| Our file | Kind of record there | Fits? |
|---|---|---|
| picture, PNG | `whiteboard`, needs a text for people who cannot see it (`alt`) | yes. Our spoken text can be this text |
| recording, WAV | `audio` | WAV is allowed, but it is large. MP3, M4A, OGG and FLAC are allowed too |
| film, MP4 | `video` | yes, as a file or as a YouTube ID |
| subtitles, VTT | | **there is no field for it.** In our films the subtitles are also in the picture |
| receipt: model, price, verdict | `made_with` holds the name of the model | only the name. Price and verdict have no field |

- **A record never holds the file.** It names a path with a fingerprint, and the setting `ai_learn_media_store` says where the files are. This
  fits to our names, which are made from the content too.
- **The build calls no model.** So media are made before, here or in learn-media, and come into the site as a pull request.
- **Questions for the review:** does a reader of a phone page see an upright film well? Should a record say "checked by a listener"? Is a field
  for subtitles worth it, for people who cannot hear?

## 8. Rules for every chat

- **The owner starts every paid run.** A chat prepares one command and says what it costs at most.
- **The owner merges.** A chat pushes to its own branch. To `homework` only if the owner asked, and never while a run of the owner is going.
- **No keys, no `.env`, no private data.** This repository is public. Some of our projects are not, so none of their code comes here.
- **Say what you measured, what you guess, and what is an AI's opinion.** An AI has looked at the pictures, and it has heard nothing.
- **Small steps.** Show the result, wait for the yes, then go on.
- **Plain words.** Short sentences, and a picture where it helps.
- **Every command also goes into a README,** as one block to copy.
- **Did something here become wrong?** The files win. Repair this page in the same change.
