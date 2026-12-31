"""Review saved pictures against their briefs and a reference illustration."""

import base64
import csv
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

VERDICTS = {"PASS", "RETRY"}
MODEL = "google/gemma-3-27b-it"
CHECKPOINT_RULE = (
    "Review the illustration against the supplied brief. PASS only if everything "
    "under Must show is clearly visible and nothing under Must not show appears. "
    "Otherwise RETRY, list the problems and suggest a fix for the prompt."
)
RUBRIC = (
    "Image 1 is the style reference. Image 2 is the candidate. "
    "Content: check only the requested subjects, scene and exclusions. "
    "Ignore all art direction in the brief, including its palette, medium and style. "
    "Style: judge shapes, palette and texture only against image 1. Ignore the reference "
    "subject and the style words in the brief. For each check return PASS "
    "or RETRY. Give one short visual reason for each judgement."
)


class PictureScore(BaseModel):
    content: Literal["PASS", "RETRY"]
    style: Literal["PASS", "RETRY"]
    content_reason: str = Field(min_length=1)
    style_reason: str = Field(min_length=1)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_briefs(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if {r["split"] for r in rows} != {"golden", "sample"}:
        raise ValueError("briefs.csv needs golden and sample rows.")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Each picture needs a unique ID.")
    for row in rows:
        if not row["id"].strip() or not row["brief"].strip():
            raise ValueError("Each row needs an ID and a brief.")
        row["image"] = path.parent / row["image"]
        row["image_sha256"] = digest(row["image"].read_bytes())
    golden = {r["image_sha256"] for r in rows if r["split"] == "golden"}
    if any(r["image_sha256"] in golden for r in rows if r["split"] == "sample"):
        raise ValueError("Use different pictures to calibrate the judge and measure the baseline.")
    return rows


def read_labels(path, golden, reference):
    """Create a blank sheet once. Never infer a human label or overwrite an edited sheet."""
    reference_hash = digest(reference.read_bytes())
    identities = {
        row["id"]: digest(
            (
                row["image_sha256"] + row["brief"] + reference_hash + RUBRIC + CHECKPOINT_RULE
            ).encode()
        )
        for row in golden
    }
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        blanks = {
            key: {
                "id": key,
                "original_brief": "",
                "content": "",
                "style": "",
                "note": "",
                "input_hash": sig,
            }
            for key, sig in identities.items()
        }
        write_labels(path, blanks)
    with path.open(newline="") as stream:
        labels = list(csv.DictReader(stream))
    if len(labels) != len(identities) or {r["id"]: r["input_hash"] for r in labels} != identities:
        raise ValueError("These labels are for different inputs. Choose a new run name.")
    for row in labels:
        for field in ("original_brief", "content", "style"):
            row[field] = row[field].strip().upper()
            if row[field] and row[field] not in VERDICTS:
                raise ValueError(f"{row['id']} {field}: use PASS, RETRY, or leave it blank.")
    return {r["id"]: r for r in labels}


def write_labels(path, labels):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=["id", "original_brief", "content", "style", "note", "input_hash"]
        )
        writer.writeheader()
        writer.writerows(labels.values())
    temporary.replace(path)


def recorded_reviews(path, rows):
    """Load the recorded whole-brief verdict, checking the PNG and the packaged brief."""
    if not path.is_file():
        return {}, None
    doc = json.loads(path.read_text())
    inputs = {row["id"]: row for row in rows}
    reviews = {}
    seen = set()
    for review in doc["reviews"]:
        key = review["id"]
        row = inputs.get(key)
        if (
            key in seen
            or row is None
            or row["image_sha256"] != review["image_sha256"]
            or digest(row["brief"].encode()) != review["brief_sha256"]
        ):
            raise ValueError(
                f"{path.name}: duplicate ID or mismatch with the saved picture/brief: {key}"
            )
        seen.add(key)
        if "decision_rule" in doc:
            receipt = digest(
                row["image"].read_bytes()
                + row["brief"].encode()
                + doc["judge_model"].encode()
                + doc["decision_rule"].encode()
            )
            if receipt != review["receipt_sha256"]:
                raise ValueError(f"{path.name}: the original judge receipt does not match {key}.")
        if review["verdict"] in VERDICTS:
            reviews[key] = {"overall": review["verdict"], "reasons": review["reasons"]}
    source = {key: doc[key] for key in ("run_id", "judge_model", "rubric")}
    if "decision_rule" in doc:
        source["decision_rule"] = doc["decision_rule"]
    return reviews, source


