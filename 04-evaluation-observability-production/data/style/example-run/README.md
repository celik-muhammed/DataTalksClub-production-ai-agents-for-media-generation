# The H100 style comparison

One Spot H100 trained a Sana style adapter on 12 course illustrations. The Job then rendered four held-out requests twice, with the same prompt and seed for each pair. The training log recorded a finite loss at all 120 steps. All 120 adapter B matrices, which started at zero, contained nonzero values after training. All four output pairs changed.

| What to inspect | What happened in this run |
|---|---|
| Telescope on a three-legged tripod | Both versions show three legs. The tuned tube still has a polished, shaded look. |
| Watering can with a long spout and a loop handle | Both have the spout and a small loop. The tuned picture introduces a break in the large overhead handle. |
| Mittens joined by a cord | The tuned shapes are simpler and closer to the reference. Both pictures omit the cord. |
| Steam train with a smokestack, three visible wheels and no signature | Both have a smokestack, five wheels and a signature-like mark in the lower-right corner. |

**Keep the base model for this workload.** The visual gains were uneven, and using the adapter exceeded the 20% rendering-cost limit chosen before the comparison. The table records the time spent on this set.

| Measurement | Result |
|---|---:|
| Training command, including setup inside the trainer | 48.78 s |
| Four base renders after warm-up | 2.577 s |
| Four adapter renders after warm-up | 3.324 s |
| Adapter rendering time divided by base rendering time | 1.290× |
| Job creation to completion | 7 min 30 s |

At the launch quote of $2.339 per GPU-hour, the full Job window gives a compute estimate of **$0.29**. Training is a one-time cost. The decision compares the recurring cost of rendering the same four requests at the same GPU rate.

The PNGs, `heldout.json` and `timings.json` came directly from the Job. `validation.json` includes the Job timestamps, checks of the training log and adapter weights, hashes of the images, and the course’s visual observations. Students can enter their own style and brief scores in the notebook.
