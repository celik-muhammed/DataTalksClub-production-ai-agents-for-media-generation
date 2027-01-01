"""Look at pictures or listen to recordings in the browser and write the labels of a person, free.

The big picture::

    pictures of hw4/01 -> this page (PASS, RETRY, reason) -> hw4/labels.csv -> the judge may look

Notes
-----
For users: ``bash cohorts/2026/00-homework/rerun.sh label`` starts it and saves your labels on GitHub
at the end. Each answer is saved at once, so you can stop and go on later. With ``hw3`` behind
it, you see the 20 pictures that the judge of homework 3 has judged. With ``hw3-learn-media`` the page
plays the recordings of our own project.

For developers: `Sheet` and `serve` know nothing about our run. They take pictures, recordings or
videos, so another project can use them with its own `Item` list and its own way to save. Three rules
keep the labels honest:

- the page never shows a verdict of the judge,
- the proposal of an AI stays hidden until the person has answered or asks for it,
- an answer that comes after the proposal says so in its note.

The server needs the key in its address, and it listens only on this computer if you do not say
something else. It uses only the standard library.

See Also
--------
own_run.py : Chooses the pictures and counts who wrote the labels.
test_label.py : The tests.
"""

from __future__ import annotations

import argparse
import csv
import json
import mimetypes
import secrets
import sys
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
PAGE = HERE / "label.html"
PROPOSAL = HERE / "proposal.csv"
JUDGED = HERE.with_name("hw3") / "labels.csv"
VERDICTS = ("PASS", "RETRY")
REASONS = (
    "the thing is missing",
    "letters or a brand name",
    "a signature",
    "a person or a face",
    "it is not clear what it is",
)
AI = "AI proposal: "
AFTER = "After the AI's proposal: "
MOST_LETTERS = 500  # of one reason

__all__ = ["Item", "Sheet", "main", "read_proposals", "serve"]

type Label = dict[str, str]


@dataclass(frozen=True)
class Item:
    """One thing to label.

    Parameters
    ----------
    id : str
        Its name in the file of the labels.
    media : Path
        A picture, a recording or a video. The ending of the file decides how it is shown.
    must : str
        What has to be there.
    """

    id: str
    media: Path
    must: str


