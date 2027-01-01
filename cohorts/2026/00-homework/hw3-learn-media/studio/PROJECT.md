# Spoken numbers from real data plots

> A small factory: code draws 200 true pictures about machine learning, an AI voice explains each one, and a second model
> listens if every number is right. Then code makes videos from both. Our own project next to [homework 3](../../hw3/README.md).

> **Read the [README](../README.md) first.** It explains images, audio and video in short. This page goes deeper: tests, results, research question, data.

## TL;DR

**Status on 1 January 2027:** all 200 recordings are made, in 18.2 minutes and for $0.73, and four of them again with better texts for $0.18. 199 are good
and have a video, 1 needs the ear of a person ([section 7](#7-what-it-can-prove)). The research run has not happened yet. Every place that waits for a
run says so.

## Contents

| | |
|---|---|
| [1. What and for whom](#1-what-and-for-whom) | [7. What it can prove](#7-what-it-can-prove) |
| [2. Why](#2-why) | [8. The research question](#8-the-research-question) |
| [3. How it works](#3-how-it-works) | [9. Where the data come from](#9-where-the-data-come-from) |
| [4. Guide: from one text to thousands](#4-guide-from-one-text-to-thousands) | [10. What it cannot do](#10-what-it-cannot-do) |
| [5. Make it your own](#5-make-it-your-own) | [11. Does it fit the course's criteria?](#11-does-it-fit-the-courses-criteria) |
| [6. Look inside](#look-inside) | [12. The films](#films), [13. Sources](#13-sources) |

![All 50 posters](sheets/all-posters.jpg)

## 1. What and for whom

| For whom | What they get |
|---|---|
| Learners of machine learning | 50 posters and 150 plots. Each one answers a real question with real data. |
| People who cannot see the picture well | A spoken explanation with the same numbers. |
| Students who need data for a final-year or research project | A data set: text, sound, what was heard, every number marked right or wrong, and all failures. |

## 2. Why

**An AI voice can read a number wrong, and nobody notices.** A wrong word sounds wrong. A wrong number sounds fine.

**A check is only worth something if it can fail.** We looked at the speech check of the course's example engine. If it gets
no transcript, it takes the ordered text as the transcript ([`worker/checks.py`](../../../../../examples/mediafactory/src/mediafactory/worker/checks.py)).
Then it compares the text with itself and always passes. Here a second model listens, and it never sees the text.

## 3. How it works

```mermaid
flowchart TD
    A["1. Ask<br/>a real question"] --> B["2. Draw<br/>code calculates the numbers"]
    B --> C["3. Tell<br/>the text uses the same numbers"]
    C --> D["4. Order<br/>only what is missing"]
    D --> E["5. Speak and listen<br/>in the same GPU Job"]
    E --> F{"6. Check<br/>sound, numbers, words"}
    F -- good --> H["7. Hand over<br/>a data set with all failures"]
    F -- "not good" --> G["Repair<br/>in another way, never the same again"]
    G --> D
    G -- "still not good" --> H
```

| Step | File | Why it is like this |
|---|---|---|
| Ask, draw | [`pictures/`](pictures), [`draw.py`](draw.py) | No picture model draws a true diagram: in [homework 1](../../hw1/README.md) none of ten was right (an AI's opinion). So code draws. |
| Tell | [`records.py`](records.py), [`speech.py`](speech.py) | No number is typed by hand, so picture and voice cannot disagree. |
| Rules | [`policy.py`](policy.py), [`policies/`](policies) | All decisions are in one file. A wrong rule stops before any cost. |
| Order | [`plan.py`](plan.py), [`run.py`](run.py) | The name of a recording is made from its content. Same content, same name, paid once. |
| Speak, listen | [`worker.py`](worker.py) | In [homework 3](../../hw3/05-factory-course.ipynb) it took about 392 s from the order of a Job to its first picture. We guess 1.5 s for one text. So both models share one start. |
| Check | [`checks.py`](checks.py) | First simple rules, then the numbers. "Nobody listened" is never a pass. |
| Repair | [`plan.py`](plan.py) | All other ways go into one Job. For fewer than 5 failures a person is cheaper than one more start. |
| Hand over | [`release.py`](release.py), [`study.py`](study.py) | The failures stay in, or nobody could say how often a voice is wrong. |
| Time and money | [`hw3/ledger.py`](../../hw3/ledger.py) | The same code as in the homework. |

## 4. Guide: from one text to thousands

All commands start in the folder `cohorts/2026/00-homework/hw3-learn-media`. Set this first, it makes the lines shorter:

```bash
alias studio='uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m studio'
```

| You want | Command | Estimate |
|---|---|---|
| the pictures and texts | `studio draw` | 1 minute, free |
| to know what a run orders | `studio plan --policy course` | free |
| to check your account | `studio run --policy small --name first-look` | free |
| **5 recordings**, to try it | `studio run --policy small --name first-look --real` | $0.28 |
| **200 recordings**, with a planned interruption | `studio run --policy course --name hw3-voice-course --real` | $0.75, or $1.02 with repairs |
| **1,600 recordings**, the experiment | `studio run --policy research --name hw3-voice-research --real` | $2.75 |
| videos from the good recordings | [notebook 07.2](../07.2-video-generation.ipynb) | free, about 60 minutes for 199 |
| the answer of a data set | `studio answer ../../../../out/studio/<run>` | free |

The estimates use $2.50 for one GPU hour, our price of 1 January 2027. Each policy has its own limit for cost and time, and the
run stops there. Three notebooks do the same steps and show the results:
[07 pictures](../07-factory-project.ipynb), [07.1 audio](../07.1-audio-generation.ipynb) and [07.2 video](../07.2-video-generation.ipynb). Only 07.1 can order a GPU.

The storage and the login are set up as in the [main guide](../../README.md#part-0--one-time-setup). No key is in this repository.

**What happens if something goes wrong**

| Case | What the program does |
|---|---|
| The notebook crashes, or you press Ctrl+C | It cancels the open Jobs. The same command goes on, and makes nothing twice. |
| Nebius takes the GPU back | Only the missing texts are ordered again, once. |
| The first recordings are bad | The run stops after 10, before the rest is ordered. |
| One text breaks the voice | It is skipped and named. Three in a row stop the Job. |
| The price is too high | Nothing starts. |
| Your computer goes off | Each Job ends by itself after the minutes of the policy. |
| More texts than one file may hold | Nebius sends at most 64 KiB in one file, 200 texts are more. So the Job gets a small ticket, and the texts lie in the bucket. |

## 5. Make it your own

- **Other rules:** copy a file of [`policies/`](policies), change it, and use `--policy my.toml`.
- **Other texts, about anything:** write a file with one line for each text, as in [`records.jsonl`](records.jsonl), and use
  `--records my.jsonl`. One text is enough. Nothing in the run knows about machine learning.
- **Another poster:** add a `Topic` or a `Comparison` to a file in [`pictures/`](pictures). You give the real data, one question and
  the plots. The layout is done for you, and a text that does not fit is an error.
- **Another voice:** the names are in the [list of Kokoro](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md). American and
  British English work.

**How diverse are the 200 records?** 50 topics, 40 different questions and 10 fields of life:

| Field | Records | Field | Records |
|---|---:|---|---:|
| medicine | 56 | photos | 6 |
| handwriting | 39 | economy | 5 |
| cars | 34 | places | 5 |
| weather | 25 | farming | 5 |
| food | 21 | sport | 4 |

Count them yourself: `records.diversity` in section 2 of [notebook 07](../07-factory-project.ipynb). A small run does not take the first records. `choose` takes
the ones that are as different as possible.

<a id="look-inside"></a>
## 6. Look inside

Every run saves `summary.json`, `evidence.json`, `events.jsonl` (one line for each step) and `policy.json`. To see every step of every
text in MLflow, start it as in [lesson 4.3](../../../../../04-evaluation-observability-production/03-tracing-mlflow.md), then:

```bash
uv run --extra tracing python -m studio trace runs/<run>
```

Each text is one trace: its voice step, its listening step, the time, the cost and the verdict with its reasons. The start of the
Jobs is one more trace, so the costs add up.

## 7. What it can prove

Each claim has a test or a file. Run all tests, they are free and need no account:

```bash
uv run --extra notebooks --with pytest --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" python -m pytest -q studio ../hw3/test_factory.py
```

| Claim | Proof |
|---|---|
| A crash at any moment makes nothing twice | `test_a_crash_at_any_moment_goes_on_and_makes_nothing_twice`: ten different moments |
| A lost GPU costs only the missing texts | `test_a_lost_gpu_costs_only_the_missing_texts` |
| A second run pays only for new texts | `test_another_run_pays_only_for_new_texts`, `test_nothing_to_do_costs_nothing` |
| It works for 1 text and for 600 | `test_one_single_text`, `test_a_large_run_shares_the_work` |
| A limit really cancels the Jobs | `test_a_limit_cancels_the_jobs` |
| A wrong number is found | `test_compare_names_each_wrong_number`, `test_each_fault_is_found_and_named` |
| "91%" and "ninety-one percent" count as the same | `test_all_ways_to_write_a_number_are_equal` |
| "January 18" and "January eighteenth" count as the same, in all 200 texts | `test_what_a_listener_writes_is_the_same_number`, `test_all_200_texts_survive_the_way_a_listener_writes` |
| Nobody listened, so nothing passes | `test_without_a_listener_nothing_passes` |
| The data set is complete and unchanged | `test_the_data_set_is_complete_and_keeps_the_failures`, and `sha256sum -c checksums.txt` in the folder |
| Each recording and each video says that an AI made its voice, and its sound and picture stay the same | `test_mark.py`, and the column `ai_mark` of `metadata.csv` and `films.csv` |
| The study finds an effect that is there, and none where none is | `test_the_study_finds_an_effect_that_is_there`, `test_the_study_finds_nothing_where_nothing_is` |
| The numbers in the data descriptions are true | `test_the_typed_numbers_are_the_numbers_of_the_data` |
| Numbers of 16 posters are right | `test_second_calculation.py` loads the data and calculates them again, without the code that draws |
| Every named page of scikit-learn exists in version 1.10 | `test_every_page_is_an_example_of_scikit_learn` |
| The homework's factory still does the same | `test_factory.py`, after its time and cost part moved to `ledger.py` |

**What the tests do not prove:** the cloud and both models are imitated in them. Only a real run shows how well Kokoro speaks and how
well Whisper listens.

<a id="two-sentences-that-are-not-exact"></a>
### Two sentences that were not exact

Found on 1 January 2027, when the numbers were calculated a second time. Both numbers are right for what the code does, but the sentence left
something out. Picture, text, recording and video are repaired.

| Poster | Before | Now | What was missing |
|---|---|---|---|
| `time-series` | "Link between a day and the next: 0.67" | "Link to the next day, without season: 0.67" | With the season the link is 0.92 |
| `k-means` | "Colors in the photo: 34,503" | "Colors in the photo at half size: 34,503" | In full size the photo has 96,615 colors |

### The second run

It is called `hw3-voice-course-2`. It used 196 recordings that were there and ordered **only four new ones**, in one Job:

| Recording | Why it is new |
|---|---|
| `time-series`, `k-means` | The new sentences above |
| `naive-bayes-3` | "Clue 2: color" was heard as "Clutu, color" three times. Now it is "Second clue: color", which is also easier for a person |
| `naive-bayes-2` | "First clue: flavanoids", so that both titles fit together |

`overfitting` and `logistic-regression` need **no** new recording. The check was wrong, not the sound, and it learned two rules. They were written down
before the second run, in `by_sound` of [`checks.py`](checks.py):

- **Words that sound the same are no mistake** at the same place of the text: two, too, to; one, won; four, for; eight, ate. "Too simple" and
  "Two simple" are the same sound, so no listener can tell them apart.
- **The sign `½` is "one half"**, and the same for a quarter and three quarters.

With these rules 7 of the 214 old tries change from `RETRY` to `PASS`, and none changes the other way. The files of the first run stay as they were
measured. An imitated second run with everything that the listener really wrote in the first one orders exactly four texts
(`test_the_real_run_again_orders_only_the_four_new_texts`).

**Its result** (1 January 2027, [all files](../runs/hw3-voice-course-2-079365462d17)):

| | Estimate | Real |
|---|---|---|
| New recordings | 4 | 4, and 196 used again |
| Time | 6.6 minutes | 4.7 minutes |
| Cost | $0.28 | $0.18 |
| Good, of all 200 | | 199: 196 at once, 3 after a repair |

`time-series`, `k-means` and `naive-bayes-2` are good at once. For `naive-bayes-3` the listener wrote only numbers in a row
("2. 2. 2. 2. 3. 4. …") and nothing of the text. The sound lasts 13.3 seconds and is as loud as `naive-bayes-2`, which has nearly the same text, so
it is probably a mistake of the listener. The owner listened on 1 January 2027: every number is right and the words are
clear. The answer stands in [`labels.csv`](../runs/hw3-voice-course-2-079365462d17/labels.csv). It was not blind, because text and problem were known.
The measured result stays 199, because the program did not hear the last one.

**The first real run** (`small`, 1 January 2027, [all files](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/aa4a4d3/cohorts/2026/00-homework/hw3-learn-media/runs/hw3-voice-small-a0456ee3834e), in the history of Git):

| | Estimate | Real |
|---|---|---|
| Recordings | 5 | 5, all good at once, and all 42 numbers were heard right |
| Time | 6.7 minutes | 4.8 minutes, and 3.6 of them passed before the Job started |
| Cost | $0.28 | $0.18 |
| One text, after the first one | 1.5 seconds | about 0.2 seconds to speak and 1 second to listen |

Five texts are too few to say how often the voice is wrong. They prove that the whole way works with the real models. The run
also drew all pictures on another computer, and every number in `records.jsonl` stayed the same.

**The run with all 200** (`course`, 1 January 2027, [all files](../runs/hw3-voice-course-b7f38ec2977e)):

| | Estimate | Real |
|---|---|---|
| Recordings | 200 | 200: 193 good at once, 4 after a repair, 3 need a person |
| Numbers heard right | | 916 of 918 |
| Time | 18.1 minutes | 18.2 minutes |
| Cost | $0.75, or $1.02 with repairs | $0.73 with repairs, $0.0037 for each good recording |
| Made twice | 0 | 0. The first Job was cancelled after 20 recordings, and 4 more were there from the small run |

**The seven recordings that failed at first:** in all seven the text that the listener wrote sounds like the text that was ordered.

| Picture | Ordered | The listener wrote | Now |
|---|---|---|---|
| `hierarchical-clustering-3` | one is perfect | won is perfect | good at the 2nd try |
| `gaussian-mixture` | one is perfect | when is perfect | good at the 2nd try |
| `feature-selection-2` | all thirty: ninety-eight percent | all 30 98% | good at the 2nd try |
| `confusion-matrix-2` | answer eight, seventy-five percent | answer? 875 percent | good at the 2nd try |
| `naive-bayes-3` | Clue two | Clutu | needs a person |
| `overfitting` | Too simple, Too flexible | Two simple, Two flexible | needs a person |
| `logistic-regression` | a chance of one half | a chance of ½ | needs a person. The check did not know the sign `½` |

The table shows the first run as it was measured. The check has learned the last two since then, see [the second run](#the-second-run).

## 8. The research question

**Does it help to write a number as words before an AI voice reads it?**

| | |
|---|---|
| Hypothesis | If the voice gets "ninety-one percent" and not "91%", fewer numbers are lost. |
| What we would do with the answer | If words help, every text is written as words first. If not, this step is removed. |
| Baseline and change | The same 200 texts, once with figures and once with words. Nothing else is different. |
| Sample | Four voices: American and British, female and male. 200 x 2 x 4 = 1,600 recordings. |
| Main measure, chosen before the run | The share of numbers that the listener did not hear, for all numbers together |
| Interval | 95%, by drawing the 50 topics again 10,000 times. Numbers of one topic are alike, so single numbers would give a false certainty. |
| Rule for the answer | "Words help" only if the whole interval is above zero. |
| Other measures | each kind of number, each voice, seconds for each text, cost |
| No repairs | A repaired mistake would be missing in the result. |

**The listener can be wrong too.** So the data set has `labels.csv`: 60 recordings, drawn by chance, half of them from the failed ones.
A person listens and writes `yes` or `no`, without seeing the verdict. `studio answer` then says how often the listener was right, and
corrects the share of mistakes. The column `sounds` shows which sounds the voice was asked to say. So you can see whether the text was
read wrong or spoken wrong.

**Result:** waits for the run.

## 9. Where the data come from

Nothing is simulated. All data come with two packages, so nothing is downloaded while drawing.

| Data | Package | First source | Licence, as the source says it |
|---|---|---|---|
| 569 breast tumors | scikit-learn | W. H. Wolberg, W. N. Street, O. L. Mangasarian, UCI | see [UCI](https://archive.ics.uci.edu) |
| 442 patients with diabetes | scikit-learn | Efron, Hastie, Johnstone, Tibshirani: Least Angle Regression, 2004 | not named |
| 178 wines | scikit-learn | UCI, wine data | see [UCI](https://archive.ics.uci.edu) |
| 1797 digits, 13 people | scikit-learn | E. Alpaydin, UCI, the test part | see [UCI](https://archive.ics.uci.edu) |
| 20 men in a fitness club | scikit-learn | Linnerud, in Tenenhaus: La régression PLS, 1998 | not named |
| two photos | scikit-learn | danielbuechele and vultilion, Flickr | CC BY 2.0 |
| 406 cars | vega_datasets | Donoho and Ramos, StatLib, 1982 | not named, "for educational and scientific purposes" |
| 1461 days in Seattle | vega_datasets | NOAA | public domain (United States) |
| jobs in 15 industries | vega_datasets | U.S. Bureau of Labor Statistics | public domain (United States) |
| 3069 airports | vega_datasets | Federal Aviation Administration | open |
| 120 harvests of barley | vega_datasets | Immer, Hayes, Powers, 1934 | not named |
| 560 prices of 5 stocks | vega_datasets | not named | not named |

The licences of the second package are from its [list of sources](https://vega.github.io/vega-datasets/datapackage.html). It asks every user to
check them for their own use. "Not named" means: fine to learn from, but ask before you sell something with it.

Each picture and each line of the data set names its data and the official example of scikit-learn for the method.

## 10. What it cannot do

- **One speech model, and only English.**
- **The fields are not equal in size.** Medicine has 56 records and sport has 4. Look at fields only with care.
- **No text data.** All records come from tables and pictures.
- **A `RETRY` is the mistake of voice and listener together.** Only a person can say who did it.
- **The cost is an estimate:** time of all Jobs times the spot price at the start. The bill can differ.
- **It is no medical advice.** The tumors and patients are old teaching data.

## 11. Does it fit the course's criteria?

The [Standard criteria](../../../review_criteria/mediagen-capstone.yaml) and the [Research criteria](../../../projects/capstone.md#research-evaluation-criteria):

| Standard, 0 to 2 points each | Here |
|---|---|
| Problem | yes, section 1 |
| System, 100 image **and** audio records | only audio comes from a GPU |
| Agent with two tools | no, the steps are fixed on purpose |
| Image | no, code draws the pictures |
| Video | made by code from picture and voice, [section 12](#films). An AI scene was tried and is only an option |
| Audio | yes, 200 recordings, [section 7](#7-what-it-can-prove) |
| Cost for each recording | yes: `targets`, and each step in `events.jsonl` |
| Reliability | yes, section 7. In the real run a Job was cancelled after 20 recordings, and nothing was made twice. |
| Observability | yes, section 6 |
| Reproducibility | yes: inputs, rules, and the exact versions of both models are saved. The Python packages have ranges, not fixed versions. |
| Sharing | your post |

So this is **no complete Standard project**. Our project `learn-media` adds the agent and the images, and can use these 200
records, the recordings and the films.

| Research, 24 points | Here |
|---|---|
| Question and hypothesis, baseline and comparison | yes, section 8 |
| Executed experiment, measurements, on Nebius | after the run with `research` |
| Reproducibility and conclusions | the code is ready, the conclusions wait for the run |
| Sharing | your post |

**It fits the Research track much better.** It already has the question, the comparison, and the rule for the answer.

<a id="films"></a>
## 12. The films

[Notebook 07.2](../07.2-video-generation.ipynb) makes a video from any picture with a good recording, or from all of them. It has no GPU
price and no Job, so it cannot order anything. [Notebook 08](../08-films-project.ipynb) makes single films with rules for the length,
and can put an AI scene at the start.

```mermaid
flowchart LR
    P["True picture<br/>of notebook 07"] --> C["Camera follows the voice"] --> F["Film"]
    V["Good recording<br/>of notebook 07.1"] --> C
    S["Option in 08: a sentence<br/>about a scene"] -.-> W["Wan makes 5 seconds<br/>on a Spot Job"] -.-> J{"Good?"}
    J -. yes .-> F
    J -. no .-> R["Two other tries<br/>in one Job"] -.-> J
```

| Decision | Why |
|---|---|
| Upright, 1080 x 1920 | [YouTube](https://support.google.com/google-ads/answer/16041697?hl=en-AU) and [Meta](https://www.facebook.com/business/ads-guide/update/image/instagram-reels) want this form. `shape = "wide"` gives 1920 x 1080 for a website, and then the scene has to be wide too. |
| Nothing that counts is at the top or at the bottom | The apps lay their buttons there. [Meta](https://www.facebook.com/business/ads-guide/update/image/instagram-reels) wants 14% at the top, 35% at the bottom and 6% at each side free. Only the last picture, the whole poster, goes lower. |
| The film starts with the question, and the first plot draws itself | [Instagram](https://creators.instagram.com/blog/instagram-recommendations-eligibility-tips-creators) and [TikTok](https://ads.tiktok.com/business/en/guides/video-advertising-guide) want the reader in the first 3 seconds. |
| The plots are cut out of the finished poster | A video model changes letters and numbers. Here every pixel of a plot comes from the poster. |
| No AI scene, unless you order one | A car on a road explains no machine learning. If there is a scene, the film says that AI made it. |
| A video is made once | Next to it lies a fingerprint of its picture, its recording, its texts and the code. Only if one of them changes, the video is made again. |
| One bad recording never stops the others | It is named, and the rest goes on. |
| The scenes have no faces, letters or numbers | These are the things that the picture models of the homeworks got wrong. |
| The camera finds the sentences by the pauses | The voice stops between two sentences. So no second paid Job is needed for the times. |
| Code looks first, then a judge, three times | A black or frozen clip needs no judge. In homework 3 one look was sometimes luck. |
| Wan2.2-TI2V-5B on an L40S | The course measured it: 27.9 GB and 157 s for 5 seconds ([lesson 1.1](../../../../../01-consistent-media-generation-on-serverless-gpus/01-landscape.md#what-to-measure)). It is the cheaper one of the two GPUs. Its spot price is [fixed](https://nebius.com/preemptible-vms): $0.8484 per hour for this machine ([price list](https://docs.nebius.com/compute/resources/pricing)). |
| A clip that is not good never costs a film | Then the film has only its true part, and `films.csv` says `opening: no`. |

**Length.** In notebook 08, `length` in the policy has one of [five names](../README.md#five-lengths). A film that does not fit is refused before a
GPU is ordered. All 50 recordings of the posters give films of `medium` length, a single plot gives about 10 to 21 seconds. The name only checks a film, it does not cut or stretch it.

| File | What it does |
|---|---|
| [`film.py`](film.py) | the true part: times, camera, subtitles |
| [`clips.py`](clips.py) | the scenes, the order, the judge. It uses the steps and the limits of [`run.py`](run.py) |
| [`clip_worker.py`](clip_worker.py) | runs in the Job |
| [`films.py`](films.py) | puts everything together |
| [`film.toml`](policies/film.toml), [`films-small.toml`](policies/films-small.toml), [`films.toml`](policies/films.toml) | the rules of notebook 08: recommended, one AI scene, ten AI scenes |

**Proofs:** `test_the_last_picture_is_the_untouched_poster` compares a film with its poster, pixel by pixel before the compression.
`test_the_camera_finds_its_way_over_every_poster` and
`test_nothing_that_counts_is_below_the_buttons_of_the_apps` go over all 50 posters, `test_a_single_plot_draws_itself_and_stays_in_sight` over all 150 plots, and
`test_a_video_is_made_only_once` counts. `test_clips.py` tests the order, the repairs and the judge
with an imitated cloud.

**All videos, 1 January 2027** ([table](../runs/hw3-videos-tall/films.csv)): 199 videos, one for every good recording: 50 posters and
149 single plots. They last 9.9 to 30.7 seconds, 59 minutes together: 89 are `short` and 110 are `medium`. The first 197 took 60 minutes on a
normal computer, without a GPU, for $0. After the second run only 9 were made, in 4.4 minutes: 2 new ones and 7 with a changed picture or voice.
No video was made for `naive-bayes-3`. A person has confirmed the recording since, but the program only makes videos for what the listener accepted.

**The AI scene, first try, 1 January 2027:** the start took 212 s and the download of 34 GB about 850 s. While the program loaded the model, Nebius
took the machine away (`state_details.code` is `Preempted`). So 16 minutes were lost, and the program had made no mistake. The run
reads this [code](https://docs.nebius.com/serverless/lifecycle) now: `Preempted` is ordered once more, and a program that failed
(`ContainerFailed`) is not.

**The AI scene, second try, 1 January 2027** ([proof](../runs/hw3-films-small-2-aba2bd904b05/summary.json)): the real Wan made three clips.

| | Measured |
|---|---|
| From the order to the start of the program | 211 s and 205 s |
| Download and load of the model | about 580 s, two times |
| One clip of 5 seconds, 544 x 736 | 172 s (the course: 157 s for 832 x 480, as many points) |
| Whole run with the repair | 36.9 minutes, about $0.50, of this $0.008 for the judge |

The judge refused [all three](../runs/hw3-films-small-2-aba2bd904b05/scenes.jpg): the cars have number plates with letters, and the
camera does not look from the side. In two of them the car is missing in a part of the scene. So the sentence for this scene was a
bad choice: a car from outside nearly always has a number plate. The saved outcome `every film has an opening` is wrong, and the
program says it right now.

**A person decides in the end:** `HW3_POLICY=films-small HW3_CHOOSE=explain-a-model=2` takes a refused scene without a new Job. The verdict of the judge
stays in `films.csv`, next to `chosen_by: person`.

**What we look at for the next version:** can a video model move a real plot without changing its numbers? That would be a second
research question with the same data.

## 13. Sources

- Course: [Spot and interruption](../../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md),
  [cost](../../../../../03-batch-media-generation-at-scale/03-optimizing-cost.md), [limits](../../../../../03-batch-media-generation-at-scale/04-run-limits.md),
  [the example engine](../../../../../examples/mediafactory/SPEC.md) (names from the content, `events.jsonl`)
- Nebius: [64 KiB limit for files, timeout of a Job](https://docs.nebius.com/serverless/jobs/manage)
- Voice: [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), Apache 2.0
- Listener: [Whisper small.en](https://huggingface.co/openai/whisper-small.en), Apache 2.0. Its page says that it can write words that nobody spoke.
- Video: [Wan2.2-TI2V-5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers), Apache 2.0
- Pictures: [examples of scikit-learn](https://scikit-learn.org/stable/auto_examples/index.html)
- Form of the data set: [AudioFolder of Hugging Face](https://huggingface.co/docs/datasets/audio_dataset)
