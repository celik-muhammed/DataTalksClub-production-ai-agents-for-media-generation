"""Each folder has a checklist of the same form, and its numbers and packages are the real ones."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

HERE = Path(__file__).parent
LISTS = [HERE / "CHECKLIST.md", *sorted(HERE.glob("hw*/CHECKLIST.md"))]
SECTIONS = [
    "Contents", "TL;DR", "Crucial lessons", "The logic", "What you need", "Make it", "Review it",
    "Gotchas", "Use it in another project", "Sources",
]  # fmt: skip
BOX = re.compile(r"- \[ \] \*\*([MR])(\d+) · (👤 person|🤖 AI|👥 both)\*\* .+ \*Done when:\* .+")
every = pytest.mark.parametrize("path", LISTS, ids=lambda path: str(path.relative_to(HERE)))


def test_every_folder_has_a_checklist():
    folders = {path.parent for path in HERE.glob("hw*/README.md")}
    assert {path.parent for path in LISTS} == folders | {HERE}
    main = (HERE / "CHECKLIST.md").read_text("utf-8")
    for folder in folders:
        assert f"({folder.name}/CHECKLIST.md)" in main
        assert "(CHECKLIST.md)" in (folder / "README.md").read_text("utf-8"), folder.name


@every
def test_all_have_the_same_sections(path):
    heads = re.findall(r"^## (.+)$", path.read_text("utf-8"), re.M)
    assert [head for head in heads if head in SECTIONS] == SECTIONS


@every
def test_each_box_says_who_does_it_and_when_it_is_done(path):
    text = path.read_text("utf-8")
    boxes = [line for line in text.splitlines() if line.lstrip().startswith("- [")]
    boxes = [line for line in boxes if "](#" not in line]  # not the contents
    found = [BOX.fullmatch(line) for line in boxes]
    assert all(found), [line for line, match in zip(boxes, found, strict=True) if not match]
    for kind in "MR":
        numbers = [int(match[2]) for match in found if match[1] == kind]
        assert numbers == list(range(1, len(numbers) + 1))
        assert numbers
    assert any(match[1] == "R" and match[3] == "👤 person" for match in found)  # a person looks


@every
def test_the_numbers_stand_in_the_notes_too(path):
    """A number that changes in the notes must not stay behind in a checklist."""
    pages = {path.parent / "README.md", HERE / "README.md", HERE / "START-HERE.md"}
    if path.parent == HERE:  # the main list speaks about all folders
        pages |= set(HERE.glob("hw*/README.md"))
    notes = "".join(page.read_text("utf-8") for page in pages)
    text = path.read_text("utf-8")
    for number in re.findall(r"\$\d[\d.]*\d|\$\d|\b\d+\.\d+ s\b|\b\d+ of \d+\b", text):
        assert number in notes, number


@every
def test_the_packages_are_the_ones_of_the_project(path):
    real = (HERE.parents[2] / "pyproject.toml").read_text("utf-8") + (HERE / "rerun.sh").read_text(
        "utf-8"
    )
    packages = re.findall(r"`([\w.\-]+(?:\[[\w,\-]+\])?>=[^`]+)`", path.read_text("utf-8"))
    assert packages or path.parent.name == "hw3-learn-media"
    for package in packages:
        assert package in real, package


@every
def test_each_command_is_in_the_helper(path):
    names = {line.split()[0] for line in (HERE / "rerun.sh").read_text("utf-8").splitlines() if line}
    for name in re.findall(r"rerun\.sh (\S+?)(?: real)?`", path.read_text("utf-8")):
        assert name in names, name