@dataclass
class Sheet:
    """The labels of one person, saved after every answer.

    Parameters
    ----------
    items : sequence of Item
        What the person sees, in this order.
    labels : dict of str to dict
        One row for each item, with at least ``original_brief`` and ``note``. An empty
        ``original_brief`` means that nobody has answered.
    save : callable
        Gets all labels and writes them.
    must_not : str
        What may not be there, the same for all items.
    proposals : mapping of str to dict, optional
        What an AI would say: ``original_brief``, ``note``, and ``where`` with four numbers in percent of
        the picture (left, top, right, bottom). It stays hidden until the person has answered or asks.
    judge : mapping of str to dict, optional
        The verdicts that the labels test: ``original_brief`` and ``note``. The page never shows them
        before the answer.
    early : bool, optional
        May the person ask for the proposal before the own answer?
    take : bool, optional
        May the person take the proposal over with one click? Use False if the labels measure exactly
        this AI.
    rule : str, optional
        The sentence between "PASS, if" and `Item.must`.
    second : str, optional
        A second question with the answers yes and no. It is saved as ``second``.
    reasons : sequence of str, optional
        Short reasons to click on.
    who, said : str, optional
        What the page calls the AI and its reason.

    Raises
    ------
    ValueError
        If items and labels do not have the same names.
    """

    items: Sequence[Item]
    labels: dict[str, Label]
    save: Callable[[dict[str, Label]], None]
    must_not: str = ""
    proposals: Mapping[str, Label] = field(default_factory=dict)
    judge: Mapping[str, Label] = field(default_factory=dict)
    early: bool = True
    take: bool = True
    rule: str = "you clearly see:"
    second: str = ""
    reasons: Sequence[str] = REASONS
    who: str = "the AI"
    said: str = "Its reason"

    def __post_init__(self) -> None:
        names = [item.id for item in self.items]
        if sorted(names) != sorted(self.labels):
            raise ValueError("Items and labels must have the same names, each one once")
        self._lock = threading.Lock()

    def by_a_person(self, name: str) -> bool:
        """Return whether a person has answered. A proposal that was only taken over does not count."""
        label = self.labels[name]
        return bool(label["original_brief"]) and not label["note"].startswith(AI)

    def view(self) -> dict[str, Any]:
        """Return what the page may know now."""
        items = []
        for item in self.items:
            label, done = self.labels[item.id], self.by_a_person(item.id)
            kind = (mimetypes.guess_type(item.media.name)[0] or "image/png").split("/")[0]
            shown = {"id": item.id, "must": item.must, "kind": kind, "verdict": "", "note": ""}
            shown["second"] = label.get("second", "")
            if done:
                shown |= {"verdict": label["original_brief"], "note": label["note"]}
                if item.id in self.judge:
                    found = self.judge[item.id]
                    shown["judge"] = {"verdict": found["original_brief"], "note": found["note"]}
            if item.id in self.proposals:
                shown["has_ai"] = self.early
                if done or label["note"].startswith(AFTER):
                    proposal = self.proposals[item.id]
                    where = [float(number) for number in (proposal.get("where") or "").split()]
                    shown["ai"] = {
                        "verdict": proposal["original_brief"],
                        "note": proposal["note"],
                        "where": where if len(where) == 4 else None,
                    }
            items.append(shown)
        words = {name: getattr(self, name) for name in ("must_not", "rule", "second", "who", "said", "take")}
        return words | {"reasons": list(self.reasons), "items": items}

    def answer(self, name: str, verdict: str, note: str = "", second: str = "") -> None:
        """Write the answer of the person and save it.

        Raises
        ------
        ValueError
            If the name or the verdict is unknown, the second question is open, or the reason is too
            long.
        """
        if name not in self.labels or verdict not in VERDICTS:
            raise ValueError("Unknown name or verdict")
        if self.second and second not in {"yes", "no"}:
            raise ValueError(f"First answer: {self.second}")
        note = " ".join(str(note).split()).removeprefix(AFTER.strip()).strip()
        if len(note) > MOST_LETTERS or note.startswith(AI):
            raise ValueError(f"The reason may have {MOST_LETTERS} letters and not begin with {AI!r}")
        with self._lock:
            old = self.labels[name]
            changed = self.by_a_person(name) and old["original_brief"] != verdict
            helped = name in self.proposals or name in self.judge
            if helped and (changed or old["note"].startswith(AFTER)):
                note = AFTER + note
            new = {**old, "original_brief": verdict, "note": note}
            self._write(name, new | ({"second": second} if self.second else {}))

    def show_proposal(self, name: str) -> None:
        """Let the page show the proposal before the answer, and remember that in the file.

        Raises
        ------
        ValueError
            If there is no proposal for this name.
        """
        if not self.early or name not in self.proposals or name not in self.labels:
            raise ValueError("There is no proposal to show before the answer")
        with self._lock:
            if not self.by_a_person(name):
                self._write(name, {**self.labels[name], "original_brief": "", "note": AFTER})

    def _write(self, name: str, label: Label) -> None:
        self.save({**self.labels, name: label})  # first the file, then the memory
        self.labels[name] = label

    def take_proposals(self) -> int:
        """Use the proposal of the AI for everything that is still open, and return how many.

        The notes say that an AI wrote them, so nobody mistakes them for the labels of a person.
        """
        new = {
            name: {
                **label,
                "original_brief": self.proposals[name]["original_brief"],
                "note": AI + self.proposals[name]["note"],
            }
            for name, label in self.labels.items()
            if not label["original_brief"] and name in self.proposals
        }
        self.save({**self.labels, **new})
        self.labels.update(new)
        return len(new)


