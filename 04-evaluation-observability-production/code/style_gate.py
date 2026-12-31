"""Check paired Sana renders for a change, then use human marks to assess that change."""

import csv
import hashlib
import json
import math
from pathlib import Path

SCORES = ("base_style", "base_brief", "tuned_style", "tuned_brief")


def find_comparison(run_dir, bundled):
    """Use a student's fetched results in preference to the recorded example."""
    if any((run_dir / name).exists() for name in ("heldout.json", "timings.json", "base", "tuned")):
        return run_dir
    return bundled if (bundled / "timings.json").is_file() else run_dir


def recorded_review(evidence, bundled, cases, reference):
    """Show the course review only for the pictures, briefs and style reference it describes."""
    receipt = bundled / "validation.json"
    manifest = bundled / "heldout.json"
    if evidence != bundled or not receipt.is_file() or not manifest.is_file():
        return None
    review = json.loads(receipt.read_text())
    if not review.get("pair_notes") or json.loads(manifest.read_text()) != cases:
        return None
    if not reference.is_file() or hashlib.sha256(reference.read_bytes()).hexdigest() != review.get(
        "reference_sha256"
    ):
        return None
    for case in cases:
        key = case["id"]
        for version in ("base", "tuned"):
            path = evidence / version / f"{key}.png"
            expected = review.get("png_sha256", {}).get(key, {}).get(version)
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                return None
    return review


def comparison_fingerprint(evidence, cases, reference):
    ids = [case["id"] for case in cases]
    if (
        not ids
        or len(ids) != len(set(ids))
        or any(not key or Path(key).name != key or key in {".", ".."} for key in ids)
    ):
        raise ValueError("Each held-out brief needs its own nonempty file-safe ID.")
    inputs = [reference, evidence / "heldout.json", evidence / "timings.json"]
    inputs.extend(evidence / version / f"{key}.png" for version in ("base", "tuned") for key in ids)
    fingerprint = hashlib.sha256(json.dumps([evidence.name, cases], sort_keys=True).encode())
    for path in inputs:
        if not path.is_file():
            return None
        fingerprint.update(hashlib.sha256(path.read_bytes()).digest())
    return fingerprint.hexdigest()


def identical_pairs(evidence, ids):
    """IDs whose base and tuned PNGs have exactly the same bytes."""
    return [
        key
        for key in ids
        if (evidence / "base" / f"{key}.png").read_bytes()
        == (evidence / "tuned" / f"{key}.png").read_bytes()
    ]


def prepare_scores(run_dir, cases, evidence, reference):
    """Start a new sheet only for a complete set of pictures, preserve previous marks."""
    run_dir.mkdir(parents=True, exist_ok=True)
    identity = comparison_fingerprint(evidence, cases, reference)
    ids = [case["id"] for case in cases]
    if identity is None or identical_pairs(evidence, ids) == ids:
        return None
    path = run_dir / "scores" / identity / "style_scores.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=["id", *SCORES])
            writer.writeheader()
            writer.writerows({"id": case["id"]} for case in cases)
    return path


