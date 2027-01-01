# SLO check: hw3-course-2-7469c71d0c3a

<!-- slo-check:start -->

Source: `trace_metrics.json (MLflow traces)`

| Target | Threshold | Actual | Result | Why this target |
|---|---|---|---|---|
| Success rate | >= 0.9 | 0.51 | **FAIL** | Only judge-accepted assets count, so this also guards quality. Below 9 in 10, a 1,000-record run leaves 100+ records to fix by hand. |
| p95 time per asset (s) | <= 60 | 0.951 | PASS | At 60 s per asset, 10 parallel workers finish a 1,000-record run in under 2 hours. |
| Cost per accepted asset ($) | <= 0.012 | 0.016383 | **FAIL** | The budget allows $12 per 1,000 accepted cards, start-up cost included. |

**SLO: FAIL (2 of 3 targets missed)**

Evidence for `readiness.md`:

- Judge coverage: 200 of 200 pictures reviewed
- Recovery: green: resumed after 10 pictures; regenerated_count = 0
- Permissions (secrets part only; budgets and key scopes are yours to state): green: secrets scan clean (407 files)

<!-- slo-check:end -->

## Go / no-go decision

**no-go**: the SLO failed: fix the run, or change the target and say why.
