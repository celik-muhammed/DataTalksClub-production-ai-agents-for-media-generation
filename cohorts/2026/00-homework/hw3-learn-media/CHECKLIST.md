# Checklist 3, optional: image, audio and video from real data

> For people and for AIs. [How to use it, and who may tick what](../CHECKLIST.md#how-to-use-this-list). No homework needs it. Details are in the [page about image, audio and video](README.md).
> Written with the help of an AI, checked on 2027-01-01.

## Contents

- [TL;DR](#tldr)
- [The lessons in short](#the-lessons-in-short)
- [Crucial lessons](#crucial-lessons)
- [The logic](#the-logic)
- [What you need](#what-you-need)
- [Make it](#make-it)
- [Review it](#review-it)
- [Gotchas](#gotchas)
- [Use it in another project](#use-it-in-another-project)
- [Sources](#sources)

## TL;DR

Code draws the picture from real data. An AI speaks the same numbers. A second AI, which never sees the text, writes down what it hears. Code turns both into a video. So each number has one source.

## The lessons in short

**The one question behind all of them:** How do I make 200 small lessons with picture, voice and video, in which no number is wrong?

**New here?** Read from top to bottom, and then open the lesson. **Coming back?** Read only "Remember", answer the questions in your head, and then open the answer.

### 06: a sample that failed

- **Purpose:** We tried our own painted study cards, with ten pictures first. ([notebook 06](06-factory-sample-project.ipynb))
- **You learn:** why a small sample and a limit for quality save money.
- **Remember:** A stopped run is a result.
- **In our run:** stopped after 10 pictures, for $0.34.

<details>
<summary><b>Question:</b> Why did these cards fail, and the course's gifts did not?</summary>

The cards asked for numbers and fine actions, for example three houses. The model cannot count well. A gift is one thing.

</details>

### 07: pictures by code

- **Purpose:** A plot has to be right, so code calculates and draws it from real data. ([notebook 07](07-factory-project.ipynb))
- **You learn:** to get picture, numbers and text from one calculation.
- **Remember:** Nobody types a result by hand.
- **In our run:** 50 posters and 150 plots, free, in about 1 minute.

<details>
<summary><b>Question:</b> A text is too long for its box. What should the program do?</summary>

Stop with an error and write no file. A cut text would look finished.

</details>

### 07.1: the voice

- **Purpose:** A voice can read a number wrong, and nobody sees it. So a second AI listens. ([notebook 07.1](07.1-audio-generation.ipynb))
- **You learn:** to write for the ear, to check sound automatically, and to pay only for what is missing.
- **Remember:** The listener never sees the text. "Not heard" is never a pass.
- **In our run:** 200 recordings, 199 good by the listener and 1 by a person.

<details>
<summary><b>Question:</b> The listener writes nonsense for one recording. Is the recording bad?</summary>

Perhaps. The listener can be wrong too. Here a person listened, and the recording was right.

</details>

### 07.2: the videos

- **Purpose:** Picture and voice are good already. So the video needs no AI, and it cannot bring in a new mistake. ([notebook 07.2](07.2-video-generation.ipynb))
- **You learn:** to find the pauses in the voice, to move the camera to the right number, and to add subtitles.
- **Remember:** Cut, never paint.
- **In our run:** 199 videos, $0.

<details>
<summary><b>Question:</b> One text has changed. Which videos are made again?</summary>

Only those that use this text. All others keep their name and their file.

</details>

### 08: one film with its own rules

- **Purpose:** We tried if an AI scene at the beginning makes a film better. ([notebook 08](08-films-project.ipynb))
- **You learn:** to set the length and the form for each platform, and to throw an idea away when it does not help.
- **Remember:** Each second has to explain something.
- **In our run:** the scene with a car explained no machine learning, so the owner decided against it.

<details>
<summary><b>Question:</b> An effect was expensive and looks great. Why leave it out?</summary>

The money is gone either way. The question is only if the learner understands more.

</details>

## Crucial lessons

1. **One record for picture, voice and video.** Then they cannot tell different things.
2. **The listener must not see the text.** A check that compares the text with itself always passes.
3. **Write for the ear.** "Clue two" was heard as "Clutu" three times, "Second clue" works.
4. **The listener can be wrong as well.** For one recording it wrote nonsense, and a person heard that all was right.
5. **A right number can stand in a wrong sentence.** So check the words next to it.
6. **No decoration.** An AI scene with a car explained nothing, so it is out.

## The logic

```mermaid
flowchart LR
    D["Real data"] --> I["Image<br/>code calculates<br/>and draws"]
    I --> T["Text with the<br/>same numbers"]
    T --> A["Audio<br/>AI speaks"]
    A --> L{"Second AI:<br/>every number?"}
    L -- no --> R["Another way,<br/>or a person"]
    R --> A
    L -- yes --> V["Video<br/>code cuts<br/>the image"]
```

## What you need

| What | For | Comes from |
|---|---|---|
| `scikit-learn>=1.5,<2`, `vega_datasets>=0.9,<1`, `matplotlib>=3.9,<4` | data, models and pictures | the [helper](../rerun.sh) adds them |
| `imageio-ffmpeg>=0.5,<1` | writes the video, brings its own ffmpeg | the helper adds it |
| Kokoro-82M and Whisper small.en, with `kokoro`, `transformers` and PyTorch | voice and listener | they run in the GPU Job, see [`worker.py`](studio/worker.py) |
| a Nebius login and a bucket | only audio and video | [install](README.md#install) |

It does **not** need the repository `learn-media`. All own code is in [`studio/`](studio).

## Make it

### Image, free

- [ ] **M1 · 👤 person** Choose one question for each picture, and real data that can answer it. *Done when:* nothing is invented or simulated.
- [ ] **M2 · 🤖 AI** Train, draw, and give the numbers back from the same code. *Done when:* nobody types a result by hand.
- [ ] **M3 · 🤖 AI** Measure each text on the page. *Done when:* a text that does not fit gives an error and no file.
- [ ] **M4 · 🤖 AI** Draw all: `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07`. *Done when:* each picture has one record with its text.

### Audio, the only step that costs money

- [ ] **M5 · 🤖 AI** Write numbers and signs as words: `91%` becomes "ninety-one percent". *Done when:* every sign in the texts has a spoken form ([`speech.py`](studio/speech.py)).
- [ ] **M6 · 🤖 AI** Free check: `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1`. *Done when:* it shows how many recordings are missing and what they cost.
- [ ] **M7 · 👤 person** Start it: `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1 real`. *Done when:* nothing was made twice, and no Job is open.

### Video, free

- [ ] **M8 · 🤖 AI** Make videos only from good recordings: `bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2`. *Done when:* each one has subtitles and the words "AI voice".
- [ ] **M9 · 🤖 AI** Cut the picture, never paint it new. *Done when:* the last picture of the video is the untouched image.
- [ ] **M10 · 🤖 AI** Write into each recording and video what an AI made ([how](README.md#the-ai-mark-in-each-file)). *Done when:* the column `ai_mark` is full in `metadata.csv` and `films.csv`.

## Review it

- [ ] **R1 · 🤖 AI** Calculate the numbers a second time with other code. *Done when:* both are equal ([test](studio/tests/test_second_calculation.py)). 16 of our 50 posters have this test.
- [ ] **R2 · 👤 person** Read some posters like a beginner. *Done when:* you can say in one sentence what you learned.
- [ ] **R3 · 🤖 AI** Check each recording: loudness, speed, every number, no extra number, wrong words. *Done when:* each one has `PASS`, `RETRY` or `UNCHECKED`. `UNCHECKED` is never a pass.
- [ ] **R4 · 👤 person** Listen to the recordings in `labels.csv`, good and bad ones mixed: `bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media`. *Done when:* you know how often the **listener** is wrong. In our last run 19 of the 20 labels were taken over from an AI, so this is not proven yet.
- [ ] **R5 · 👥 both** A `RETRY` that sounds right? Find out if voice, listener or text is the cause. *Done when:* the text is better, or a person has written the answer down.
- [ ] **R6 · 👤 person** Look at one short and one long video on a phone, once without sound. *Done when:* you can read everything and nothing lies below the buttons.
- [ ] **R7 · 🤖 AI** Did picture, text or voice change? *Done when:* only the videos that depend on it are made again.

## Gotchas

| Trap | What to do |
|---|---|
| "One" and "won", "two" and "too" sound the same | The check counts them as equal |
| The same order is repaired with the same order | It gives the same mistake. Speak slower, or take another voice |
| A new Job for two bad recordings | The start costs more than a person who listens |
| A change in `speech.py`, `film.py` or `posters.py` | It makes **all** videos again, about 60 minutes. Ask first |
| A program saves a marked file again, and the mark is gone | Mark the **last** file, and read the mark back |
| The video has no sound in VS Code | VS Code plays no AAC. The file is fine |
| The plot is there, but the learner understands nothing | No test shows that. Ask a real learner. Nobody has done it for our pictures yet |

## Use it in another project

- Take the files and not our 200 records: [what another project can take](README.md#6-what-another-project-can-take).
- Another language needs new rules in `speech.py` and another listener.
- For a Capstone this way alone is **not enough**: its criteria ask for a GPU model for pictures and for videos, and for an agent ([check](studio/PROJECT.md#11-does-it-fit-the-courses-criteria)).

## Sources

| Source | For |
|---|---|
| [scikit-learn: examples](https://scikit-learn.org/stable/auto_examples/index.html) | the idea of each plot |
| [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) and [Whisper small.en](https://huggingface.co/openai/whisper-small.en) | voice and listener |
| [Lesson 3.2: stop and go on](../../../../03-batch-media-generation-at-scale/02-spot-and-interruption.md) | M7 |
| [PROJECT.md](studio/PROJECT.md) | every test, the data with their licences, and the research question |
| [All sources of image, audio and video](README.md#13-sources) | platforms, formats and lengths |
