# SLO check: hw3-voice-course-2-079365462d17

<!-- slo-check:start -->

Source: `events.jsonl and summary.json of all voice runs`

| Target | Threshold | Actual | Result | Why this target |
|---|---|---|---|---|
| Success rate | >= 0.9 | 0.995 | PASS | Below 9 of 10, a person has to listen to more than 20 of 200 recordings. |
| p95 time per asset (s) | <= 10 | 1.835 | PASS | At 10 s for each text, one GPU makes more than 300 texts in an hour. |
| Cost per accepted asset ($) | <= 0.0075 | 0.005519 | PASS | The budget is $1.50 for 200 recordings, with the start of the Jobs. |

**SLO: PASS**

Evidence for `readiness.md`:

- Interruption recovery: green: resumed after 20 recordings; regenerated_count = 0 (`hw3-voice-course-b7f38ec2977e/summary.json`)
- Safety: green: A second model listens to each recording and never sees the text. Only `PASS` gets a video. Not accepted: naive-bayes-3
- Permissions: green: At most $1.50 and 45 minutes for a run, no start above $3 per GPU hour. 14 text files looked at, keys found: none
- Model licences: green: Kokoro-82M and Whisper small.en: Apache 2.0. The pictures are drawn by code. Read on 2027-01-01
- AI-content marking: red: With a mark: 0 of 206 recordings, 0 of 199 videos, 0 of 5 example files. Metadata of the IPTC, without a signature (EU AI Act, Article 50)

<!-- slo-check:end -->

## Go / no-go decision

**go with conditions**: red rows, each with an owner and a date: AI-content marking.