def read_proposals(path: Path) -> dict[str, Label]:
    """Return the proposals of the AI, or nothing if there is no such file."""
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as file:
        found = {row["id"]: row for row in csv.DictReader(file)}
    wrong = [name for name, row in found.items() if row["original_brief"] not in VERDICTS]
    if wrong:
        raise ValueError(f"{path.name}: use PASS or RETRY for {', '.join(wrong)}")
    return found


def serve(sheet: Sheet, host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    """Return a server for the page. Start it with ``serve_forever``, its address is ``url``.

    The button "Finish" ends ``serve_forever``.
    """
    key = secrets.token_urlsafe(16)
    media = {item.id: item.media for item in sheet.items}

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status: int, body: bytes = b"", kind: str = "text/plain") -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def data(self, value: Any) -> None:
            self.reply(200, json.dumps(value).encode(), "application/json")

        def known(self, given: str) -> bool:
            if secrets.compare_digest(given.encode(), key.encode()):
                return True
            self.reply(403, b"Open the address that the terminal shows, with its key")
            return False

        def do_GET(self) -> None:
            address = urlsplit(self.path)
            query = parse_qs(address.query)
            if not self.known(query.get("key", [""])[0]):
                return
            if address.path == "/":
                self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif address.path == "/api":
                self.data(sheet.view())
            elif address.path == "/media" and (name := query.get("id", [""])[0]) in media:
                kind = mimetypes.guess_type(media[name].name)[0] or "application/octet-stream"
                self.reply(200, media[name].read_bytes(), kind)
            else:
                self.reply(404)

        def do_POST(self) -> None:
            if not self.known(self.headers.get("X-Key", "")):
                return
            if self.path == "/finish":
                self.data({"finished": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 10_000:
                    raise ValueError("The answer is empty or too long")
                sent = json.loads(self.rfile.read(size))
                if self.path == "/show":
                    sheet.show_proposal(str(sent["id"]))
                else:
                    words = (str(sent.get(name, "")) for name in ("note", "second"))
                    sheet.answer(str(sent["id"]), str(sent["verdict"]), *words)
            except (ValueError, KeyError, TypeError) as error:
                self.reply(400, str(error).encode())
                return
            self.data(sheet.view())

        def log_message(self, *_: Any) -> None:
            """Keep the terminal quiet, so that the address stays in sight."""

    server = ThreadingHTTPServer((host, port), Handler)
    shown = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
    server.url = f"http://{shown}:{server.server_address[1]}/?key={key}"
    return server


def _pictures(path: Path, judged: bool, **more: Any) -> Sheet:
    """Return pictures of homework 3: those that its judge has seen, or the ten for the golden set."""
    sys.path.insert(0, str(HERE))
    import own_run  # noqa: I001  (it adds the folders of the course)
    import media_quality as quality
    import orders
    from batch_costs import picture_brief

    evidence, _ = own_run.proof()
    course = orders.course()
    chosen = list(evidence["reviews"]) if judged else own_run.choose(course, evidence)
    lines = own_run.rows(course, evidence, chosen, picture_brief, own_run.OUT / own_run.RUN)
    lines = [line for line in lines if line["split"] == "golden"]
    if missing := [line["id"] for line in lines if not line["image"].is_file()]:
        raise SystemExit(
            f"These pictures are not on this computer yet: {', '.join(missing)}\n"
            "First, free: bash cohorts/2026/00-homework/rerun.sh hw4/01"
        )
    return Sheet(
        [Item(line["id"], line["image"], line["gift"]) for line in lines],
        quality.read_labels(path, lines, own_run.REFERENCE),
        lambda labels: quality.write_labels(path, labels),
        must_not=lines[0]["brief"].split("Must not show: ")[1].rstrip("."),
        **more,
    )


def our_sheet() -> Sheet:
    """Return the ten pictures of homework 3 that hw4/01 has chosen and loaded."""
    return _pictures(HERE / "labels.csv", judged=False, proposals=read_proposals(PROPOSAL))


def judged_sheet(path: Path = JUDGED) -> Sheet:
    """Return the 20 pictures that the judge of homework 3 has seen.

    The labels test this judge, so its verdict is shown only after the answer of the person. The
    suggestions of another AI are in ``hw3/proposal.csv``, and a person may look at them earlier.
    """
    sys.path.insert(0, str(HERE))
    import own_run

    verdicts = {
        name: {
            "original_brief": review["verdict"],
            "note": " ".join(review["reasons"]) or "no mistake found",
        }
        for name, review in own_run.proof()[0]["reviews"].items()
    }
    proposals = read_proposals(JUDGED.with_name(PROPOSAL.name))
    return _pictures(path, judged=True, proposals=proposals, judge=verdicts)


def compare(sheet: Sheet) -> str:
    """Return how often the person and the judge agree, or what is still open."""
    if still := sum(not sheet.by_a_person(item.id) for item in sheet.items):
        return f"{still} are still open. The comparison comes when all are labeled."
    pairs = [
        (sheet.labels[item.id]["original_brief"], sheet.judge[item.id]["original_brief"])
        for item in sheet.items
    ]
    alone = [
        pair
        for item, pair in zip(sheet.items, pairs, strict=True)
        if not sheet.labels[item.id]["note"].startswith(AFTER)
    ]
    return (
        f"You and the judge said the same for {sum(a == b for a, b in pairs)} of {len(pairs)}.\n"
        f"Only you said PASS: {pairs.count(('PASS', 'RETRY'))}. "
        f"Only the judge said PASS: {pairs.count(('RETRY', 'PASS'))}.\n"
        f"Without any help you wrote {len(alone)} labels. There you agree in {sum(a == b for a, b in alone)}."
    )


def main(arguments: Sequence[str] | None = None, sheet: Sheet | None = None) -> None:
    """Show the page until the person presses "Finish", or take over the proposals of the AI."""
    parser = argparse.ArgumentParser(description="Label pictures or recordings in the browser.")
    parser.add_argument(
        "what",
        nargs="?",
        default="hw4",
        choices=("hw4", "hw3", "hw3-learn-media"),
        help="the 10 pictures of hw4, the 20 judged pictures of hw3, or the recordings of our own project",
    )
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 inside plain Docker")
    parser.add_argument("--port", type=int, default=8765, help="8888 inside plain Docker")
    parser.add_argument(
        "--take-proposal",
        action="store_true",
        help="use the AI's proposal for all open pictures, marked as written by an AI",
    )
    options = parser.parse_args(arguments)
    if sheet is None and options.what == "hw3-learn-media":
        sys.path.insert(0, str(HERE.with_name("hw3-learn-media")))
        from studio.listen import recordings, report

        sheet = recordings()
    elif sheet is None and options.what == "hw3":
        sheet = judged_sheet()

        def report() -> str:
            return compare(sheet)
    else:
        sheet, report = sheet or our_sheet(), None
    if options.take_proposal:
        if not (sheet.early and sheet.take):
            raise SystemExit("Here the labels measure the AI, so they cannot be taken from it")
        print(f"{sheet.take_proposals()} labels are taken from the AI. Their notes say so.")
        return
    try:
        server = serve(sheet, options.host, options.port)
    except OSError as error:
        raise SystemExit(f"Port {options.port} is not free ({error}). Use: --port 8766") from error
    print(f"\nOpen this address in your browser:\n\n    {server.url}\n")
    print("Each answer is saved at once. Press Finish on the page when you are done.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    done = sum(sheet.by_a_person(item.id) for item in sheet.items)
    print(f"{done} of {len(sheet.items)} are labeled by a person")
    if report:
        print(report())


if __name__ == "__main__":
    main()
