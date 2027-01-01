# Capstone brief: Spoken explanations for 200 plots (our own project)

The form of lesson 4.4, filled by code with our own voice runs.

## What the factory does

200 short texts about machine learning go in, one for each picture that code drew from real data. One recording for each text comes out, spoken by Kokoro-82M on a Spot Job. Whisper small.en listens to each one, and a program compares every number with the text.

## SLO and last result

| Target | Threshold | Last result | Pass? |
|---|---|---|---|
| Success rate | >= 0.9 | 0.995 | yes |
| p95 time per asset (s) | <= 10 | 1.835 | yes |
| Cost per accepted asset ($) | <= 0.0075 | 0.005519 | yes |

All three voice runs together, 2027-01-01, whole cost $1.0982. Source: `events.jsonl` and `summary.json` of each run.

## Readiness checklist status

| Row | Status | Evidence | Owner and date (if red) |
|---|---|---|---|
| Interruption recovery | green | resumed after 20 recordings; regenerated_count = 0 (`hw3-voice-course-b7f38ec2977e/summary.json`) |  |
| Safety | green | A second model listens to each recording and never sees the text. Only `PASS` gets a video. Not accepted: naive-bayes-3 |  |
| Permissions | green | At most $1.50 and 45 minutes for a run, no start above $3 per GPU hour. 14 text files looked at, keys found: none |  |
| Model licences | green | Kokoro-82M and Whisper small.en: Apache 2.0. The pictures are drawn by code. Read on 2027-01-01 |  |
| AI-content marking | **red** | With a mark: 0 of 206 recordings, 0 of 199 videos, 0 of 5 example files. Metadata of the IPTC, without a signature (EU AI Act, Article 50) | owner of this repository 2027-01-18 |

The listening model agreed with 16 of 20 labels (80%). It passed 0 that the labels refuse, and refused 4 that the labels pass. But a person wrote only 1 of these labels without seeing the answer of an AI first. So this mostly shows how two AIs agree, and not yet that a person can trust the listening model. 20 recordings are few, so this is only a first look.

## Decision

**go with conditions**: red rows, each with an owner and a date: AI-content marking.

## Known risks

1. **The labels are not independent.** Only 1 of 20 was written without the suggestion of an AI. Before real people get the recordings, one person should listen to some of them alone.
2. **The listening model gives false alarms.** It refused 4 recordings that the labels pass. This costs only repairs, and no wrong recording was found among the accepted ones.
3. **The start is the price.** 72% of the cost is start, loading, waiting and the interrupted Job. Put many texts into one Job.
4. **The mark is only one layer.** Who saves a file again can lose it. The EU's code of practice asks the makers of AI systems for a signature and mostly for a second, hidden mark.
5. **One voice and one language.** Nothing here says how another voice or another language would do.