def image_part(path):
    from PIL import Image

    with Image.open(path) as image:
        mime = Image.MIME[image.format]
    data = base64.b64encode(path.read_bytes()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}


def reference_reviews(rows, reference, cache, live=False, model=MODEL):
    """Read matching saved scores; only the explicit live path makes paid calls."""
    client = None
    reviews = {}
    reference_hash = digest(reference.read_bytes())
    for row in rows:
        inputs = [model, RUBRIC, reference_hash, row["brief"], row["image_sha256"]]
        key = digest(json.dumps(inputs, ensure_ascii=False).encode())
        receipt = cache / f"{key}.json"
        if receipt.exists():
            result = json.loads(receipt.read_text())
        elif live:
            if client is None:
                from openai import OpenAI

                client = OpenAI(
                    api_key=os.environ["NEBIUS_API_KEY"],
                    base_url="https://api.tokenfactory.nebius.com/v1/",
                )
            reply = client.chat.completions.create(
                model=model,
                temperature=0,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "picture_score",
                        "schema": PictureScore.model_json_schema(),
                    },
                },
                messages=[
                    {
                        "role": "system",
                        "content": RUBRIC
                        + " Return JSON with keys content, style, content_reason, style_reason.",
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": row["brief"]},
                            image_part(reference),
                            image_part(row["image"]),
                        ],
                    },
                ],
            )
            result = json.loads(reply.choices[0].message.content)
        else:
            continue
        result = PictureScore.model_validate(result).model_dump()
        if not receipt.exists():
            cache.mkdir(parents=True, exist_ok=True)
            temporary = receipt.with_suffix(".tmp")
            temporary.write_text(json.dumps(result, indent=2) + "\n")
            temporary.replace(receipt)
        reviews[row["id"]] = {
            **result,
            "overall": "PASS" if result["content"] == result["style"] == "PASS" else "RETRY",
        }
    return reviews


def agreement(labels, reviews, field, judge_field=None):
    judge_field = judge_field or field
    pairs = [
        (r[field], reviews[key][judge_field])
        for key, r in labels.items()
        if r[field] and key in reviews
    ]
    counts = Counter(pairs)
    matched = sum(human == judge for human, judge in pairs)
    return {
        "golden_size": len(labels),
        "paired": len(pairs),
        "matched": matched,
        "agreement": matched / len(pairs) if pairs else None,
        "human_pass_judge_retry": counts["PASS", "RETRY"],
        "human_retry_judge_pass": counts["RETRY", "PASS"],
    }


def pass_rate(rows, reviews, field):
    decisions = [reviews[r["id"]][field] for r in rows if r["id"] in reviews]
    passed = decisions.count("PASS")
    return {
        "sample_size": len(rows),
        "reviewed": len(decisions),
        "passed": passed,
        "pass_rate": passed / len(decisions) if decisions else None,
    }


def homework_counts(path):
    """Optional baseline for a Homework 3 summary. The denominator is reviewed illustrations."""
    doc = json.loads(Path(path).read_text())
    accepted, reviewed = doc["accepted_illustrations"], doc["reviewed_illustrations"]
    if type(reviewed) is not int or type(accepted) is not int or not 0 <= accepted <= reviewed:
        raise ValueError("Provide observed integer review counts with 0 <= accepted <= reviewed.")
    return {
        "passed": accepted,
        "reviewed": reviewed,
        "pass_rate": accepted / reviewed if reviewed else None,
    }


def display_metric(metric, numerator, denominator, field):
    value = metric[field]
    if value is None:
        return (
            "unavailable (no scored pairs)"
            if field == "agreement"
            else "unavailable (no scored pictures)"
        )
    return f"{metric[numerator]}/{metric[denominator]} ({value:.0%})"
