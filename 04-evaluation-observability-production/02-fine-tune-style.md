---
prev_url: 01-evaluating-media-quality.md
next_url: 03-tracing-mlflow.md
---

# 4.2 Fine-Tuning for Consistent Style (Optional)

Would you change your production image model for a better-looking picture? A telescope that matches the art direction still fails the order if its tripod is missing. In this lesson you train a small set of extra weights called a **LoRA adapter**, switch those weights on and off, and decide whether to keep them. The original model stays available as your baseline.

Start with the [style comparison notebook](code/nb-style-tuning.ipynb). It includes the original illustrations, four held-out briefs, and eight PNGs with timings from a real Spot Job. Run the notebook locally to inspect the pairs and reproduce the decision. A fresh training run requires a paid GPU Job. From the course repository root:

```bash
uv run --extra notebooks jupyter lab 04-evaluation-observability-production/code/nb-style-tuning.ipynb
```

## Set the rule before looking at the pictures

Open the [cream, navy, rust and ochre teapot illustration](data/style/reference.png). It defines what “course cut-paper style” looks like. The training images show other objects. Keep the four test briefs, seeds and the style reference out of training. For each test brief, the base and tuned models get exactly the same prompt and seed. [Training illustrations and held-out briefs](data/style/)

Give each output two independent yes/no marks:

| Check | What earns a yes? |
|---|---|
| Style | The bold, cut-paper silhouettes, flat palette and cream background match the reference. |
| Brief | The requested object and its details are present, with no lettering or signature. For the telescope, look for a three-legged tripod. |

Before the Job, choose the most extra **rendering cost** you would pay. The notebook starts with a policy of at most 20% above the base. Both versions use the same GPU in the same Job. At one hourly rate, comparing the time spent generating the same four pictures gives the rendering cost ratio. Training is a separate, one-time expense.

## Decide whether to keep the adapter

The notebook opens the recorded comparison unless you have fetched your own run. One Spot H100 trained the adapter in full precision (FP32). All 120 training steps had finite loss values, the saved adapter contained a weight update, and all four held-out pictures changed. [Recorded run evidence](data/style/example-run/)

| Pair | What to inspect |
|---|---|
| Telescope | Count the three tripod legs in both versions. The tuned tube has simpler highlights, though it still looks shaded compared with the reference teapot. |
| Watering can | Both cans have a long spout and a small loop. The tuned version also has a large handle that opens into a floating arc. |
| Mittens | The tuned pair has broader shapes and fewer markings, the clearest move toward the reference. Both pictures omit the cord joining the mittens. |
| Steam train | Both have a smokestack. Count five visible wheels despite the request for three, and inspect the signature-like mark in the lower-right corner of each picture. |

**Keep the base model for this workload.** The visual gains were uneven, and neither the mittens nor the train recovered the missing brief details. After warm-up, rendering the four briefs took 2.577 seconds with the base model and 3.324 seconds with the adapter. At the same hourly rate, that is about **29% more rendering cost**, above the 20% limit. That measurement alone settles the release decision even if reviewers disagree about the style. [Recorded timings](data/style/example-run/timings.json)

For your own run, use the notebook's score sheet to record which pictures pass style and brief. To keep an adapter, more pictures must match the reference style, every brief passed by the base must still pass, at least one tuned picture must pass both checks, and rendering must stay within the limit. The decision cell writes `gate.json` in your run folder. Four briefs test these four requests. Add representative cases before drawing a conclusion about a larger workload.

## Train and render on one Spot GPU

The recipe uses the same pinned Sana image model as the course. Read the model card and its intended-use notes before supplying your own data or adapting this exercise for a product. Check that you can use every training image for this purpose. [Pinned Sana model card](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers/blob/ac0da2ff55fbe434795be0dce883042e4d49e2fc/README.md)

Use the Nebius CLI account, project, bucket and object-storage credentials you set up for your GPU Jobs. Choose a container registry tag that you can push and that your Job can pull. Build the image **from the course repository root**:

```bash
export IMAGE=your-registry/your-project/sana-style:course-v1
docker buildx build --platform linux/amd64 \
  -f 04-evaluation-observability-production/code/Dockerfile.style \
  -t "$IMAGE" --push .
```

Use a new run name for each training attempt. Set the same run name in the notebook and terminal. First check the project, bucket visibility and Job configuration. The first upload exercises write permission. The dry run does not launch a GPU. To enforce a maximum hourly rate, add `--spot-pricing-policy-id ID` with your H100 policy to both submit commands. Otherwise the Job follows the current Spot price. A Job can pull from Nebius Container Registry in its own project. For a private registry that requires credentials, add `--registry-secret NAME` to both submit commands, using the name of the MysteryBox secret for that registry. [Nebius Job image access](https://docs.nebius.com/serverless/jobs/create)

```bash
cd 04-evaluation-observability-production/code
export BUCKET=your-course-bucket
export RUN_ID=style-01
uv run python style_job.py submit --bucket "$BUCKET" --image "$IMAGE" --run-id "$RUN_ID" --dry-run
```

Check the Spot rate for that project. When you are ready, submit **one Spot H100 Job with a one-hour timeout**:

```bash
uv run python style_job.py submit --bucket "$BUCKET" --image "$IMAGE" --run-id "$RUN_ID"
```

The Job runs the Sana LoRA trainer in FP32 and checks its saved weights before rendering. A zero-update adapter stops the Job at that check. After this check passes, it renders the held-out briefs with the base model and with the adapter, and saves both sets of pictures and the elapsed times. Follow the Job ID in the Nebius Jobs console. A successful Job exits by itself. If you stop the experiment early, cancel the Job in the console. After it completes, fetch the evidence into the folder the notebook reads:

```bash
uv run python style_job.py fetch --bucket "$BUCKET" --run-id "$RUN_ID" \
  --out "../../runs/04-evaluation-observability-production/$RUN_ID"
```

Reopen the notebook with your run name. For changed pairs, save your marks in the `style_scores.csv` it prints and rerun the decision cell. Enter the observed GPU quote if you want estimates for the measured training and rendering stages. Startup, model loading outside those stages, storage and transfer can add to your bill.

**Practice.** Find one test case where style and brief could score differently. Record what you saw. If you change the training data, keep the same held-out cases and policy for the next comparison. In 4.3 you can inspect where individual images in a batch spent time and money.

<!-- nav:start -->
[← Previous: 4.1 Evaluating Media Quality](01-evaluating-media-quality.md) · [Next: 4.3 Tracing Runs with MLflow](03-tracing-mlflow.md)
<!-- nav:end -->
