"""Make short AI films from sentences, for the openings. This file runs inside the image of the course.

For each line of the order file::

    Wan makes 5 seconds of film -> measure light and movement -> cut out three moments -> save

Notes
-----
For users: nobody starts this by hand. `clips.py` sends it with each Job, together with ``worker.py``.

For developers: the loop, the ticket and the rule "``result.json`` comes last" are the ones of
``worker.py``. Only the work is another one. The judge looks at ``moments.png`` and not at the film,
because a judge of pictures cannot open a film.

See Also
--------
worker.py : The loop.
clips.py : Plans, orders and judges the films.
"""

from __future__ import annotations

import hashlib
import io
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np

try:
    from . import worker
except ImportError:  # in a Job both files lie in one folder and are no package
    import worker  # type: ignore[no-redef]

VERSION = "clip-1"  # a new way of making films needs a new number, then nothing old is reused
TELL_S = 30  # while the model loads, say so often how much memory is free


def measure(film: np.ndarray, fps: int) -> dict[str, float]:
    """Return the length, the mean light and the mean change from picture to picture.

    Parameters
    ----------
    film : array of float
        Pictures, rows, columns and three colours, from 0 to 1.
    fps : int
        Pictures per second.
    """
    if film.ndim != 4 or film.shape[-1] != 3 or len(film) < 2:
        raise ValueError(f"this is no film: {film.shape}")
    if not np.isfinite(film).all():
        raise ValueError("the film has values that are no numbers")
    change = [float(np.abs(b - a).mean()) for a, b in zip(film, film[1:])]  # noqa: B905, RUF007
    return {
        "seconds": round(len(film) / fps, 3),
        "light": round(float(film.mean()), 4),
        "movement": round(float(np.mean(change)), 5),
    }


def moments(film: np.ndarray) -> bytes:
    """Return the first, the middle and the last picture side by side, as a PNG file."""
    from PIL import Image

    three = np.concatenate([film[n] for n in (0, len(film) // 2, -1)], axis=1)
    out = io.BytesIO()
    Image.fromarray((three.clip(0, 1) * 255).round().astype("uint8")).save(out, "PNG")
    return out.getvalue()


def free_memory(path: Path = Path("/proc/meminfo")) -> str:
    """Return the free memory of the machine, as Linux estimates it."""
    try:
        (line,) = [x for x in path.read_text("utf-8").splitlines() if x.startswith("MemAvailable")]
        return f"{int(line.split()[1]) / 1024**2:.1f} GiB of memory free"
    except (OSError, ValueError, IndexError):
        return "free memory unknown"


@contextmanager
def told(what: str, every: float = TELL_S) -> Iterator[None]:
    """Print the start and the end of a step, and the free memory in between.

    A program that Linux stops for missing memory cannot say why. These lines can.
    """
    start, over = time.perf_counter(), threading.Event()

    def say(word: str) -> None:
        print(f"{what}: {word} {time.perf_counter() - start:.0f} s, {free_memory()}", flush=True)

    def tell() -> None:
        while not over.wait(every):
            say("since")

    threading.Thread(target=tell, daemon=True).start()
    say("start")
    try:
        yield
    finally:
        over.set()
        say("end after")


def fetch(model: str) -> None:
    """Download the model in a process of its own, so that all its memory is free again after it."""
    code = "import sys; from diffusers import WanPipeline; WanPipeline.download(sys.argv[1])"
    subprocess.run([sys.executable, "-c", code, model], check=True)  # noqa: S603


class Camera:
    """Wan 2.2 with 5 billion parameters, loaded once."""

    def __init__(self, model: str, device: str = "cuda") -> None:
        with told("download"):
            fetch(model)
        with told("load"):
            self._load(model, device)
        self.revision = worker.revision(model, "model_index.json")

    def _load(self, model: str, device: str) -> None:
        import torch
        from diffusers import WanPipeline

        # The decoder (vae) needs full precision, as in the example of the model. All parts go directly
        # to the GPU, because a small machine has less memory than the model needs.
        self._pipe = WanPipeline.from_pretrained(
            model,
            torch_dtype={"vae": torch.float32, "default": torch.bfloat16},
            device_map=device,
        )
        self._torch, self._device = torch, device

    def __call__(self, row: worker.Row) -> np.ndarray:
        """Return the pictures of one film."""
        film = self._pipe(
            prompt=row["prompt"],
            negative_prompt=row["avoid"],
            width=row["width"],
            height=row["height"],
            num_frames=row["frames"],
            num_inference_steps=row["steps"],
            guidance_scale=row["guidance"],
            generator=self._torch.Generator(self._device).manual_seed(row["seed"]),
            output_type="np",
        )
        return np.asarray(film.frames[0])


def save(film: np.ndarray, fps: int) -> bytes:
    """Return the film as an MP4 file."""
    from diffusers.utils import export_to_video

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "clip.mp4"
        export_to_video(list(film), str(path), fps=fps)  # without fps it would be 10
        return path.read_bytes()


def filming(camera: Any, save: Any = save) -> worker.Work:
    """Return the work of this file. The tests give another camera."""

    def work(row: worker.Row) -> tuple[dict[str, bytes], dict[str, Any]]:
        start = time.perf_counter()
        film = camera(row)
        end = time.perf_counter()
        known = measure(film, row["fps"])
        data = save(film, row["fps"])
        return {"clip.mp4": data, "moments.png": moments(film)}, {
            **known,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "make_s": round(end - start, 3),
            "revision": getattr(camera, "revision", "unknown"),
        }

    return work


def main() -> None:
    """Make every film of the order file."""
    args = worker.arguments()
    rows = worker.orders(args.ticket, args.bucket, ("model", "version"), VERSION)
    worker.serve(args, rows, lambda: filming(Camera(rows[0]["model"])))


if __name__ == "__main__":
    main()
