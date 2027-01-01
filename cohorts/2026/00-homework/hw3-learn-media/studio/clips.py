"""Make the AI openings of the films: one scene for each field of life, and a judge for each scene.

The big picture::

    scene -> Wan makes 5 seconds -> code measures light and movement
          -> a judge looks at three moments, three times -> not good? two other tries -> proof

Notes
-----
For users: an opening only shows where the data come from. It has no numbers and no plots, and each film
says that the scene is made by AI.

For developers: the steps, the limits and the proof are the ones of `run.Studio`. Only the plan, the
check and the worker are other ones.

See Also
--------
clip_worker.py : Runs in the cloud.
film.py : Puts the opening in front of the true part.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import threading
from collections.abc import Callable, Coroutine, Sequence
from pathlib import Path
from typing import Any

from factory import JUDGE, JUDGE_PRICE, patiently
from pydantic import BaseModel, ConfigDict, Field

from module2 import receipts, review_once

from .checks import Verdict
from .clip_worker import VERSION
from .plan import Take
from .policy import FilmPolicy
from .records import Record
from .run import WORKER, Studio

__all__ = ["AVOID", "SCENES", "Clip", "Clips", "ClipResult", "brief"]

FIRST_CLIP_S = 790  # measured two times on 1 January 2027: start 208 s, download and load 580 s
LOOKS = 3  # in homework 3 the same judge gave two answers to one picture, so the majority counts

# One scene for each field of life. None of them shows numbers, letters or people's faces, because
# the model draws these things wrong.
SCENES = {
    "cars": "A blue American family car from the 1970s drives along an empty country road in warm evening light, seen from the side, the camera moves with the car",
    "weather": "Rain falls on an open black umbrella on a quiet city street, drops bounce on the cloth, wet stones shine, the camera moves slowly closer",
    "farming": "A golden barley field moves in the wind under a wide blue sky with small clouds, the camera glides slowly over the ears of grain",
    "medicine": "A white laboratory microscope stands on a clean desk beside a window, soft morning light, thin dust floats in the air, the camera moves slowly around it",
    "food": "Red wine flows slowly into a clear glass on a wooden table in a vineyard, green vines in the background, warm sunlight, close view",
    "handwriting": "A fountain pen lies on a stack of blank white paper on a wooden desk, a curtain moves in the wind and its shadow slides over the paper, the camera moves slowly closer",
    "sport": "A metal pull-up bar and a rope hang in an empty old gym with a wooden floor, sunlight falls through high windows, the rope swings gently",
    "photos": "A traditional Chinese pavilion with a curved golden roof stands between green trees under a blue sky, leaves move in the wind, the camera rises slowly",
    "economy": "A tall yellow crane turns slowly over an unfinished building against a clear morning sky, seen from below",
    "places": "A small white propeller plane rolls along the runway of a small airfield between green fields, seen from above, its shadow moves over the grass",
}  # fmt: skip
AVOID = (
    "text, letters, numbers, subtitles, logo, watermark, signature, chart, diagram, faces, extra wheels, "
    "deformed objects, blurred details, still picture, overexposed, low quality, jpeg artifacts"
)


def brief(scene: str) -> str:
    """Return what the judge is asked. The form is the one of the course's `picture_brief`."""
    return (
        "The picture shows one or more moments of one short film, side by side from left to right.\n"
        f"Must show: {scene}.\n"
        "Small differences in light, colour and camera are fine.\n"
        "Must not show: lettering, numbers, signatures, logos, charts, or an object that is clearly broken or "
        "impossible."
    )


class Clip(BaseModel):
    """One short film to make. Two equal orders are one piece. See `plan.Piece`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    prompt: str
    seed: int
    model: str
    width: int
    height: int
    frames: int
    fps: int
    steps: int
    guidance: float
    avoid: str = AVOID
    version: str = VERSION

    @property
    def key(self) -> str:
        """Return the name made from the content."""
        content = json.dumps(self.model_dump(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(content.encode()).hexdigest()[:24]

    @property
    def listener(self) -> str:
        """Return who checks it. It is no part of the name, because another judge needs no new film."""
        return JUDGE

    def row(self) -> dict[str, Any]:
        """Return the line of the order file."""
        return {"key": self.key, **self.model_dump()}


class ClipTake(Take):
    """One try to film one scene."""

    piece: Clip  # type: ignore[assignment]


class ClipResult(BaseModel):
    """What the worker saved for one film. See `clip_worker.filming`."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    key: str
    job: str
    made_at: str
    seconds: float = Field(gt=0)
    light: float = Field(ge=0, le=1)
    movement: float = Field(ge=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)
    make_s: float = Field(ge=0)
    revision: str

    @property
    def speak_s(self) -> float:
        """Return the GPU time. The events of a run need this name."""
        return self.make_s

    @property
    def listen_s(self) -> float:
        """Return 0: the judge needs no GPU time."""
        return 0.0


class _Waiter:
    """Run async calls from normal code, also in a notebook, whose own loop is busy."""

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, daemon=True).start()

    def __call__(self, work: Coroutine[Any, Any, Any]) -> Any:
        return asyncio.run_coroutine_threadsafe(work, self._loop).result()