def evaluate_style(run_dir, cases, max_cost_ratio, gpu_usd_per_hour=None, *, evidence, reference):
    """Use measured timing, paired pictures and any completed visual scores."""
    if not math.isfinite(max_cost_ratio) or max_cost_ratio <= 0:
        raise ValueError("The maximum rendering cost ratio must be positive and finite.")
    if gpu_usd_per_hour is not None and (
        not math.isfinite(gpu_usd_per_hour) or gpu_usd_per_hour <= 0
    ):
        raise ValueError("Enter a positive hourly GPU quote or leave it as None.")

    ids = [case["id"] for case in cases]
    identity = comparison_fingerprint(evidence, cases, reference)
    missing = []
    report = {
        "decision": "missing_evidence",
        "heldout_ids": ids,
        "comparison_sha256": identity,
        "evidence_directory": evidence.name,
        "max_render_cost_ratio": max_cost_ratio,
        "missing": missing,
    }
    manifest = evidence / "heldout.json"
    if not manifest.exists() or json.loads(manifest.read_text()) != cases:
        missing.append("The Job's heldout.json must match the evaluation prompts and seeds.")
    for version in ("base", "tuned"):
        absent = [key for key in ids if not (evidence / version / f"{key}.png").is_file()]
        if absent:
            missing.append(f"Missing {version} images: {', '.join(absent)}")

    path = evidence / "timings.json"
    timings = json.loads(path.read_text()) if path.exists() else {}
    if timings.get("ids") != ids:
        missing.append("The timing report must cover the same held-out IDs in the same order.")
    for name in ("base_seconds", "tuned_seconds", "train_seconds"):
        value = timings.get(name)
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            missing.append(f"Need positive measured {name} in timings.json.")
    if identity is None and not reference.is_file():
        missing.append("The style reference is missing.")
    if missing:
        return report

    same = identical_pairs(evidence, ids)
    cost_ratio = timings["tuned_seconds"] / timings["base_seconds"]
    checks = {
        "changed_at_least_one_picture": len(same) < len(ids),
        "within_render_cost_limit": cost_ratio <= max_cost_ratio,
    }
    report.update(
        identical_pair_ids=same,
        checks=checks,
        render_cost_ratio=cost_ratio,
        cost_basis="Generation time at the same hourly GPU price; excludes model load and storage.",
        train_seconds=timings["train_seconds"],
        base_seconds=timings["base_seconds"],
        tuned_seconds=timings["tuned_seconds"],
    )
    if gpu_usd_per_hour is not None:
        report["gpu_usd_per_hour"] = gpu_usd_per_hour
        report["estimated_gpu_usd"] = {
            step: timings[f"{step}_seconds"] * gpu_usd_per_hour / 3600
            for step in ("train", "base", "tuned")
        }
    if not checks["changed_at_least_one_picture"]:
        report.update(
            decision="reject",
            reason=f"All {len(ids)} base/tuned PNG pairs are byte-identical. "
            "The adapter changed none of the held-out pictures, so it cannot improve their style.",
        )
        return report

    if not checks["within_render_cost_limit"]:
        report.update(
            decision="reject",
            reason=f"Rendering used {cost_ratio:.3f}× the base GPU time, "
            f"above the {max_cost_ratio:.2f}× release limit.",
        )

    path = run_dir / "scores" / identity / "style_scores.csv" if identity else None
    rows = []
    if path is not None and path.is_file():
        with path.open(newline="") as source:
            rows = list(csv.DictReader(source))
    missing_scores = []
    if sorted(row.get("id", "") for row in rows) != sorted(ids):
        missing_scores.append("The score sheet needs one row per held-out ID.")
    scores = {}
    for row in rows:
        values = {name: (row.get(name) or "").strip().lower() for name in SCORES}
        blanks = [name for name, value in values.items() if value not in {"yes", "no"}]
        if blanks:
            missing_scores.append(f"{row.get('id', '?')} needs yes/no for {', '.join(blanks)}.")
        scores[row.get("id")] = {name: value == "yes" for name, value in values.items()}

    if missing_scores:
        if report["decision"] == "reject":
            report["unscored"] = missing_scores
        else:
            missing.extend(missing_scores)
        return report

    totals = {name: sum(row[name] for row in scores.values()) for name in SCORES}
    usable = {
        version: sum(row[f"{version}_style"] and row[f"{version}_brief"] for row in scores.values())
        for version in ("base", "tuned")
    }
    lost_briefs = [
        key for key in ids if scores[key]["base_brief"] and not scores[key]["tuned_brief"]
    ]
    checks.update(
        more_style_matches=totals["tuned_style"] > totals["base_style"],
        kept_briefs=not lost_briefs,
        has_usable_tuned_picture=usable["tuned"] > 0,
    )
    report.update(
        decision="keep" if all(checks.values()) else "reject",
        yes_counts=totals,
        usable_pictures=usable,
        lost_briefs=lost_briefs,
    )
    return report
