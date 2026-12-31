"""One GPU Job trains a Sana adapter and renders the same briefs with and without it."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

STYLE = "in the course cut-paper style"
TRAINING_STEPS = 120
ADAPTER = "pytorch_lora_weights.safetensors"


def heldout_cases(path):
    cases = json.loads(path.read_text())
    ids = set()
    if not isinstance(cases, list) or not cases:
        raise ValueError("Provide at least one held-out brief.")
    for case in cases:
        name = case["id"]
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", name) or name in ids:
            raise ValueError(f"Invalid or duplicate held-out ID: {name}")
        if STYLE not in case["prompt"] or type(case["seed"]) is not int:
            raise ValueError(f"{name} needs a fixed integer seed and the course style phrase.")
        ids.add(name)
    return cases


def train(model_dir, dataset, output):
    # The upstream trainer reads the local imagefolder and its per-image captions.
    # Load the course's fp16 weight files, then train in FP32 to avoid overflow.
    # fmt: off
    subprocess.run([
        sys.executable, "/app/train_dreambooth_lora_sana.py",
        "--pretrained_model_name_or_path", str(model_dir),
        "--variant", "fp16",
        "--dataset_name", str(dataset),
        "--image_column", "image",
        "--caption_column", "text",
        "--instance_prompt", STYLE,
        "--output_dir", str(output),
        "--resolution", "512",
        "--center_crop",
        "--rank", "8",
        "--lora_alpha", "8",
        "--train_batch_size", "1",
        "--max_train_steps", str(TRAINING_STEPS),
        "--learning_rate", "0.0001",
        "--lr_scheduler", "constant",
        "--lr_warmup_steps", "0",
        "--mixed_precision", "no",
        "--gradient_checkpointing",
        "--seed", "7",
    ], check=True)
    # fmt: on


def validate_adapter(path):
    import torch
    from safetensors.torch import load_file

    weights = load_file(path)
    for name, weight in weights.items():
        if not torch.isfinite(weight).all():
            raise ValueError(f"Training produced nonfinite adapter weights in {name}.")

    # A LoRA layer changes the model by B @ A. B starts at zero.
    for name, layer_b in weights.items():
        if name.endswith(".lora_B.weight") and torch.count_nonzero(layer_b):
            layer_a = weights[name.removesuffix(".lora_B.weight") + ".lora_A.weight"]
            if torch.count_nonzero(layer_b.float() @ layer_a.float()):
                return
    raise ValueError("Training produced no change to the base model's weights.")


def render(pipeline, cases, destination, spec):
    import torch

    def draw(case):
        generator = torch.Generator(device="cuda").manual_seed(case["seed"])
        return pipeline(prompt=case["prompt"], generator=generator, **spec.params).images[0]

    destination.mkdir(parents=True, exist_ok=True)
    draw(cases[0])  # Warm up both configurations before timing.
    torch.cuda.synchronize()
    seconds = {}
    for case in cases:
        start = perf_counter()
        image = draw(case)
        torch.cuda.synchronize()
        seconds[case["id"]] = perf_counter() - start
        image.save(destination / f"{case['id']}.png", format="PNG")
    return seconds


def run(run_folder):
    from huggingface_hub import snapshot_download

    from common import load_pipeline
    from models import SANA

    cases = heldout_cases(run_folder / "heldout.json")
    # Give all trainer components the same immutable snapshot, including its tokenizer.
    model_dir = snapshot_download(
        SANA.model,
        revision=SANA.model_revision,
        allow_patterns=["*.json", "*.txt", "*.model", "*fp16*.safetensors", "*.jinja"],
    )
    with tempfile.TemporaryDirectory() as work:
        train_dir = Path(work) / "train"
        output = Path(work) / "adapter"
        shutil.copytree(run_folder / "train", train_dir, copy_function=shutil.copyfile)
        start = perf_counter()
        train(model_dir, train_dir, output)
        train_seconds = perf_counter() - start
        validate_adapter(output / ADAPTER)

        # The bucket mount supports simple writes. Keep trainer checkpoints on local disk.
        (run_folder / "adapter").mkdir(exist_ok=True)
        shutil.copyfile(output / ADAPTER, run_folder / "adapter" / ADAPTER)
        pipeline = load_pipeline(SANA.with_overrides(model=model_dir, model_revision=None))
        base = render(pipeline, cases, run_folder / "base", SANA)
        pipeline.load_lora_weights(str(output), weight_name=ADAPTER)
        tuned = render(pipeline, cases, run_folder / "tuned", SANA)

    timings = {
        "model": SANA.model,
        "revision": SANA.model_revision,
        "training_steps": TRAINING_STEPS,
        "ids": [case["id"] for case in cases],
        "train_seconds": train_seconds,
        "base_seconds": sum(base.values()),
        "tuned_seconds": sum(tuned.values()),
        "render_seconds": {"base": base, "tuned": tuned},
    }
    # This file marks a complete comparison; partial Jobs may still have PNGs.
    (run_folder / "timings.json").write_text(json.dumps(timings, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_folder", type=Path)
    run(parser.parse_args().run_folder)
