"""The rules of a run: how much, which voices, which checks, which limits. All in one file.

Notes
-----
For users: three ready files are in ``policies/``. Copy one, change a number, and give the new file to
``python -m studio run --policy my.toml``. A wrong word or a value out of range stops before any cost.

For developers: a policy is frozen and has a fingerprint. The run saves both, so a result always names
the rules that made it. A new setting needs a default, then old files stay valid.

See Also
--------
plan.py : Turns records and a policy into pieces of work.
"""

from __future__ import annotations

import hashlib
import tomllib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

__all__ = [
    "LENGTHS", "POLICIES", "Change", "Checks", "FilmPolicy", "Jobs", "Limits", "Policy", "Video", "Voice", "length_of",
    "read",
]  # fmt: skip

POLICIES = Path(__file__).with_name("policies")
type Writing = Literal["figures", "words"]

# The lengths of a film in seconds, both ends count. The sources are in ../README.md, "Five lengths".
LENGTHS = {
    "bumper": (5, 6),  # the name that YouTube uses
    "short": (7, 15),  # LinkedIn: most often watched to the end
    "medium": (16, 34),  # TikTok: 21 to 34 works best
    "long": (35, 60),  # YouTube Shorts: an ad should stay below 60
    "extended": (61, 180),  # the most for YouTube Shorts and for the recommendations of Instagram
}


def length_of(seconds: float) -> str:
    """Return the name of a length.

    Examples
    --------
    >>> length_of(26.2), length_of(9.9)
    ('medium', 'short')
    """
    for name, (low, high) in LENGTHS.items():
        if low <= round(seconds) <= high:
            return name
    raise ValueError(f"{seconds} s is not between 5 and 180 s")


