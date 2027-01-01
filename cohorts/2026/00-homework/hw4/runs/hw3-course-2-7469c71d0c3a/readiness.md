# Readiness review: hw3-course-2-7469c71d0c3a

| # | Row | Question | Status | Evidence | Owner | Date (if red) |
|---|---|---|---|---|---|---|
| 1 | Interruption recovery | Does a stopped run go on without doing finished work again? | green | resumed after 10 pictures; regenerated_count = 0 (`hw3/runs/hw3-course-2-7469c71d0c3a/summary.json`) |  |  |
| 2 | Safety | What stops a wrong picture? | green | The judge `zai-org/GLM-5.3-Flash` looks at every picture. Only `PASS` counts as accepted, all others are not delivered |  |  |
| 3 | Permissions | Can a mistake spend too much, or show a key? | green | At most $3 and 60 minutes for a run, 15 minutes for a Job, no start above $3 per GPU hour. Keys are only in `.env`. `secrets_scan.json`: clean |  |  |
| 4 | Model licences | May we use every model for this? | green | For learning: yes. Sana (apache-2.0) says research only, so a commercial product needs another picture model. GLM-5.3-Flash is MIT. Read on 2027-01-01 |  |  |
| 5 | AI-content marking | Are the pictures marked as made by AI? | **red** | No mark in the files of this run (EU AI Act, Article 50) | owner of this repository | 2027-01-18 |

**Judge trust.** The judge agreed with 9 of 10 labels (90%). It passed 1 that the labels refuse, and refused 0 that the labels pass. But a person wrote only 0 of these labels without seeing the answer of an AI first. So this mostly shows how two AIs agree, and not yet that a person can trust the judge. 10 pictures are few, so this is only a first look.

**Decision**, using the rule in `slo.md`: **no-go**, because the SLO failed: fix the run, or change the target and say why.
