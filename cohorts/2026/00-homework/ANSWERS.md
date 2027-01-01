# The answers of the three homeworks

> All 17 answers on one page, in the order of the forms. Each one comes from our own run. [`test_answers.py`](test_answers.py)
> calculates them again from the raw times, files and verdicts of the runs. Written by an AI, checked on 1 January 2027.

> [!NOTE]
> The homeworks were due on 11 December (HW1) and 21 December 2026 (HW2 and HW3), see the forms'
> [1](../homework/01-consistent-media-generation-on-serverless-gpus/homework.yaml),
> [2](../homework/02-multi-agent-media-workflows/homework.yaml) and [3](../homework/03-batch-media-generation-at-scale/homework.yaml).
> So this is for practice, and to show how each number was measured. Every question says `answer_type: any`: the form takes any answer, so a full score
> proves nothing. The runs are the proof.

## Homework 1: GPU Media Worker

[Questions](../homework/01-consistent-media-generation-on-serverless-gpus/homework.md) · [our notes](hw1/README.md) ·
proof: [`answers.json`](hw1/runs/20270101T000815Z/answers.json)

| # | Question | Answer | How we know it |
|---|---|---|---|
| 1 | Creative idea, two or three sentences | the text below | |
| 2 | Which model? | Sana 1.6B, `Efficient-Large-Model/Sana_1600M_1024px_diffusers` | the Endpoint named it |
| 3 | Which modality? | **Image** | 10 PNG files |
| 4 | How did you run it? | **Endpoint** | the notebook orders and deletes it |
| 5 | Which GPU? | **L40S** | the order names this machine |
| 6 | Median time per picture, in seconds | **1.84** | the middle of 10 measured times |
| 7 | Cost per picture at N = 1000, in US dollars | **0.000423** | start (193.97 s) shared by 1000, plus 1.84 s, at $0.75 per hour |

Text for question 1:

> I want to generate a cover illustration for each machine-learning topic on my open-source study site, Learn-AI (for example Decision Trees, k-Means and PCA), so learners get a visual hook before they read. I chose this topic because the site already offers sources, explanations and questions but needs consistent visuals, and generating them on a serverless GPU lets me measure what one illustration costs before I scale to every topic. I can reuse the same style and prompt pattern in Homework 3.

What came after it: none of the ten pictures shows its topic correctly (an AI's opinion). So our later project draws with code.

## Homework 2: Media Agent

[Questions](../homework/02-multi-agent-media-workflows/homework.md) · [our notes](hw2/README.md) · proof: [`answers.json`](hw2/answers.json)

| # | Question | Option | What we measured |
|---|---|---|---|
| 1 | How many tool calls did the agent make? | **3** | `start_endpoint`, `generate_image`, `stop_endpoint` |
| 2 | How many images did the Jobs make? | **4** | the agent asked for 6, the limit in the code allowed 4 |
| 3 | What did one image from the Q2 Job cost? | **$0.03** | 210.8 s at $2.07 per hour, divided by 4 = $0.0303 |
| 4 | How many of the 3 images got `PASS`? | **2** | `PASS`, `RETRY`, `PASS` with the short brief |
| 5 | How many of the 15 verdicts match? | **15** | 5 looks at 3 pictures with the full brief |
| 6 | How many reviews are in `card.reviews`? | **2** | both `RETRY`, so no video was made |

## Homework 3: Factory Scale Challenge

[Questions](../homework/03-batch-media-generation-at-scale/homework.md) · [our notes](hw3/README.md) ·
[the notebook](hw3/05-factory-course.ipynb) · proof: [`summary.json`](hw3/runs/hw3-course-2-7469c71d0c3a/summary.json),
[`evidence.json`](hw3/runs/hw3-course-2-7469c71d0c3a/evidence.json)

| # | Question | Answer | Calculated again from the raw data |
|---|---|---|---|
| 1 | Minutes from the first Job to the end | **19.7** | the last Job ended after 17.44 minutes, then the judge looked at 10 more pictures |
| 2 | Most Spot Jobs at the same time | **4** | start and end of the 5 Jobs |
| 3 | Cost with recovery and reviews, in US dollars | **1.5512** | 2,213 s of 5 Jobs at $2.50 per hour = $1.5366, plus $0.0146 for 20 reviews |
| 4 | Saved pictures that were drawn again | **0** | 10 were saved before the cancel. The next Job got and drew exactly the other 40 |

These are the newest runs. The runs before gave nearly the same: 1.86 s and $0.000428 for homework 1, the same six answers for homework 2, and 20.62 minutes,
4 Jobs, $1.5486 and 0 with the same 200 picture files for homework 3. All costs are estimates: time multiplied by the price of that day.

## What only you can fill in

The forms also ask for these. We did not measure them, so nothing is written here for you:

- the link to your work: `https://github.com/celik-muhammed/DataTalksClub-production-ai-agents-for-media-generation/tree/homework/cohorts/2026/00-homework`
- hours for the lectures and hours for the homework
- your FAQ contribution, if you made one
- links to your public posts, at most 7