class _Rules(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Voice(_Rules):
    """Who speaks, and how.

    Attributes
    ----------
    names : tuple of str
        Voices of Kokoro, for example ``af_bella``. The first letter is the accent: ``a`` is
        American and ``b`` is British. Each voice speaks every text.
    writings : tuple of {"figures", "words"}
        ``figures`` gives the voice "91%", and ``words`` gives it "ninety-one percent".
    speed : float
        1 is normal.
    """

    names: tuple[str, ...] = ("af_bella",)
    writings: tuple[Writing, ...] = ("words",)
    speed: float = Field(1.0, ge=0.5, le=2.0)

    @field_validator("names", "writings")
    @classmethod
    def _some_and_no_twins(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if not value or len(set(value)) != len(value):
            raise ValueError("needs at least one entry, and none twice")
        return value

    @field_validator("names")
    @classmethod
    def _known_form(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        import re

        if wrong := [v for v in value if not re.fullmatch(r"[ab][fm]_[a-z]+", v)]:
            raise ValueError(
                f"no English voices: {', '.join(wrong)} (example: af_bella, bm_george)"
            )
        return value


class Checks(_Rules):
    """When a recording is good enough.

    Attributes
    ----------
    listen : bool
        A second model writes down what it hears. Without it the verdict is never PASS, only
        UNCHECKED, because nobody listened.
    listener : str
        The name of this model.
    max_word_errors : float
        The largest word error rate. 0.25 is the value of the course.
    all_numbers : bool
        Every number has to be heard right.
    min_level, max_clipped : float
        The loudness below which a file is silent, and the share of samples at the limit.
    words_per_second : tuple of float
        The slowest and the fastest speech that is possible.
    """

    listen: bool = True
    listener: str = "openai/whisper-small.en"
    max_word_errors: float = Field(0.25, ge=0, le=1)
    all_numbers: bool = True
    min_level: float = Field(0.01, gt=0, lt=1)
    max_clipped: float = Field(0.001, ge=0, lt=1)
    words_per_second: tuple[float, float] = (1.0, 6.0)

    @field_validator("words_per_second")
    @classmethod
    def _slow_then_fast(cls, value: tuple[float, float]) -> tuple[float, float]:
        if not 0 < value[0] < value[1]:
            raise ValueError("give the slowest speech first, then the fastest")
        return value


class Change(_Rules):
    """What a repair does in another way. The same order again would give the same mistake.

    All changes of a policy are ordered together, because the start of a GPU costs more than speaking
    a few texts twice. The first good one counts, in the order of the policy.
    """

    voice: str | None = None
    writing: Writing | None = None
    speed: float | None = Field(None, ge=0.5, le=2.0)

    @model_validator(mode="after")
    def _something(self) -> Change:
        if self.voice is self.writing is self.speed is None:
            raise ValueError("a repair has to change the voice, the writing or the speed")
        return self


class Jobs(_Rules):
    """How the work is given to the cloud.

    Attributes
    ----------
    platform, preset : str
        The GPU. The H100 is the one of the course's homework.
    parallel : int
        At most so many Jobs at the same time.
    worth_seconds : float
        A further Job is only worth it if it gets this much work. The start of a Job took 213 s in
        our real run, and it is paid each time.
    seconds_per_text : float
        The first guess for one recording with its check. It only decides how many Jobs start.
    repair_from : int
        Order repairs only if at least so many recordings failed. For fewer ones, a person who listens
        is cheaper than one more start of a GPU.
    interrupt_after : int
        Cancel the first Job after so many recordings, to prove that the run can go on. 0: never.
    minutes : int
        Each Job ends by itself after this time, also if this computer is off.
    extra_rounds : int
        How often lost work is ordered again after a real interruption.
    """

    platform: str = "gpu-h100-sxm"
    preset: str = "1gpu-16vcpu-200gb"
    parallel: int = Field(4, ge=1, le=8)
    worth_seconds: float = Field(600, gt=0)
    seconds_per_text: float = Field(1.5, gt=0)
    repair_from: int = Field(1, ge=1)
    interrupt_after: int = Field(0, ge=0)
    minutes: int = Field(20, ge=5, le=240)
    extra_rounds: int = Field(1, ge=0, le=5)


class Limits(_Rules):
    """What stops the run.

    Attributes
    ----------
    budget_usd, minutes : float
        Estimated cost and time of the whole run.
    max_price : float
        No Job starts if one GPU hour costs more.
    min_pass : float
        The smallest share of the first recordings that must pass. It is tested as soon as there are
        `sample` of them.
    sample : int
    """

    budget_usd: float = Field(1.0, gt=0)
    minutes: float = Field(45, gt=0)
    max_price: float = Field(3.0, gt=0)
    min_pass: float = Field(0.5, ge=0, le=1)
    sample: int = Field(10, ge=1)


class Policy(_Rules):
    """All rules of one run.

    Attributes
    ----------
    name : str
        Also the start of the run's name.
    why : str
        One sentence for the reader of the result.
    records : int
        How many records, chosen to be as different as possible. 0 takes all.
    people : int
        How many recordings a person should hear, drawn by chance with `seed`.
    """

    name: str = Field(pattern=r"^[a-z][a-z0-9-]{1,20}$")
    why: str = Field(min_length=10)
    records: int = Field(0, ge=0)
    people: int = Field(20, ge=0)
    seed: int = Field(0, ge=0)
    voice: Voice = Voice()
    checks: Checks = Checks()
    repairs: tuple[Change, ...] = Field((), max_length=5)
    jobs: Jobs = Jobs()
    limits: Limits = Limits()

    @model_validator(mode="after")
    def _repairs_need_ears(self) -> Policy:
        if self.repairs and not self.checks.listen:
            raise ValueError("repairs need checks.listen, because nobody else finds a mistake")
        return self

    def fingerprint(self) -> str:
        """Return a short name that changes with every rule."""
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()[:12]


class Video(_Rules):
    """The model for the openings, with the settings that the course measured in lesson 1.1.

    Attributes
    ----------
    model : str
    width, height, frames, fps : int
        121 pictures with 24 per second are 5 seconds. The form fits to an upright film, with as many
        points as the 832 x 480 that the course measured, so it takes the same time.
    steps : int
        How often the model goes over the film. The time grows with it.
    guidance : float
        How strictly the model follows the sentence.
    """

    model: str = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
    width: int = Field(544, ge=256, multiple_of=32)
    height: int = Field(736, ge=256, multiple_of=32)
    frames: int = Field(121, ge=5)
    fps: int = Field(24, ge=8, le=30)
    steps: int = Field(50, ge=1, le=100)
    guidance: float = Field(5.0, ge=1)

    @field_validator("frames")
    @classmethod
    def _four_and_one(cls, value: int) -> int:
        if value % 4 != 1:
            raise ValueError("the model makes 4 pictures at once and one more: 81, 121, ...")
        return value


class FilmPolicy(_Rules):
    """All rules for the films.

    Attributes
    ----------
    name, why : str
        See `Policy`.
    films : tuple of str
        The posters that become films.
    voices : str
        The policy of the recordings that the films use. They are not made again.
    seeds : tuple of int
        For an AI scene at the start: the first one is for the first try, the others are ordered together if
        it is not good. Empty: no AI scene, so nothing is ordered.
    shape : str
        ``"tall"`` (9:16) for phones and social media, ``"wide"`` (16:9) for a website. The form of the
        scene has to fit to it.
    length : str
        One of `LENGTHS`. It is checked before a GPU is ordered.
    min_light, min_movement : float
        Below these values a film is black, or it stands still.
    """

    name: str = Field(pattern=r"^[a-z][a-z0-9-]{1,20}$")
    why: str = Field(min_length=10)
    films: tuple[str, ...] = Field(min_length=1)
    voices: str = "course"
    seeds: tuple[int, ...] = (1, 2, 3)
    shape: Literal["tall", "wide"] = "tall"
    length: Literal["bumper", "short", "medium", "long", "extended"] = "medium"
    min_light: float = Field(0.02, ge=0, lt=1)
    min_movement: float = Field(0.0005, ge=0, lt=1)
    video: Video = Video()
    jobs: Jobs = Jobs()
    limits: Limits = Limits()

    @field_validator("films", "seeds")
    @classmethod
    def _no_twins(cls, value: tuple[Any, ...]) -> tuple[Any, ...]:
        if len(set(value)) != len(value):
            raise ValueError("no entry may be there twice")
        return value

    @model_validator(mode="after")
    def _one_form(self) -> FilmPolicy:
        if (self.video.height > self.video.width) != (self.shape == "tall"):
            raise ValueError(
                f"a {self.shape} film needs a {self.shape} scene, "
                f"not {self.video.width} x {self.video.height}"
            )
        return self

    @property
    def repairs(self) -> tuple[int, ...]:
        """Return the seeds of the other tries."""
        return self.seeds[1:]

    def fingerprint(self) -> str:
        """Return a short name that changes with every rule."""
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()[:12]


def read(name: str | Path, form: type[Any] = Policy, **changes: Any) -> Any:
    """Read a ready policy by its name, or a file by its path.

    Parameters
    ----------
    name : str or Path
        ``"small"``, ``"course"``, ``"research"``, or a path that ends with ``.toml``.
    form : type, optional
        `Policy`, or `FilmPolicy` for ``"film"``, ``"films"`` and ``"films-small"``.
    **changes
        Values that replace the ones of the file, for example ``records=5``.

    Raises
    ------
    FileNotFoundError
        If there is no such policy. The message names the ready ones.
    pydantic.ValidationError
        If a rule is unknown or out of range.
    """
    path = Path(name)
    if path.suffix != ".toml":
        path = POLICIES / f"{name}.toml"
    if not path.is_file():
        ready = ", ".join(sorted(p.stem for p in POLICIES.glob("*.toml")))
        raise FileNotFoundError(
            f"no policy {str(name)!r}. Ready ones: {ready}. Or give a .toml file."
        )
    with path.open("rb") as file:
        return form.model_validate(tomllib.load(file) | changes)
