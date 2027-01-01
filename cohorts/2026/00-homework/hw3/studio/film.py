"""Make a film from a poster and its recording. No GPU, no model, no cost.

The camera goes over the finished poster and shows the part that the voice talks about. Every pixel of
the plots comes from the poster, so a film can never show another number than the picture.

Notes
-----
For users: notebook 08 makes the films. It needs the program ``ffmpeg`` or the package imageio-ffmpeg.

For developers: the steps are pure functions, and only `save` writes files.

1. `align` finds out when each sentence starts: it takes the pauses of the recording that fit best to the
   lengths of the sentences.
2. `storyboard` says what the camera shows during each sentence. The places come from `posters.py`.
3. `frames` cuts the pictures, and `save` gives them to ``ffmpeg`` one by one, so a long film needs no
   more memory than a short one.

See Also
--------
pictures/posters.py : Draws the poster, and knows the place of every box.
worker.py : Makes the recording.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import wave
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from .pictures.posters import BOXES, FONTS, INK, PAPER, View

if TYPE_CHECKING:
    from .pictures.poster_types import Comparison, Topic

__all__ = [
    "Line",
    "Shot",
    "align",
    "frames",
    "pauses",
    "save",
    "scene",
    "sentences",
    "storyboard",
    "subtitles",
]

WIDE, HIGH, STRIP = 1920, 1080, 150  # pixels; the strip at the bottom has the subtitles
FPS = 25
MOVE_S = 0.8  # the camera needs this time from one place to the next
WIPE_S = 1.2  # a plot needs this time to appear
OPENING_S, FADE_S = 5.0, 0.6  # the AI scene at the start, and its end
END_S = 1.0  # the whole poster stays this long after the last word


@dataclass(frozen=True)
class Line:
    """One sentence and its time in the recording, in seconds."""

    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Shot:
    """What the camera shows from `start` on.

    Attributes
    ----------
    start : float
        Seconds.
    view : View
        Left, bottom, right and top of the part, as shares of the poster.
    mark : View, optional
        A box that gets a coloured frame.
    wipe : tuple of View
        Plots that appear from left to right. Before this shot they are covered.
    title : float
        The height of the title of a plot, as a share of the poster. It is never covered.
    """

    start: float
    view: View
    mark: View | None = None
    wipe: tuple[View, ...] = ()
    title: float = 0.030


def sentences(text: str) -> list[str]:
    """Split a text into its sentences.

    Examples
    --------
    >>> sentences("R² lost without it: 0.24. +5.4 mpg in all. Why?")
    ['R² lost without it: 0.24.', '+5.4 mpg in all.', 'Why?']
    """
    return [part for part in re.split(r"(?<=[.?!])\s+", text.strip()) if part]


def pauses(sound: np.ndarray, rate: int, shortest: float = 0.12) -> list[tuple[float, float]]:
    """Return start and end of every quiet place, in seconds.

    Parameters
    ----------
    sound : array of float
        One channel, from -1 to 1.
    rate : int
        Samples per second.
    shortest : float, optional
        Shorter quiet places are inside of words and do not count.
    """
    step = rate // 100
    count = len(sound) // step
    if not count:
        return []
    level = np.sqrt((sound[: count * step].reshape(count, step) ** 2).mean(axis=1))
    quiet = np.concatenate([[False], level < 0.05 * np.quantile(level, 0.95), [False]])
    edges = np.flatnonzero(np.diff(quiet.astype(int))) / 100
    return [(float(a), float(b)) for a, b in edges.reshape(-1, 2) if b - a >= shortest]


def align(spoken: Sequence[str], sound: np.ndarray, rate: int) -> list[tuple[float, float]]:
    """Return start and end of each sentence, in seconds.

    The length of a sentence in letters says about where it ends. Of all ways to choose one pause for each
    end, the one with the smallest sum of squared distances is taken, so the order is always kept.

    Raises
    ------
    ValueError
        If the recording has fewer pauses than the text has sentences. Then it is not this text.
    """
    if not spoken:
        raise ValueError("there is no sentence")
    length = len(sound) / rate
    quiet = pauses(sound, rate)
    begin = quiet[0][1] if quiet and quiet[0][0] == 0 else 0.0
    finish = quiet[-1][0] if quiet and quiet[-1][1] >= length - 0.02 else length
    inner = [(a, b) for a, b in quiet if a > begin and b < finish]
    need = len(spoken) - 1
    if len(inner) < need:
        raise ValueError(f"{len(spoken)} sentences, but only {len(inner)} pauses")
    letters = np.cumsum([len(text) for text in spoken])
    wanted = begin + (finish - begin) * letters[:-1] / letters[-1]
    middle = np.array([(a + b) / 2 for a, b in inner])
    wide = np.array([b - a for a, b in inner])
    # cost[i, j]: the best sum if sentence i ends at pause j. A wide pause is more often an end.
    cost = np.full((need, len(inner)), np.inf)
    back = np.zeros((need, len(inner)), dtype=int)
    for i in range(need):
        here = (middle - wanted[i]) ** 2 - 4 * wide
        if i == 0:
            cost[0] = here
            continue
        best = np.minimum.accumulate(cost[i - 1])
        place = np.array([int(np.argmin(cost[i - 1][: j + 1])) for j in range(len(inner))])
        cost[i, 1:], back[i, 1:] = here[1:] + best[:-1], place[:-1]
    chosen: list[int] = []
    if need:
        chosen = [int(np.argmin(cost[-1]))]
        for i in range(need - 1, 0, -1):
            chosen.append(int(back[i, chosen[-1]]))
    cuts = [inner[j] for j in reversed(chosen)]
    starts = [begin, *(b for _, b in cuts)]
    ends = [*(a for a, _ in cuts), finish]
    return list(zip(starts, ends, strict=True))


def _around(*boxes: View) -> View:
    """Return the smallest view with all boxes and a little air."""
    left, low = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, high = max(b[2] for b in boxes), max(b[3] for b in boxes)
    return (max(0, left - 0.03), max(0, low - 0.012), min(1, right + 0.03), min(1, high + 0.012))


def storyboard(poster: Topic | Comparison, lines: Sequence[Line]) -> list[Shot]:
    """Return what the camera shows during each sentence of the text of a poster.

    The order of the sentences is the one of `records.describe`: title, tagline, question, then the three
    numbers, the warning and the data. A comparison has its lesson in the place of numbers and warning.
    """
    from .pictures.poster_types import Topic

    box = BOXES["topic" if isinstance(poster, Topic) else "comparison"]
    small = box["small"](len(poster.plots) - 1) if isinstance(poster, Topic) else []
    first = 1 + len(sentences(poster.tagline)) + 1
    shots = [Shot(0, _around(box["head"]))]
    rest = list(lines[first:])
    everything = (0.0, 0.0, 1.0, 1.0)
    if isinstance(poster, Topic):
        cards = box["cards"]
        for n, line in enumerate(rest[:3]):
            if n < 2:
                view, wipe = _around(box["main"], *cards), (box["main"],) if n == 0 else ()
            else:
                view, wipe = _around(*cards, *small), tuple(small)
            shots.append(Shot(line.start, view, cards[n], wipe))
        shots.append(Shot(rest[3].start, _around(*box["advice"]), box["advice"][2]))
    else:
        # Three rows of plots while the voice reads the question and the lesson.
        begin, end = lines[first - 1].start, lines[-1].start
        rows = [box["cells"][n : n + 3] for n in range(0, 9, 3)]
        for n, row in enumerate(rows):
            shots.append(Shot(begin + (end - begin) * n / 4, _around(*row), None, tuple(row)))
        shots.append(Shot(begin + (end - begin) * 3 / 4, everything, box["lesson"]))
    shots.append(Shot(lines[-1].start, everything))
    return [replace(shot, title=box["title"]) for shot in shots]


def _window(view: View, width: int, height: int) -> np.ndarray:
    """Return left, top, right and bottom in pixels of the poster, in the shape of the film.

    The window stays on the poster where this is possible, so there is no empty place around it.
    """
    x0, y0, x1, y1 = (
        view[0] * width, (1 - view[3]) * height, view[2] * width, (1 - view[1]) * height
    )  # fmt: skip
    shape = WIDE / (HIGH - STRIP)
    wide, high = max(x1 - x0, (y1 - y0) * shape), max(y1 - y0, (x1 - x0) / shape)
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    if high <= height:
        y = min(max(y, high / 2), height - high / 2)
    return np.array([x - wide / 2, y - high / 2, x + wide / 2, y + high / 2])


def _ease(share: float) -> float:
    share = min(1.0, max(0.0, share))
    return share * share * (3 - 2 * share)


def _font(name: str, size: int) -> Any:
    """Return the font of the course, or the one of Pillow if it is not there."""
    from PIL import ImageFont

    file = next(iter(sorted(FONTS.glob(f"*{name}*"))), None)
    return ImageFont.truetype(str(file), size) if file else ImageFont.load_default(size)


def _strip(text: str, note: str) -> Any:
    """Draw the subtitle below the picture. The letters get smaller until the text fits."""
    from PIL import Image, ImageDraw

    strip = Image.new("RGB", (WIDE, STRIP), INK)
    pen = ImageDraw.Draw(strip)
    pen.text((WIDE - 24, STRIP - 12), note, fill="#aeb7c6", font=_font("Regular", 20), anchor="rb")
    for size in range(46, 27, -2):
        face, rows = _font("Medium", size), [""]
        for word in text.split():
            longer = f"{rows[-1]} {word}".strip()
            if pen.textlength(longer, font=face) > WIDE - 200 and rows[-1]:
                rows.append(word)
            else:
                rows[-1] = longer
        if len(rows) * size * 1.3 <= STRIP - 34:
            break
    else:
        raise ValueError(f"the subtitle does not fit: {text!r}")
    top = (STRIP - 24 - len(rows) * size * 1.3) / 2
    for n, row in enumerate(rows):
        pen.text((WIDE / 2, top + n * size * 1.3), row, fill="white", font=face, anchor="ma")
    return strip


def frames(
    picture: Any, shots: Sequence[Shot], lines: Sequence[Line], seconds: float, note: str
) -> Iterator[bytes]:
    """Yield every picture of the film as raw RGB bytes.

    Parameters
    ----------
    picture : PIL.Image.Image
        The finished poster.
    shots, lines : sequence
        From `storyboard` and `align`.
    seconds : float
        The length of the film.
    note : str
        One short line below the subtitles, for example that the voice is an AI.
    """
    from PIL import Image, ImageDraw

    width, height = picture.size
    windows = [_window(shot.view, width, height) for shot in shots]
    strips = {line.text: _strip(line.text, note) for line in lines}
    film = Image.new("RGB", (WIDE, HIGH), PAPER)
    key, now, text = None, 0, lines[0].text
    for count in range(round(seconds * FPS)):
        time = count / FPS
        while now + 1 < len(shots) and time >= shots[now + 1].start:
            now += 1
        shot, age = shots[now], time - shots[now].start
        window = windows[now]
        if now:
            window = windows[now - 1] + (window - windows[now - 1]) * _ease(age / MOVE_S)
        covered = [
            (view, _ease((time - other.start - MOVE_S / 2) / WIPE_S))
            for other in shots for view in other.wipe
            if time < other.start + MOVE_S / 2 + WIPE_S
        ]  # fmt: skip
        text = next((line.text for line in reversed(lines) if time >= line.start), text)
        new = (now, *np.round(window, 2), text, covered)
        if new != key:  # nothing moves most of the time, and then the last picture is used again
            key = new
            film.paste(_look(picture, window, shot, covered, Image, ImageDraw), (0, 0))
            film.paste(strips[text], (0, HIGH - STRIP))
            raw = film.tobytes()
        yield raw


def with_opening(film: Iterable[bytes], scene: Iterable[bytes], title: str) -> Iterator[bytes]:
    """Show a scene over the first seconds of a film. The subtitles stay as they are.

    Parameters
    ----------
    film : iterable of bytes
        From `frames`.
    scene : iterable of bytes
        Raw RGB pictures in the size of the film without its subtitles, for example from `scene`.
    title : str
        Written over the scene, together with a note that an AI made it.
    """
    from PIL import Image, ImageDraw

    high, last = HIGH - STRIP, round(OPENING_S * FPS)
    words = Image.new("RGBA", (WIDE, high), (0, 0, 0, 0))
    pen = ImageDraw.Draw(words)
    for y in range(high // 2, high):  # darker below, so that white letters can be read
        pen.line((0, y, WIDE, y), fill=(0, 0, 0, round(170 * (2 * y / high - 1))))
    size = next(
        s for s in range(110, 20, -5) if pen.textlength(title, font=_font("Bold", s)) < WIDE - 160
    )
    pen.text((80, high - 70), title, fill="white", font=_font("Bold", size), anchor="ls")
    note, face = "This scene is made by AI", _font("Medium", 26)
    pen.rounded_rectangle(
        (WIDE - 60 - pen.textlength(note, font=face), 24, WIDE - 24, 72), 12, fill=(0, 0, 0, 150)
    )
    pen.text((WIDE - 42, 48), note, fill="white", font=face, anchor="rm")

    pictures, cover = iter(scene), None
    for count, raw in enumerate(film):
        if count >= last:
            yield raw
            continue
        new = next(pictures, None)  # a scene that is too short stays at its last picture
        if new is not None:
            cover = Image.frombytes("RGB", (WIDE, high), new).convert("RGBA")
            cover = Image.alpha_composite(cover, words).convert("RGB")
        if cover is None:
            raise ValueError("the scene has no picture")
        under = Image.frombytes("RGB", (WIDE, HIGH), raw)
        away = _ease((count / FPS - OPENING_S + FADE_S) / FADE_S)
        top = Image.blend(cover, under.crop((0, 0, WIDE, high)), away) if away else cover
        under.paste(top, (0, 0))
        yield under.tobytes()


def scene(clip: Path) -> Iterator[bytes]:
    """Yield the pictures of a clip in the size and the speed of the film."""
    high = HIGH - STRIP
    size = f"fps={FPS},scale={WIDE}:{high}:force_original_aspect_ratio=increase,crop={WIDE}:{high}"
    command = [_program(), "-loglevel", "error", "-i", str(clip), "-vf", size,
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]  # fmt: skip
    with subprocess.Popen(command, stdout=subprocess.PIPE) as reader:  # noqa: S603
        try:
            while len(raw := reader.stdout.read(WIDE * high * 3)) == WIDE * high * 3:  # type: ignore[union-attr]
                yield raw
        finally:
            reader.kill()


def _look(
    picture: Any, window: np.ndarray, shot: Shot, covered: Sequence[tuple[View, float]],
    image: Any, draw: Any,
) -> Any:  # fmt: skip
    """Cut one window out of the poster. Plots that are not there yet are covered from the right."""
    width, height = picture.size
    high = HIGH - STRIP
    scale = WIDE / (window[2] - window[0])
    inside = np.clip(window, 0, [width, height, width, height])
    place = np.round((inside - window[[0, 1, 0, 1]]) * scale).astype(int)
    page = image.new("RGB", (WIDE, high), PAPER)
    size = (int(place[2] - place[0]), int(place[3] - place[1]))
    page.paste(
        picture.resize(size, image.Resampling.BICUBIC, box=tuple(inside), reducing_gap=2.0),
        tuple(place[:2]),
    )
    pen = draw.Draw(page)

    def pixels(view: View) -> list[float]:
        edges = np.array(
            [view[0] * width, (1 - view[3]) * height, view[2] * width, (1 - view[1]) * height]
        )
        return list((edges - window[[0, 1, 0, 1]]) * scale)

    for view, done in covered:
        x0, y0, x1, y1 = pixels(view)
        edge, title = 6 * scale, shot.title * height * scale  # both are never covered
        left, right = x0 + edge, x1 - edge
        here = min(left + (right - left) * done, right)
        pen.rectangle((here, y0 + title, right, y1 - edge), fill="white")
    if shot.mark:
        x0, y0, x1, y1 = pixels(shot.mark)
        pen.rounded_rectangle((x0 - 4, y0 - 4, x1 + 4, y1 + 4), 16, outline="#d95f02", width=5)
    return page


def subtitles(lines: Sequence[Line]) -> str:
    """Return the subtitles as WebVTT, for people who cannot hear and for search.

    Examples
    --------
    >>> print(subtitles([Line("Hello.", 0, 1.5)]))
    WEBVTT
    <BLANKLINE>
    00:00:00.000 --> 00:00:01.500
    Hello.
    <BLANKLINE>
    """

    def clock(time: float) -> str:
        thousand = round(time * 1000)
        return f"{thousand // 3_600_000:02}:{thousand // 60_000 % 60:02}:{thousand // 1000 % 60:02}.{thousand % 1000:03}"

    return "WEBVTT\n\n" + "\n".join(
        f"{clock(x.start)} --> {clock(x.end)}\n{x.text}\n" for x in lines
    )


def _program() -> str:
    """Return the path of ``ffmpeg``: the one of the system, or the one of the package imageio-ffmpeg."""
    if found := shutil.which("ffmpeg"):
        return found
    try:
        import imageio_ffmpeg
    except ImportError:
        raise RuntimeError(
            "The program ffmpeg is missing. Add --with imageio-ffmpeg to the command"
        ) from None
    return imageio_ffmpeg.get_ffmpeg_exe()


def save(
    poster: Topic | Comparison, picture: Path, voice: Path, text: str, spoken: str, out: Path,
    opening: Path | None = None,
) -> list[Line]:  # fmt: skip
    """Make one film, and its subtitles next to it. An unfinished film never has the final name.

    Parameters
    ----------
    poster : Topic or Comparison
    picture, voice : Path
        The poster (PNG) and its recording (WAV, one channel, 16 bit).
    text, spoken : str
        What people read, and what the voice got.
    out : Path
        The MP4 file.
    opening : Path, optional
        A short clip for the first seconds.
    """
    from PIL import Image

    with wave.open(str(voice)) as file:
        rate = file.getframerate()
        sound = np.frombuffer(file.readframes(file.getnframes()), "<i2") / 32768
    read, said = sentences(text), sentences(spoken)
    if len(read) != len(said):
        raise ValueError(f"{len(read)} sentences to read, but {len(said)} to hear")
    lines = [Line(a, *b) for a, b in zip(read, align(said, sound, rate), strict=True)]
    seconds = len(sound) / rate + END_S
    shots = storyboard(poster, lines)
    assert all(a.start <= b.start for a, b in pairwise(shots)), "the camera goes back in time"
    out.parent.mkdir(parents=True, exist_ok=True)
    half = out.with_suffix(".part.mp4")
    command = [
        _program(), "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDE}x{HIGH}",
        "-r", str(FPS), "-i", "-", "-i", str(voice), "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-af", "apad", "-shortest",
        "-movflags", "+faststart", str(half),
    ]  # fmt: skip
    with Image.open(picture) as page, subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:  # noqa: S603
        film = frames(page.convert("RGB"), shots, lines, seconds, "Real data, AI voice")
        for raw in with_opening(film, scene(opening), poster.title) if opening else film:
            encoder.stdin.write(raw)  # type: ignore[union-attr]
    if encoder.returncode:
        half.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg stopped with the error {encoder.returncode}")
    half.replace(out)
    out.with_suffix(".vtt").write_text(subtitles(lines), encoding="utf-8")
    return lines
