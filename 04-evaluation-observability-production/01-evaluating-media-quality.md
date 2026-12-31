---
prev_url: ../03-batch-media-generation-at-scale/04-run-limits.md
next_url: 02-fine-tune-style.md
---
# 4.1 Evaluating Media Quality

A Spot Job has drawn its first five pictures. **Would you trust an automated judge to decide whether the batch should continue?** Make your own decision under the checkpoint’s original rule, then see where the judge agreed. Score content and a new style separately. A separate set of pictures will give you a run’s quality baseline.

Open the [quality notebook](code/nb-media-quality.ipynb) in JupyterLab with the course Python environment. From the course repository root:

```bash
uv run --extra notebooks jupyter lab 04-evaluation-observability-production/code/nb-media-quality.ipynb
```

The notebook runs with the module's `code/` directory as its working directory. Its first cell prints "5 fixed pictures to label. 5 different pictures for the baseline." The default walkthrough uses ten saved images and their recorded reviews. You can finish the original-brief evaluation locally without a GPU, a bucket or an API key.

## Fix the pictures and the questions

The [Module 2 picture judge](../02-multi-agent-media-workflows/04-judge-loop.md) compares an image to its brief. Assemble a **golden set** by freezing the briefs, the exact pictures and your own verdicts. For each of the five golden pictures:

1. Read the original brief and inspect the image at full size. Use the filmed checkpoint’s decision rule: PASS only when everything under **Must show** is clearly visible and nothing under **Must not show** appears. Record that original-brief decision independently.
2. For the separate content check, judge only the requested subject, scene and exclusions. Ignore instructions about colors, medium or art style. Record `PASS` or `RETRY` and what you saw.
3. Place the [style reference](data/style/reference.png) beside it. Would the cut-paper shapes, limited palette and paper texture belong in the same series? Use only the reference for this style verdict, even if the brief asks for a different style. This art direction was introduced after the images were generated. A style mismatch says nothing about whether the original Job did its job.
4. Save your decisions in `labels.csv` **before** revealing the judge. A blank field means you have not labelled that criterion. Each picture’s saved verdict and reason appear after you have entered its `original_brief` label.

## Check the judge before trusting it

The filmed 3.4 checkpoint reviewed these exact five PNGs with the same Must show / Must not show rule you used. Compare your original-brief labels to those verdicts. The notebook also shows how an earlier 3.3 judge rated the same PNGs under a different, scored rubric. Only the matching checkpoint rule contributes to the offline agreement rate. The optional fresh judge lets you measure agreement on content and reference style separately.

**Agreement** is the number of human–judge matches divided by the number of pictures both actually scored. Inspect both kinds of disagreement. A human PASS and a judge RETRY can waste GPU time on an unnecessary redraw. A human RETRY and a judge PASS can send a faulty picture to a customer. If every human label has the same verdict, add examples of the other outcome before trusting the agreement rate.

## Measure a run

Use five **different** pictures from the filmed 3.3 all-25 Job for the **baseline pass rate**. The numerator is the number of pictures that passed. The denominator is the number with a scorable judge verdict in this sample. This answers a different question from agreement. A zero pass rate can come from an unsuitable generator, an overstrict judge or both. Inspect the disagreements before choosing what to change.

The optional fresh-review cell sends the reference, the candidate and the brief to the pinned vision model. The answer separates content and style and gives a reason for each. Overall PASS requires both. Until reviews exist, the new style and combined rates display as unavailable. Fresh reviews use your Token Factory credits. Set `NEBIUS_API_KEY` in your environment or Module 2's `code/.env`.

## Practice with your own run

- To report the original-brief pass rate from Homework 3, set `homework_summary` to your `summary.json`. It must contain observed counts for `accepted_illustrations` and `reviewed_illustrations`. Aggregate counts alone cannot measure agreement.
- To calibrate a judge for your own product, copy the [briefs manifest](data/quality/briefs.csv) to a new directory. Give each picture a unique ID, a path and its real brief. Mark the pictures you will label as `golden` and a separate run sample as `sample`. Point `data` at that directory, choose a reference image and a fresh `run_name`. The two splits must have different pictures. You may omit the historical review files when using the fresh judge.
- Keep `labels.csv` and `evals.json` in `runs/04-evaluation-observability-production/<run_name>/`. For readiness, report agreement only where the human and judge used the same criteria, alongside the judge version, coverage and a concrete disagreement. For a style change, [4.2](02-fine-tune-style.md) tests whether training improves style while preserving the original brief.

<!-- nav:start -->
[← Previous: 3.4 Keeping Batch Runs Within Limits](../03-batch-media-generation-at-scale/04-run-limits.md) · [Next: 4.2 Fine-Tuning for Consistent Style (Optional) →](02-fine-tune-style.md)
<!-- nav:end -->
