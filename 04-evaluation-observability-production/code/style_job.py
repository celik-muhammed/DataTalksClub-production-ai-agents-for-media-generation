"""Submit one timed Spot Job and fetch its finished comparison for lesson 4.2."""

import argparse
import filecmp
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from style_worker import STYLE, heldout_cases

DATA = Path(__file__).resolve().parents[1] / "data" / "style"


def nebius(*args):
    return subprocess.check_output(["nebius", *args], text=True).strip()


def storage(bucket):
    import boto3

    project = nebius("config", "get", "parent-id")
    # fmt: off
    info = json.loads(nebius(
        "storage", "bucket", "get-by-name",
        "--name", bucket,
        "--parent-id", project,
        "--format", "json",
    ))
    # fmt: on
    region = info["status"]["region"]
    s3 = boto3.client(
        "s3", region_name=region, endpoint_url=f"https://storage.{region}.nebius.cloud"
    )
    s3.head_bucket(Bucket=bucket)
    return project, info["metadata"]["id"], s3


def training_files(data):
    from PIL import Image

    cases = heldout_cases(data / "heldout.json")
    metadata = data / "train" / "metadata.jsonl"
    rows = [json.loads(line) for line in metadata.read_text().splitlines() if line.strip()]
    names = [row["file_name"] for row in rows]
    if not rows or len(set(names)) != len(names):
        raise ValueError("Provide unique captioned training pictures in train/metadata.jsonl.")
    eval_prompts = {case["prompt"].strip().casefold() for case in cases}
    for row in rows:
        name, caption = row["file_name"], row["text"]
        if Path(name).name != name or not name.endswith(".png") or STYLE not in caption:
            raise ValueError(f"{name} must be a local PNG with the course style phrase.")
        if caption.strip().casefold() in eval_prompts:
            raise ValueError(f"{name} reuses a held-out prompt.")
        with Image.open(data / "train" / name) as image:
            image.verify()
    return [data / "heldout.json", metadata, *(data / "train" / name for name in names)]


def submit(args, prefix):
    from botocore.exceptions import ClientError

    files = training_files(args.data)
    project, bucket_id, s3 = storage(args.bucket)
    name = f"style-{args.run_id}"
    # fmt: off
    request = [
        "ai", "job", "create",
        "--parent-id", project,
        "--name", name,
        "--image", args.image,
        "--container-command", "python",
        "--args", f"/app/style_worker.py /data/{prefix}",
        "--platform", "gpu-h100-sxm",
        "--preset", "1gpu-16vcpu-200gb",
        "--preemptible",
        "--disk-size", "100Gi",
        "--timeout", "1h",
        "--restart-policy", "never",
        "--volume", f"{bucket_id}:/data:rw",
    ]
    # fmt: on
    if args.spot_pricing_policy_id:
        request.extend(["--spot-pricing-policy-id", args.spot_pricing_policy_id])
    else:
        request.append("--follows-spot-price")
    if subnet := os.environ.get("NEBIUS_SUBNET_ID"):
        request.extend(["--subnet-id", subnet])
    if args.registry_secret:
        request.extend(["--registry-secret", args.registry_secret])
    nebius(*request, "--dry-run")
    print(f"Project {project} • one Spot H100 • 1h timeout • s3://{args.bucket}/{prefix}/")
    if args.dry_run:
        return
    # Reserve the name before uploading or submitting. A repeated click cannot launch a second Job.
    try:
        s3.put_object(
            Bucket=args.bucket,
            Key=f"{prefix}/request.json",
            IfNoneMatch="*",
            Body=json.dumps({"name": name, "project": project, "image": args.image}),
        )
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] not in (409, 412):
            raise
        raise SystemExit(f"Run ID already used. Look up Job {name} in the console.") from error
    for path in files:
        key = f"{prefix}/{path.relative_to(args.data).as_posix()}"
        s3.upload_file(str(path), args.bucket, key)
    operation = json.loads(nebius(*request, "--async", "--format", "json"))
    print(f"Job {operation['resource_id']} ({name}). Follow its state in the Nebius console.")


def fetch(args, prefix):
    from botocore.exceptions import ClientError

    _, _, s3 = storage(args.bucket)
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out) as temp:
        stage = Path(temp)
        try:
            s3.download_file(args.bucket, f"{prefix}/timings.json", str(stage / "timings.json"))
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            raise SystemExit("No complete comparison yet. Check the Job state and logs.") from error
        s3.download_file(args.bucket, f"{prefix}/heldout.json", str(stage / "heldout.json"))
        ids = [case["id"] for case in heldout_cases(stage / "heldout.json")]
        if ids != json.loads((stage / "timings.json").read_text())["ids"]:
            raise ValueError("Run outputs do not match its saved held-out briefs.")
        for variant in ["base", "tuned"]:
            (stage / variant).mkdir()
            for name in ids:
                filename = f"{variant}/{name}.png"
                s3.download_file(args.bucket, f"{prefix}/{filename}", str(stage / filename))
        # Commit the finished-run marker after the images. A failed transfer can be retried.
        files = [stage / "heldout.json", *sorted(stage.glob("*/*.png")), stage / "timings.json"]
        for p in files:
            dest = args.out / p.relative_to(stage)
            if dest.exists() and not filecmp.cmp(p, dest, shallow=False):
                raise FileExistsError(f"Different file exists: {dest}. Choose another --out.")
        for p in files:
            dest = args.out / p.relative_to(stage)
            dest.parent.mkdir(exist_ok=True)
            if not dest.exists():
                p.replace(dest)
    print(f"Fetched {len(ids)} matched pairs and timings to {args.out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    launch = sub.add_parser("submit", help="Start a paid Spot Job, or validate with --dry-run.")
    download = sub.add_parser("fetch", help="Download the completed comparison.")
    for command in [launch, download]:
        command.add_argument("--bucket", required=True)
        command.add_argument("--run-id", required=True)
    launch.add_argument(
        "--image", required=True, help="Registry reference for the built style image."
    )
    launch.add_argument("--data", type=Path, default=DATA)
    launch.add_argument("--spot-pricing-policy-id", help="Optional maximum-price policy for the H100.")
    launch.add_argument("--registry-secret", help="MysteryBox selector for a private image.")
    launch.add_argument("--dry-run", action="store_true", help="Check account and request only.")
    download.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,34}[a-z0-9]", args.run_id):
        parser.error("--run-id must be 2–36 lowercase letters, digits or hyphens.")
    prefix = f"module4-style/{args.run_id}"
    if args.action == "submit":
        submit(args, prefix)
    else:
        fetch(args, prefix)


if __name__ == "__main__":
    main()
