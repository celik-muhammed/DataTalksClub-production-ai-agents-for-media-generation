# Capstone brief: Christmas pictures at scale (our practice run)

The form of lesson 4.4, filled by code with the run of homework 3. Our three projects can use it as a pattern.

## What the factory does

200 orders for Christmas cards go in: a child and a gift. One picture for each order comes out, drawn by Sana 1.6B on Spot H100 machines. A second model, `zai-org/GLM-5.3-Flash`, looks at each picture before it counts.

## SLO and last result

| Target | Threshold | Last result | Pass? |
|---|---|---|---|
| Success rate | >= 0.9 | 0.51 | **no** |
| p95 time per asset (s) | <= 60 | 0.951 | yes |
| Cost per accepted asset ($) | <= 0.012 | 0.016383 | **no** |

Run `hw3-course-2-7469c71d0c3a`, 200 orders, 2027-01-01, 5 Spot Jobs, whole cost $1.67. Source: `trace_metrics.json`.

## Readiness checklist status

| Row | Status | Evidence | Owner and date (if red) |
|---|---|---|---|
| Interruption recovery | green | resumed after 10 pictures; regenerated_count = 0 (`hw3/runs/hw3-course-2-7469c71d0c3a/summary.json`) |  |
| Safety | green | The judge `zai-org/GLM-5.3-Flash` looks at every picture. Only `PASS` counts as accepted, all others are not delivered |  |
| Permissions | green | At most $3 and 60 minutes for a run, 15 minutes for a Job, no start above $3 per GPU hour. Keys are only in `.env`. `secrets_scan.json`: clean |  |
| Model licences | green | For learning: yes. Sana (apache-2.0) says research only, so a commercial product needs another picture model. GLM-5.3-Flash is MIT. Read on 2027-01-01 |  |
| AI-content marking | **red** | No mark in the files of this run (EU AI Act, Article 50) | owner of this repository 2027-01-18 |

The judge agreed with 9 of 10 labels (90%). It passed 1 that the labels refuse, and refused 0 that the labels pass. But a person wrote only 0 of these labels without seeing the answer of an AI first. So this mostly shows how two AIs agree, and not yet that a person can trust the judge. 10 pictures are few, so this is only a first look.

## Decision

**no-go**: the SLO failed: fix the run, or change the target and say why.

## Known risks

1. **Sana does not draw every gift.** 102 of 200 pictures were accepted. `gifts.json` names the gifts that always fail: change their prompt or the model, and do not only draw them again.
2. **The start is the price.** 84% of the cost is start, loading, waiting and the interrupted Job. Put more pictures into each Job.
3. **The judge is not always the same.** 14 of 52 pictures that it saw more than once got different verdicts. Ask it three times and take the majority.
4. **The key for the bucket can do more than it needs.** It belongs to the group `editors`. Give a real product its own, smaller role.