class Clips(Studio):
    """One run that makes and judges the openings.

    Parameters
    ----------
    batch, price, now, sleep
        See `run.Studio`.
    records : sequence of Record
        One poster for each film. Its field of life decides the scene.
    policy : FilmPolicy
    judge : Agent
        See `factory.make_judge`.
    chosen : dict, optional
        What a person decided after looking: the name of a poster and the number of the try, for example
        ``{"explain-a-model": 2}``. It counts more than the judge, and ``films.csv`` names it.
    """

    FILES = (
        (Path(__file__).with_name("clip_worker.py"), "/inputs/clip_worker.py"),
        (WORKER, "/inputs/worker.py"),
    )
    FOLDER, MEDIA, FORM, ORDER = "stores/studio-clips", "clip.mp4", ClipResult, ClipTake
    UNIT, STEP, TOOL, JUDGE = "clips", "film", "video", "look"
    LENGTH, DONE = "film", "every film has an opening"

    policy: FilmPolicy  # type: ignore[assignment]

    def __init__(
        self, batch: Any, records: Sequence[Record], policy: FilmPolicy, judge: Any,
        chosen: dict[str, int] | None = None, **more: Any,
    ) -> None:  # fmt: skip
        self._judge, self._wait_for, self.chosen = judge, _Waiter(), chosen or {}
        if wrong := self.chosen.keys() - {record.id for record in records}:
            raise KeyError(f"no film of this run: {', '.join(sorted(wrong))}")
        super().__init__(batch, records, policy, **more)  # type: ignore[arg-type]

    def _clip(self, record: Record, seed: int) -> Clip:
        return Clip(prompt=SCENES[record.field] + ".", seed=seed, **self.policy.video.model_dump())

    def _plan(self) -> list[Take]:
        first = self.policy.seeds[0]
        return [
            ClipTake(slot=r.id, record=r.id, writing="words", piece=self._clip(r, first))  # type: ignore[arg-type]
            for r in self.records
        ]

    def _again(self, failed: Sequence[Take]) -> list[Take]:
        by_name = {record.id: record for record in self.records}
        return [
            take.model_copy(update={"piece": self._clip(by_name[take.record], seed), "attempt": n})
            for take in failed
            for n, seed in enumerate(self.policy.seeds[1:], 2)
        ]

    def _count(self) -> dict[str, Any]:
        return {"films": len(self.records), "scenes": sorted({r.field for r in self.records})}

    def _looks(self, key: str) -> list[Path]:
        return [self.batch.folder / "looks" / f"{key}-{n}.jsonl" for n in range(LOOKS)]

    def _check(self, take: Take, result: ClipResult) -> Verdict:
        """Measure first. Only a film that moves is shown to the judge, and the majority of looks counts."""
        rules, problems = self.policy, []
        if result.light < rules.min_light:
            problems.append(f"nearly black: light {result.light}")
        if result.movement < rules.min_movement:
            problems.append(f"it does not move: {result.movement}")
        if problems:
            return Verdict(verdict="RETRY", problems=tuple(problems))
        picture = self.store.extra(result.key, "moments.png")
        scene = take.piece.prompt.rstrip(".")  # type: ignore[attr-defined]

        def ask(path: Path) -> Callable[[], Coroutine[Any, Any, Any]]:
            return lambda: review_once(self._judge, brief(scene), picture, path)

        async def looks() -> list[dict[str, Any]]:
            return [await patiently(ask(path), self.sleep) for path in self._looks(result.key)]

        answers = self._wait_for(looks())
        good = sum(answer["verdict"] == "PASS" for answer in answers)
        said = [r for a in answers if a["verdict"] != "PASS" for r in a["reasons"]]
        if 2 * good > LOOKS:
            return Verdict(verdict="PASS", problems=())
        return Verdict(verdict="RETRY", problems=tuple(dict.fromkeys(said)) or ("no clear answer",))

    def other_costs(self) -> float:
        """Return the cost of the judge until now, from its receipts."""
        folder = self.batch.folder / "looks"
        lines = [line for path in folder.glob("*.jsonl") for line in receipts(path)]
        return JUDGE_PRICE.cost(
            sum(x["tokens_in"] for x in lines), sum(x["tokens_out"] for x in lines)
        )

    def _steps(self) -> str:
        outcome = super()._steps()
        bad = [name for name, take in self.final().items() if not self.good(take)]
        if outcome != self.DONE or not bad:
            return outcome
        return f"{len(bad)} of {len(self.records)} films have no good opening: {', '.join(bad)}"

    def final(self) -> dict[str, Take]:
        """Return the take that counts for each film. The choice of a person comes first.

        Raises
        ------
        KeyError
            If a person chose a try that was never made.
        """
        made = {(t.slot, t.attempt): t for t in self.takes if t.piece.key in self.results}
        wrong = [f"{name}={n}" for name, n in self.chosen.items() if (name, n) not in made]
        if wrong and made:
            raise KeyError(f"this try was never made: {', '.join(wrong)}")
        return super().final() | {
            name: made[name, n] for name, n in self.chosen.items() if (name, n) in made
        }

    def opening(self, name: str) -> bytes | None:
        """Return the opening for a poster, or None if neither the judge nor a person took one."""
        take = self.final().get(name)
        taken = take and (name in self.chosen or self.good(take))
        return self.store.sound(take.piece.key) if taken else None  # type: ignore[union-attr]
