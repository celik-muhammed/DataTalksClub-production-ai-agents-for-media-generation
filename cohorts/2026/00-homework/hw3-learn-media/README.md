# Homework 3, optional part: images, audio and video about machine learning (my notes)

> **No homework needs this folder.** The homework is notebook 05 in [`hw3`](../hw3/README.md), and its answers are in [ANSWERS.md](../ANSWERS.md).
> Here are our own tests with the same tools. `learn-media` can use the results later. Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** This page explains everything about our images, audio and video. [START-HERE.md](../START-HERE.md) has the results of all homeworks
> and the decisions with their reasons. [PROJECT.md](studio/PROJECT.md) goes deeper: every test, the research question, and the data.

> **Step by step:** [CHECKLIST.md](CHECKLIST.md) has the same as boxes to tick: how to make it, how to review it, and who does what, a person or an AI.

## Contents

- [TL;DR](#tldr)
- [1. The big picture](#1-the-big-picture)
- [2. Images](#2-images)
- [3. Audio](#3-audio)
- [4. Video](#4-video)
- [5. Rules for all three](#5-rules-for-all-three)
- [6. What another project can take](#6-what-another-project-can-take)
- [7. How to run it](#7-how-to-run-it)
- [8. Single films, notebook 08](#8-single-films-notebook-08)
- [9. The extra sample, notebook 06](#9-the-extra-sample-notebook-06)
- [10. The files](#10-the-files)
- [11. Troubleshooting](#11-troubleshooting)
- [12. What it cannot do, and what is open](#12-what-it-cannot-do-and-what-is-open)
- [13. Sources](#13-sources)

## TL;DR

**Code draws, an AI speaks, a second AI listens, and code makes the video.** So no AI can invent a line or a number in a picture.

| | Made by | Result | Time | Cost | Proof |
|---|---|---|---|---|---|
| **Images** | code: scikit-learn and Matplotlib | 50 posters and 150 plots from real data | about 1 minute | $0 | [posters](studio/sheets/all-posters.jpg), [plots](studio/sheets/all-plots.jpg) |
| **Audio** | Kokoro speaks, Whisper listens, on a Spot Job | 200 recordings, all good: 199 by the listener, 1 by a person | 18.24 min for all, 4.74 min for the repair | $1.10 for three runs | [last run](runs/hw3-voice-course-2-079365462d17/README.md) |
| **Video** | code: cuts the finished picture, ffmpeg writes the file | 199 videos with subtitles | about 60 minutes on a normal computer | $0 | [table](runs/hw3-videos-tall/films.csv), [example](runs/hw3-videos-tall/example.mp4) |

- **Two things did not work,** and we say so: an AI scene at the start of a film ($1.03, [section 8](#the-ai-scene-an-experiment-that-is-over)) and
  study cards painted by an image model ($0.34, [section 9](#9-the-extra-sample-notebook-06)).
- **One recording needed a person:** for `naive-bayes-3` the listener wrote nonsense. The owner listened on 1 January 2027: every number is right and the words are clear.

> [!NOTE]
> **The name.** The folder is called `hw3-learn-media`, because its results are meant for the project `learn-media`. It needs **no** file from that private
> repository, so everybody can run it. Only [`hw2-learn-media`](../hw2-learn-media/README.md) needs the private engine.

## 1. The big picture

```mermaid
flowchart LR
    D["Real data<br/>and one question"] --> I["IMAGE<br/>code calculates<br/>and draws"]
    I -- "the same numbers" --> T["Text<br/>one record for each picture"]
    T --> A["AUDIO<br/>an AI speaks"]
    A --> L{"A second AI listens:<br/>every number right?"}
    L -- no --> R["Speak it in another way,<br/>or a person listens"]
    L -- yes --> V["VIDEO<br/>code moves over<br/>the finished picture"]
    I --> V
```

| Question | Answer |
|---|---|
| **What** do we make? | Short lessons: one picture, one spoken explanation and one video for each idea of machine learning. |
| **Why** like this? | A wrong diagram or a wrong number looks as good as a right one. So each step is either calculated or checked. |
| **Who** may use AI? | Only the voice and the listener. Images and videos are made by code. |
| **Where** does it run? | Images and videos on your computer. Only the audio needs a GPU. |
| **When** is something made again? | Only if its content has changed. Finished work is found by a name that is made from its content. |

**One picture has one record** in [`records.jsonl`](studio/records.jsonl): name, question, data, page of scikit-learn, and the text. Image, audio and video all use this
record, so they cannot tell different things. The names show what belongs together:

| Name | Meaning |
|---|---|
| `explain-a-model` | a poster |
| `explain-a-model-2` | the second plot of this poster, as a picture of its own |
| `explain-a-model.af_bella.words` | its recording: the voice `af_bella`, and numbers written as words |
| `films/explain-a-model.mp4` and `.vtt` | its video, and the subtitles |

## 2. Images

Notebook [07](07-factory-project.ipynb), free, no account needed.

![One poster, and two of its plots as single pictures](studio/sheets/one-poster-two-plots.jpg)

### What an image is

| | Poster | Plot |
|---|---|---|
| How many | 50: 40 explain one idea, 10 compare nine models or settings | 150, cut from the 40 ideas |
| Size | 2160 x 2700 pixels, upright (4:5) | 1600 x 1200 pixels (4:3) |
| Made for | a post, or one page to learn from | a lesson or a slide |
| What is on it | question, formula, one main plot, three numbers, two or three small plots, and "It assumes", "Practical tips", "Be careful" | question, one plot, one line that explains it, and the name of the data |

All 200 together: [50 posters](studio/sheets/all-posters.jpg) and [150 plots](studio/sheets/all-plots.jpg). They answer 40 different questions from 10 fields of life, for
example medicine, cars and weather.

### How an image is made

```mermaid
flowchart LR
    A["1. Load<br/>real data"] --> B["2. Train<br/>the model"] --> C["3. Draw the plot,<br/>give back its numbers"]
    C --> D["4. Put the numbers<br/>into the texts"] --> E{"5. Does every<br/>text fit?"}
    E -- no --> X["Error, no file"]
    E -- yes --> P["Poster and plots<br/>(PNG)"]
    D --> R["6. Record for the voice,<br/>the same numbers"]
```

1. Load real data that come with the packages scikit-learn or vega_datasets. Nothing is simulated.
2. Train the model of this idea, for example a decision tree, with the official example of scikit-learn as the model for the plot.
3. Draw the plot, and give back its numbers. Code: [`pictures/`](studio/pictures).
4. Put the numbers into the texts. Nobody types a result by hand.
5. Measure every text on the page. If one is too long or touches another one, there is an error and **no file**.
6. Write the record for the voice, with the same numbers.

### How we know that an image is right

| Check | Proof |
|---|---|
| The numbers of 16 posters are calculated a second time, without the code that draws | [`test_second_calculation.py`](studio/tests/test_second_calculation.py) |
| The sizes in the data descriptions are true, for example "398 cars" | `test_the_typed_numbers_are_the_numbers_of_the_data` |
| Every page of scikit-learn that we name exists | `test_every_page_is_an_example_of_scikit_learn` |
| The same plot gives the same file | `test_the_same_plot_gives_the_same_file` |
| No text is cut off | `test_a_text_that_does_not_fit_is_a_fault` |

### What really happened

- **AI painted diagrams were wrong.** In [homework 1](../hw1/README.md) none of ten diagrams was right (an AI's opinion). That is why code draws.
- **A right number can still have a wrong sentence.** The second calculation found two: "34,503 colors in the photo" is true only for the photo at half size, and a link of 0.67
  between two days only without the season. Both are repaired in picture, text, voice and video ([details](studio/PROJECT.md#two-sentences-that-are-not-exact)).
- **One picture is not the same to the last bit.** `nine-maps` changes in about 100 pixels when it is drawn again. Nobody can see it, but its video was made again because of it.

**Lesson:** check the number *and* the words next to it.

## 3. Audio

Notebook [07.1](07.1-audio-generation.ipynb). This is the **only step that costs money**, and only with `HW3_REAL=yes`.

Listen to an example: [k-means-1](runs/hw3-voice-course-2-079365462d17/samples/k-means-1.af_bella.words.1.wav),
[k-means-2](runs/hw3-voice-course-2-079365462d17/samples/k-means-2.af_bella.words.1.wav),
[t-sne-1](runs/hw3-voice-course-2-079365462d17/samples/t-sne-1.af_bella.words.1.wav).

### What a recording is

| | Value |
|---|---|
| Voice | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), voice `af_bella`, American English, normal speed |
| File | WAV, one channel, 24,000 samples per second, 16 bits |
| Text of a poster | title, idea, question, three numbers, one warning, the data. 19 to 30 seconds |
| Text of a plot | title, question, one line about the plot, the data. 9 to 19 seconds |
| Listener | [Whisper small.en](https://huggingface.co/openai/whisper-small.en). It never sees the text |
| All 200 together | 55.8 minutes of sound |

### How a recording is made

```mermaid
sequenceDiagram
    participant Y as Your computer
    participant B as Bucket
    participant J as Spot Job (GPU)
    Y->>B: Which recordings are there?
    B-->>Y: 196 of 200
    Y->>J: Order only the 4 missing texts
    J->>J: Load both models once
    loop for each text
        J->>J: Kokoro speaks
        J->>J: Whisper writes what it hears
        J->>B: Save sound, then the result
    end
    Note over J: Stopped in the middle? The next Job goes on with what is missing
    Y->>B: Read the results
    Y->>Y: Check sound, numbers, words
```

The numbers in the picture are from our last run.

1. **Write numbers as words.** `91%` becomes "ninety-one percent", `1970` becomes "nineteen seventy", `R²` becomes "R squared". Code: [`speech.py`](studio/speech.py).
2. **Order only what is missing.** The name of a recording is made from text, voice, speed and both models. If this name is in the bucket, it is used again.
3. **Speak and listen in the same Job.** The start of a GPU takes minutes. One text takes 0.12 seconds to speak and 0.44 seconds to listen (median).
4. **Save at once.** Each recording is written to the bucket as soon as it is ready. A stopped Job loses at most one text.
5. **Check** it with the rules below. Code: [`checks.py`](studio/checks.py).
6. **Repair in another way.** The same order would give the same mistake. So a repair speaks slower (0.85), or takes the voice `af_heart` (0.9). The first good one counts.
   For fewer than 5 bad recordings no new Job starts, because a person who listens is cheaper.

### When is a recording good?

```mermaid
flowchart TD
    S["Recording"] --> Q1{"Sound and speed<br/>are normal?"}
    Q1 -- no --> RT["RETRY<br/>with its reasons"]
    Q1 -- yes --> Q2{"Did the second AI<br/>listen?"}
    Q2 -- no --> U["UNCHECKED<br/>never a pass"]
    Q2 -- yes --> Q3{"Every number heard,<br/>and no extra one?"}
    Q3 -- no --> RT
    Q3 -- yes --> Q4{"At most 25%<br/>wrong words?"}
    Q4 -- no --> RT
    Q4 -- yes --> OK["PASS<br/>gets a video"]
    RT --> N{"5 or more<br/>are bad?"}
    N -- yes --> J["One more Job:<br/>slower, or another voice"]
    N -- no --> H["A person listens"]
    J -- new recording --> S
```

| Rule | Limit | Measured, 199 good recordings |
|---|---|---|
| It is not silent | loudness of 0.01 or more | 0.055 to 0.063 |
| It is not too loud | at most 0.1% of the samples at the limit | none above it |
| The speed is possible | 1 to 6 words per second | 1.9 to 3.1 |
| **Every number is heard** | all of them, and no extra one | all |
| The words are right | at most 25% wrong words | 1.1% on average, 10.5% at most |

- `PASS` means good. `RETRY` names the problem. `UNCHECKED` means that nobody listened, and that is **never** a pass.
- Words with the same sound are no mistake: two, too, to · one, won · four, for · eight, ate. `½` is "one half".

### What really happened

| Run | New recordings | Good | Time | Cost |
|---|---|---|---|---|
| [A first look](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/aa4a4d3/cohorts/2026/00-homework/hw3-learn-media/runs/hw3-voice-small-a0456ee3834e) (history of Git) | 5 | 5 | 4.76 min | $0.18 |
| [All 200](runs/hw3-voice-course-b7f38ec2977e/README.md), with a planned interruption | 196, and their repairs | 197 of 200 | 18.24 min | $0.73 |
| [Four better texts](runs/hw3-voice-course-2-079365462d17/README.md) | 4 | 199 of 200, and the last one by a person | 4.74 min | $0.18 |

- **Nothing was made twice,** also not after the planned interruption.
- **Most failures sounded right.** The listener wrote "won is perfect" for "one is perfect", and "Two simple" for "Too simple". A listener cannot know which word was meant.
- **Short titles are hard.** "Clue two" became "Clutu" three times. Now the text says "Second clue".
- **The listener can fail completely.** For `naive-bayes-3` it wrote "2. 2. 2. 2. 3. 4. …". The page of Whisper warns that it can write words that nobody spoke. Length and loudness of the
  recording are normal. The owner listened to it: the voice is right, the listener was wrong.
- **How often is the listener wrong?** The 20 recordings in [`labels.csv`](runs/hw3-voice-course-2-079365462d17/labels.csv) say on 1 January 2027: When it says "right", the labels agree 16 of 16 times. When it says "wrong", the labels say "right" 4 of 4 times.
  So it is too strict, and its alarms cost only a repair. **But this is not an independent test:** 19 of the 20 labels are the suggestions of an AI that heard nothing, and the owner took them over. One
  recording (`naive-bayes-3`) was judged by the owner's ears. To do it again with your own ears, about 6 minutes of sound, free:

```bash
bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media
```

The page shows the text and plays the voice. You answer two questions: is every number right, and is every word clear? After your answer
it shows what the listening model heard. Not sure? A button shows the suggestion of another AI, and one more click takes it over. Then the note says so.
This AI compared only the two texts and **heard nothing**, so play the recording in any case. Your answer without help is worth the most. **Finish** saves your answers on
GitHub. When all are labeled, the terminal shows how often the model was wrong.

**Lesson:** write texts for the ear. Use full words, no lonely number after a short word, and "first" or "second" and not "one" or "two".

## 4. Video

Notebook [07.2](07.2-video-generation.ipynb), free. It cannot order anything. It only reads the good recordings from your bucket.

![One film in six moments: the plot draws itself, the camera goes to each number, and the whole poster comes last](studio/sheets/one-film-in-six-moments.jpg)

Watch it: [the whole film, 26.2 seconds](runs/hw3-film-9d2f19987979/example.mp4).

### What a video is

| | Value |
|---|---|
| Form | upright, 1080 x 1920, for phones. `HW3_SHAPE=wide` gives 1920 x 1080 for a website. We have tested `wide`, but not made a whole set with it |
| File | MP4 with H.264, 25 pictures per second, AAC sound. Subtitles also as `.vtt` |
| Length | as long as the voice and one second more: 9.9 to 30.7 seconds |
| How many | 199: 50 posters and 149 plots, 59 minutes together. 89 are `short` and 110 are `medium` ([five lengths](#five-lengths)) |
| On every picture | the question, the subtitle, and "Real data, AI voice" |

### How a video is made

```mermaid
flowchart LR
    W["Good recording"] --> P["1. Find the pauses"] --> S["2. Time of<br/>each sentence"] --> C["3. Where does<br/>the camera look?"] --> F["4. Cut the pictures<br/>out of the image"] --> M["5. ffmpeg writes<br/>MP4 and subtitles"]
    I["Finished image"] --> F
```

1. **Find the pauses.** A quiet place of 0.12 seconds or more can be the end of a sentence.
2. **Give each sentence its time.** Long sentences take longer. So the program picks the pauses that fit best to the lengths of the sentences. No second AI is needed.
3. **Plan the camera.** It knows the place of every box, because the same file drew them. The text has always the same order, so each sentence has its place:

   | The voice says | You see |
   |---|---|
   | title, idea and question | the main plot draws itself |
   | the first number | its box gets an orange frame |
   | the second number | the camera goes near, and the small plots appear |
   | the third number | all three numbers and the small plots |
   | the warning | "Be careful", near |
   | the data | the whole poster |

   A poster with nine models shows its three rows one after the other, and then the lesson. A single plot is simpler: it draws itself, and then a frame shows the line below it and the data.
4. **Cut, never paint.** Every pixel of a plot comes from the finished image. So a video cannot show another number.
5. **Write the file.** It gets its final name only when it is complete. Code: [`film.py`](studio/film.py) and [`films.py`](studio/films.py).

### The rules of the picture

| Rule | Value | Why |
|---|---|---|
| Free at the top, bottom and sides | 14%, 35% and 6% | The apps lay their buttons there ([Meta](https://www.facebook.com/business/ads-guide/update/image/instagram-reels)). Only the question at the top and the whole poster at the end use these places |
| The plot starts to draw itself at once | in at most 4 seconds | People decide in the first 3 seconds if they stay ([TikTok](https://ads.tiktok.com/business/en/guides/video-advertising-guide)) |
| The camera moves for 0.8 seconds, then it stands still | | The eye needs time to read |
| Subtitles are always there | | Many people watch without sound (our reason, not measured) |

### How we know that a video is right

| Check | Proof |
|---|---|
| The last picture is the untouched poster, pixel by pixel | `test_the_last_picture_is_the_untouched_poster` |
| The camera finds its way over all 50 posters and all 150 plots | `test_the_camera_finds_its_way_over_every_poster`, `test_a_single_plot_draws_itself_and_stays_in_sight` |
| Nothing that counts is below the buttons of the apps | `test_nothing_that_counts_is_below_the_buttons_of_the_apps` |
| A recording that does not fit to its text gives no video | `test_a_wrong_recording_is_refused` |
| A video is made only once | `test_a_video_is_made_only_once` |

### What really happened

- **All 197 videos of the first run** took 60 minutes on a normal computer. After the repair of four texts only 9 were made again or new, in 4.4 minutes.
- **No video without a good recording.** `naive-bayes-3` has none yet: the program only knows the listener, not the answer of the person.
- **VS Code plays no AAC sound.** So the examples in `runs/` have MP3 sound. Your own videos keep AAC, the usual sound of MP4 files.
- **An AI scene at the start did not help.** A car on a road explains no machine learning ([the experiment](#the-ai-scene-an-experiment-that-is-over)).

**Lesson:** a good image is most of a good video. The voice gives the time, and the camera only has to follow.

## 5. Rules for all three

```mermaid
flowchart TD
    W["Something is ordered:<br/>image, recording or video"] --> F["Make a fingerprint<br/>of everything that it is made from"]
    F --> Q{"Is there a finished file<br/>with this fingerprint?"}
    Q -- yes --> K["Keep it. $0"]
    Q -- no --> G{"Does it need a GPU?"}
    G -- "no: image, video" --> L["Make it on your computer"]
    G -- "yes: audio" --> P{"HW3_REAL=yes, and<br/>price and limits are fine?"}
    P -- no --> E["Only show the estimate"]
    P -- yes --> J["Order one Spot Job"]
    L --> S["Write the final name last"]
    J --> S
```

| Rule | How it works |
|---|---|
| **Nothing is made or paid twice** | Images: a fingerprint of code, libraries and records. Audio: the name is made from the content. Video: a fingerprint of picture, recording, text and code |
| **A half file never counts** | The final name, or the file that says "complete", is written last |
| **One bad piece never stops the others** | It is named, and the rest goes on |
| **Money has limits** | The audio run stops at $1.50 or 45 minutes. Nothing starts above $3 for one GPU hour. If fewer than half of the first 10 are good, it stops |
| **Failures stay in the results** | Each run saves all tries, also the bad ones. Without them nobody could say how often a voice is wrong |
| **It says what is AI** | "AI voice" stands in every video, the data set says that no person speaks, and [each file has a mark](#the-ai-mark-in-each-file) that programs can read |

### The AI mark in each file

A file travels alone. Who gets only the recording never sees our notes. So each finished file says by itself what an AI made:

```mermaid
flowchart LR
    F["Finished file"] --> Q{"Has it our mark?"}
    Q -- yes --> K["Nothing to do"]
    Q -- no --> W["Write a small text<br/>at the end of the file"]
    W --> S["Same sound, same picture,<br/>about 700 bytes more"]
```

| | The code for programs | The sentence for people |
|---|---|---|
| Recording | [`trainedAlgorithmicMedia`](https://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia): the whole file is from an AI | This voice is made by AI (hexgrad/Kokoro-82M). No person speaks here. |
| Video | [`compositeSynthetic`](https://cv.iptc.org/newscodes/digitalsourcetype/compositeSynthetic): a mix, and at least one part is from an AI | The voice is made by AI (hexgrad/Kokoro-82M). The pictures are drawn by code from real data. |

- **Nothing is made again.** Files from before only get the mark. Without it they are the old files, byte by byte, and a test proves it.
- **Look at it yourself:** `exiftool -DigitalSourceType -Description <file>`. The tables `metadata.csv` and `films.csv` have it in the column `ai_mark`, read back from each file.
- **The pictures of notebook 07 have no mark,** because no AI drew them.
- **It is a first step and no proof.** The mark has no signature, and it can get lost when a program saves the file again. The EU's
  [code of practice](https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content) asks the **makers of AI systems** for
  [a signature and mostly for a second mark](https://www.freshfields.com/en/our-thinking/blogs/technology-quotient/eu-ai-act-unpacked-33-the-final-code-of-practice-on-transparency-of-ai-generate-102n4yx), for example a hidden one. What you owe as somebody who publishes such files is a question for a lawyer.

**Done on 1 January 2027:** all 206 recordings (also the failed tries), all 199 videos and the single film. After new recordings or videos, the same lines mark what is new and decide again. All of it costs $0 and orders nothing, but it needs your [login](../README.md#05-log-in-to-nebius):

```bash
git pull --ff-only origin homework &&
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1 &&
HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2 &&
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/08 &&
bash cohorts/2026/00-homework/rerun.sh hw4-learn-media/01
```

Code: [`mark.py`](studio/mark.py). Tests: [`test_mark.py`](studio/tests/test_mark.py).

## 6. What another project can take

For example `learn-media`. Copy the idea and the file, and not our 200 records as your own result.

| You need | Take | Change |
|---|---|---|
| numbers that a voice reads right | [`speech.py`](studio/speech.py) | the list of signs and units |
| a check that can fail | [`checks.py`](studio/checks.py) | the limits in the policy |
| audio on Spot Jobs | [`worker.py`](studio/worker.py), [`run.py`](studio/run.py), [`plan.py`](studio/plan.py), [`store.py`](studio/store.py) | your texts: `--records my.jsonl` |
| a mark "made by AI" in WAV and MP4 files | [`mark.py`](studio/mark.py), it needs only Python | the sentence and the code |
| a video from a finished picture | [`film.py`](studio/film.py), [`films.py`](studio/films.py) | the places of your boxes, as `BOXES` in [`posters.py`](studio/pictures/posters.py) |
| a new poster or plot | a `Topic` in [`pictures/`](studio/pictures) | your data, your question and your plots |
| all rules in one file | [`policies/`](studio/policies) | copy one and change a number |

How to do it step by step: [PROJECT.md, "Make it your own"](studio/PROJECT.md#5-make-it-your-own).

<a id="our-own-project-notebook-07"></a>
## 7. How to run it

Three steps, one notebook for each. Every step can run alone and reads the finished work of the step before.

| Step | What it makes | Cost |
|---|---|---|
| [07](07-factory-project.ipynb) | 200 images | free, about 1 minute |
| [07.1](07.1-audio-generation.ipynb) | 200 recordings | free check. **Paid** only with `HW3_REAL=yes` |
| [07.2](07.2-video-generation.ipynb) | a video for every good recording | free |

```mermaid
flowchart TD
    A{"What do you want?"}
    A -- "see or change pictures" --> B["07, free"]
    A -- "hear or check the voice" --> C["07.1, free check"]
    C --> D{"Is something missing?"}
    D -- yes --> E["07.1 real, paid"]
    D -- no --> F["07.2, free"]
    E --> F
    B -- "a text has changed" --> C
    A -- "make videos" --> F
    A -- "one film with a fixed length" --> G["08, free"]
```

### Install

> [!IMPORTANT]
> **These notebooks do not need `learn-media`,** although the folder has its name. No program here loads it, and everything needed is in this public
> repository. The private repository is only for [`hw2-learn-media`](../hw2-learn-media/README.md#install-learn-media).

Once on each computer. Git must be there, and [uv](https://docs.astral.sh/uv/getting-started/installation/), which brings Python and all packages by itself:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh && source "$HOME/.local/bin/env"
git clone --branch homework https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation.git
cd DataTalksClub-production-ai-agents-for-media-generation
```

Is it right? This runs all tests in about a minute, without an account and without cost:

```bash
bash cohorts/2026/00-homework/rerun.sh check
```

What each notebook needs more:

| Notebook | Nebius login and bucket | Key for a judge | ffmpeg |
|---|---|---|---|
| 07, pictures | no | no | no |
| 07.1, audio | yes, also for the free check | no | no |
| 07.2, videos | yes, it reads the recordings from the bucket | no | comes with the command |
| 08, one film | yes | only with an AI scene | comes with the command |
| 06, the extra sample | yes | yes | no |

- **Login, bucket and storage key:** steps [0.4 to 0.7 of the main page](../README.md#part-0--one-time-setup), once.
- **The notebooks read `BUCKET` from one file only:** `02-multi-agent-media-workflows/code/.env`. Write the name without `s3://`. `NEBIUS_API_KEY` for a judge stands in the same file.
  Git ignores this file, so your key stays on your computer. Is it missing? Make it from the example, then open it and fill it in:

```bash
cd "$(git rev-parse --show-toplevel)"
cp -n 02-multi-agent-media-workflows/code/.env.example 02-multi-agent-media-workflows/code/.env
```

### The short way

One line for each step, with the [helper](../README.md#quick-rerun):

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1
```

```bash
HW3_VIDEOS=all bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2
```

### The long way

Without the helper. Each block is complete: it gets the newest files, runs the notebook, and saves the result on GitHub. Copy the whole block into a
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

<a id="the-films-notebook-08"></a>
## 8. Single films, notebook 08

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
| [First](https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/aa4a4d3/cohorts/2026/00-homework/hw3-learn-media/runs/hw3-films-small-bf210a595fac) (history of Git), $0.53 | The Job loaded 34 GB in about 14 minutes. Then [Nebius took the machine away](https://docs.nebius.com/compute/virtual-machines/preemptible): that is the risk of the low price. The limit of $0.50 was too small for two starts. Now it is $0.75. |
| [Second](runs/hw3-films-small-2-aba2bd904b05/summary.json), $0.50 | Three scenes, 172 seconds of GPU time for each one, 36.9 minutes in all. The judge refused [all three](runs/hw3-films-small-2-aba2bd904b05/scenes.jpg), mostly because of letters on the number plates. |

What we measured is in [PROJECT.md](studio/PROJECT.md#films). A person may still take a refused scene. This orders nothing:

```bash
HW3_POLICY=films-small HW3_CHOOSE=explain-a-model=2 HW3_RUN=hw3-films-small-2 HW3_REAL=yes uv run --extra notebooks --with "scikit-learn>=1.5,<2" --with "vega_datasets>=0.9,<1" --with "imageio-ffmpeg>=0.5,<1" python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw3-learn-media/08-films-project.ipynb
```

<a id="what-the-sample-showed-notebook-06"></a>
## 9. The extra sample, notebook 06

An image model paints here. This is the other way to make images, and it shows why our own project draws with code.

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

<a id="the-files"></a>
## 10. The files

| File | What it does | GPU | State |
|---|---|---|---|
| [`06-factory-sample-project.ipynb`](06-factory-sample-project.ipynb) | an extra sample: 200 study cards of our own | paid with `HW3_REAL=yes` | ✅ stopped by the quality limit after 10 pictures |
| [`07-factory-project.ipynb`](07-factory-project.ipynb) | **our own project**, step 1: 200 true pictures | free | ✅ all 200 |
| [`07.1-audio-generation.ipynb`](07.1-audio-generation.ipynb) | step 2: a spoken explanation for each picture | paid with `HW3_REAL=yes` | ✅ all 200 recordings, 199 good and 1 judged by a person, $0.73 and $0.18 for a repair |
| [`07.2-video-generation.ipynb`](07.2-video-generation.ipynb) | step 3: a video from picture and voice | free | ✅ [199 videos](runs/hw3-videos-tall/films.csv), about 60 minutes on our computer, $0 |
| [`08-films-project.ipynb`](08-films-project.ipynb) | one film with its own rules, an AI scene is an option | free, AI scene paid with `HW3_REAL=yes` | ✅ [one film](runs/hw3-film-9d2f19987979/example.mp4), 26.2 seconds, $0. AI scene: an experiment that is over |
| [`studio/`](studio/PROJECT.md) | the code of 07, 07.1, 07.2 and 08: pictures, texts, voice, checks, data set, videos | | tests in [`studio/tests`](studio/tests) |
| [`runs/`](runs) | the proof of each run | | |

**Shared with the homework,** so there is only one copy, in `hw3`: [`factory.py`](../hw3/factory.py) (steps, limits, judge), [`ledger.py`](../hw3/ledger.py)
(time and cost) and [`orders.py`](../hw3/orders.py) (the orders). A change there has to work for both folders: `rerun.sh check` tests both.

<a id="troubleshooting"></a>
## 11. Troubleshooting

The login, limits, prices and what to do after an error are the same as in the homework: [troubleshooting of homework 3](../hw3/README.md#troubleshooting).
These messages belong to our own notebooks:

| What you see | Why | What to do |
|---|---|---|
| `has other rules or texts. Choose a new run name.` | The policy or the texts changed after this run began. | Put `HW3_RUN=<new name>` before the command. Recordings that are still right are used again. |
| `No good recording for: ...` in notebook 07.2 or 08 | The voice of this picture is missing or not good. | Run [notebook 07.1](#7-how-to-run-it) first, or choose another picture. |
| `The program ffmpeg is missing` in notebook 07.2 or 08 | The package for videos is not in the command. | Use the whole command from [above](#7-how-to-run-it), with `imageio-ffmpeg`. |
| a video has no sound in VS Code | VS Code [plays no AAC sound](https://code.visualstudio.com/api/extension-guides/webview), and this is the usual sound of MP4 files. The video is fine. | Open it in your browser or your video player. The examples in `runs/` have MP3 sound, so they also play in VS Code. |
| `No film for ...: 9 sentences, but only 7 pauses` | The voice made no clear stop between two sentences, so the subtitles cannot follow. | Nothing. The other videos are made. |
| `Set BUCKET in 02-multi-agent-media-workflows/code/.env, only the name` | This file is missing, or the name of the bucket is not in it. | See [Install](#install). |
| `Nebius took the machine away` | A Spot machine is cheap, because Nebius may take it back at any time. | Nothing. One new Job is ordered by itself, within the limits. If it happens again, run the command later with a new `HW3_RUN`. |
| `stopped, because a program failed` | The program in the Job ended by a mistake. No second Job is ordered, because it would fail too. | Read the end of its log in section 3 of the notebook, and send it to us. After the repair use a new `HW3_RUN`. |

## 12. What it cannot do, and what is open

- **Images:** only data from tables and photos, no text data. 16 of 50 posters are calculated a second time by a test, the others are not.
- **Audio:** one voice and one language. A `RETRY` is the mistake of voice and listener together.
- **Video:** the camera follows the order of our texts. Another order needs another plan for the camera.
- **No learner has tested it yet.** We know that the media are right. We do not know how well people learn with them.

**Open**

- [x] A person listens to `naive-bayes-3`. Done on 1 January 2027: all is right.
- [ ] The video of `naive-bayes-3`, the only plot without one. The program must first learn to accept the answer of a person.
- [x] The 20 labels are written. Open: a person writes them without the suggestions. File: [`labels.csv`](runs/hw3-voice-course-2-079365462d17/labels.csv): `bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media`.
- [ ] Later, if wanted (idea of the owner): a small, half-transparent sign for people in the corner of each video. Our own sign or an
  [icon of the EU](https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content), not the star of Gemini, because that would say that Gemini made it. It costs $0, but all videos must be
  made again, about 60 minutes. Today the words "Real data, AI voice" stand in each video.
- [ ] The research run with 1,600 recordings, about $2.75 (estimate): [does it help to write numbers as words?](studio/PROJECT.md#8-the-research-question)

## 13. Sources

Read on 1 January 2027. The sources of the data, with their licences, are in [PROJECT.md, section 9](studio/PROJECT.md#9-where-the-data-come-from).

| For | Source | What we took from it |
|---|---|---|
| Images | [Examples of scikit-learn](https://scikit-learn.org/stable/auto_examples/index.html) | the idea of each plot. The code is our own |
| | [Data sets of scikit-learn](https://scikit-learn.org/stable/datasets/toy_dataset.html), [vega-datasets](https://vega.github.io/vega-datasets/datapackage.html) | the real data |
| Audio | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), Apache 2.0, and its [voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) | the voice |
| | [Whisper small.en](https://huggingface.co/openai/whisper-small.en), Apache 2.0 | the listener, and the warning that it can write words that nobody spoke |
| | [The example engine of the course](../../../../examples/mediafactory/SPEC.md) | names from the content, 25% as the limit for wrong words |
| | [Spot and interruption](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md), [limits](../../../../03-batch-media-generation-at-scale/04-run-limits.md) | stop, go on, and pay once |
| | [Jobs of Nebius](https://docs.nebius.com/serverless/jobs/manage), [why a Job ended](https://docs.nebius.com/serverless/lifecycle) | 64 KiB for one file, and the code `Preempted` |
| Video | [Meta](https://www.facebook.com/business/ads-guide/update/image/instagram-reels), [TikTok](https://ads.tiktok.com/business/en/guides/video-advertising-guide), [Instagram](https://creators.instagram.com/blog/instagram-recommendations-eligibility-tips-creators), [YouTube](https://support.google.com/google-ads/answer/16041697?hl=en-AU) | form, free places, first seconds, lengths. Most of it is written for ads |
| AI mark | [XMP specification, part 3](https://developer.adobe.com/xmp/docs/xmp-specifications/) | the place in a WAV and in an MP4 file |
| | [IPTC: digital source type](https://cv.iptc.org/newscodes/digitalsourcetype/) | the codes |
| Video | [VS Code](https://code.visualstudio.com/api/extension-guides/webview) | which sound it can play |
| | [Wan2.2-TI2V-5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers), Apache 2.0 | the model of the AI scene |
