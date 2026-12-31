<p align="center">
  <img src="../images/module-4-cover.png" alt="Module 4, Make it production-ready: Evaluation, Observability and Production. Measure, improve, understand, decide: a golden set and a quality baseline, optional style fine-tuning with a regression gate, run tracing, an SLO and a go/no-go call. You ship the capstone brief" width="100%">
</p>

# Module 4: Evaluation, Observability and Production

Welcome to Module 4 of Production AI Agents for Generative Media! This week we make it production-ready: measure how good your assets are, optionally tune the model for a consistent style, see what each record cost and why it took that long, and decide whether the factory is ready to ship.

Measure → Improve → Understand → Decide

## Start here

| Lesson | What to open | What you take away |
|---|---|---|
| 4.1 · Evaluating Media Quality | [Open the notebook](code/nb-media-quality.ipynb) on your laptop. It includes saved pictures and judge verdicts from Module 3. | Your agreement with the filmed checkpoint on its original brief and a separate sample’s pass rate. Optional fresh reviews measure agreement on content and reference style. |
| 4.2 · Fine-Tuning for Consistent Style (optional) | Inspect four before-and-after pairs from a Spot H100 that trained a style adapter. [Open the notebook](code/nb-style-tuning.ipynb) · [Run your own experiment](02-fine-tune-style.md) | Decide whether the style gain is worth shipping. The recorded adapter changed every picture, missed requested details and used 29% more rendering time against a 20% limit. |
| 4.3 · Tracing Runs with MLflow | [Open the notebook](code/nb-tracing-mlflow.ipynb) to trace a Module 3 run in your own MLflow on a CPU Devlab or your laptop. | Measure success rate, p95 time per asset and cost per accepted asset. |
| 4.4 · Production Readiness and Go/No-Go | [Open the notebook](code/nb-production-readiness.ipynb) with your run folder and, if available, its MLflow metrics. | Check your SLO, complete the readiness checklist and draft the release decision in your capstone brief. |

The examples build on [GPU cost measurements in 1.5](../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md), [the 2.4 image judge](../02-multi-agent-media-workflows/04-judge-loop.md) and [batch run limits in 3.4](../03-batch-media-generation-at-scale/04-run-limits.md). For 4.3 and 4.4, use your Homework 3 run or the included [small fixture](data/README.md). A Homework 3 run keeps `summary.json` and judge `reviews/` on your laptop, and each Job group's `cards/` and `metrics_batch.json` in your bucket.

The bundled 4.1 and 4.2 walkthroughs run locally. Fresh judge calls in 4.1 use Token Factory credits. Optional fresh training in 4.2 launches a paid Spot GPU Job. Set a timeout on each Job and stop your Endpoints when you finish. If you choose a Devlab for 4.3, follow the cleanup steps in its [lesson guide](03-tracing-mlflow.md).

<p align="center">
  <img src="../images/diagram-evals-tracing-slo.png" alt="Module 4: a golden set and a quality baseline, a trace with cost and time per record, and an SLO with a go/no-go call" width="100%">
</p>

## What you will learn

By the end of this module, you will be able to:

* Extend the 2.4 rubric with a style check, build a golden set with human labels, compare the judge's verdicts with those labels, and set a quality baseline for a run
* Optional: train a LoRA for a consistent style and keep it only if it passes a regression gate on style, prompt adherence and cost
* Trace a media-generation run with MLflow and compute success rate, p95 time per asset and cost per accepted asset
* Set a per-run SLO, check a run against it, review interruption recovery, safety, permissions, model licences and AI-content marking, and make a go/no-go call

Each lesson saves its results under `runs/04-evaluation-observability-production/<run_id>/`. Lesson 4.1 writes `labels.csv` and `evals.json`. Lesson 4.2 writes the adapter decision to `gate.json`. You can go straight from 4.1 to 4.3.

Lesson 4.3 writes `trace_metrics.json`. Its optional live judge adds reviews for pictures that have none. Lesson 4.4 uses your run metrics and judge agreement to produce `slo.md`, `readiness.md` and a draft of your capstone brief.

## Lessons

* [4.1 Evaluating Media Quality](01-evaluating-media-quality.md)
* [4.2 Fine-Tuning for Consistent Style (Optional)](02-fine-tune-style.md)
* [4.3 Tracing Runs with MLflow](03-tracing-mlflow.md) · [Video](https://youtu.be/yv2raARlE68)
* [4.4 Production Readiness and Go/No-Go](04-production-readiness.md) · [Video](https://youtu.be/G7vDChY0egE)

## Capstone Step

Module 4 has no homework. Apply it in your capstone: a golden set with human labels and a quality baseline (4.1), and an SLO with a pass/fail check, the readiness checklist and your go/no-go call (4.4). The capstone brief is published with this module. See [projects](../projects).

## Module structure

One page per lesson at the module root, lesson code in `code/`, and example pictures in `data/`. 4.3 and 4.4 add a
small fake run in `data/` and the reference run's filled outputs in `examples/`.

```text
04-evaluation-observability-production/
├── README.md                       # lessons index
├── 01-evaluating-media-quality.md
├── 02-fine-tune-style.md
├── 03-tracing-mlflow.md
├── 04-production-readiness.md
├── data/quality/                   # frozen pictures and judge decisions (4.1)
├── data/style/                     # training images and recorded comparison (4.2)
├── data/m3-fake/                   # fixture run folder (4.3, 4.4)
├── examples/m3-reference-run/      # filled outputs of the reference run (4.3, 4.4)
└── code/                           # lesson code; code/devlab/ starts your MLflow (4.3)
```

# Community Notes

Did you take notes? You can share them here:

* Add your notes here!
