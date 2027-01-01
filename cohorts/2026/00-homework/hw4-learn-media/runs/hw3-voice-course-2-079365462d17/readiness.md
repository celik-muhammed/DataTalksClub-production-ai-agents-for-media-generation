# Readiness review: hw3-voice-course-2-079365462d17

| # | Row | Question | Status | Evidence | Owner | Date (if red) |
|---|---|---|---|---|---|---|
| 1 | Interruption recovery | Does a stopped run go on without doing finished work again? | green | resumed after 20 recordings; regenerated_count = 0 (`hw3-voice-course-b7f38ec2977e/summary.json`) |  |  |
| 2 | Safety | What stops a wrong recording? | green | A second model listens to each recording and never sees the text. Only `PASS` gets a video. Not accepted: naive-bayes-3 |  |  |
| 3 | Permissions | Can a mistake spend too much, or show a key? | green | At most $1.50 and 45 minutes for a run, no start above $3 per GPU hour. 14 text files looked at, keys found: none |  |  |
| 4 | Model licences | May we use every model for this? | green | Kokoro-82M and Whisper small.en: Apache 2.0. The pictures are drawn by code. Read on 2027-01-01 |  |  |
| 5 | AI-content marking | Can a program read that an AI made the voice? | **red** | With a mark: 0 of 206 recordings, 0 of 199 videos, 0 of 5 example files. Metadata of the IPTC, without a signature (EU AI Act, Article 50) | owner of this repository | 2027-01-18 |

**Judge trust.** The listening model agreed with 16 of 20 labels (80%). It passed 0 that the labels refuse, and refused 4 that the labels pass. But a person wrote only 1 of these labels without seeing the answer of an AI first. So this mostly shows how two AIs agree, and not yet that a person can trust the listening model. 20 recordings are few, so this is only a first look.

**Decision**, using the rule in `slo.md`: **go with conditions**, because red rows, each with an owner and a date: AI-content marking.
