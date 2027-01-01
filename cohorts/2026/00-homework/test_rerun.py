"""Tests of ``rerun.sh`` with imitated programs: no GPU, no network, and no real repository."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).parent
PLACE = "cohorts/2026/00-homework"
LINES = re.search(r'LIST="\n(.*?)\n"', (HERE / "rerun.sh").read_text("utf-8"), re.S)[1].splitlines()
NOTEBOOKS = {line.split()[0]: line.split()[1:4] for line in LINES}
UV = """#!/bin/bash
printf '%s\\n' "$@" > "$LOG"
echo "HW2=${HW2_REAL:-} HW3=${HW3_REAL:-} HW4=${HW4_REAL:-} VIDEOS=${HW3_VIDEOS:-} AWS=$AWS_PROFILE" >> "$LOG"
[ -z "${VIRTUAL_ENV:-}" ] || echo "warning: VIRTUAL_ENV does not match" >&2
[ -z "${BREAK:-}" ] || exit 1
echo "a result" >> "${!#}"
"""


@pytest.fixture
def repo(tmp_path):
    """Return a copy of the folder in a repository of its own, and a function that runs the script."""
    tools, work = tmp_path / "bin", tmp_path / "work"
    tools.mkdir()
    for name, text in {"uv": UV, "nebius": "#!/bin/bash\necho nebius $*\n"}.items():
        (tools / name).write_text(text)
        (tools / name).chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HW", "AWS", "GIT"))} | {
        "PATH": f"{tools}:{os.environ['PATH']}",
        "LOG": str(tmp_path / "log"),
        "GIT_CONFIG_GLOBAL": str(tmp_path / "config"),
    }

    def git(*args, at=work):
        return subprocess.run(
            ["git", *args], cwd=at, env=env, check=True, capture_output=True, text=True
        ).stdout

    git("config", "--global", "user.name", "test", at=tmp_path)
    git("config", "--global", "user.email", "test@example.com", at=tmp_path)
    git("init", "-q", "--bare", "-b", "homework", "origin", at=tmp_path)
    git("clone", "-q", "origin", "work", at=tmp_path)
    for _, _, file in NOTEBOOKS.values():
        path = work / PLACE / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}\n")
    shutil.copy(HERE / "rerun.sh", work / PLACE)
    (work / "00-homework").symlink_to(PLACE)
    git("checkout", "-q", "-B", "homework")
    git("add", "-A")
    git("commit", "-qm", "start")
    git("push", "-q", "origin", "homework")

    def run(*args, at=work, **more):
        (tmp_path / "log").unlink(missing_ok=True)
        done = subprocess.run(
            ["bash", str(work / PLACE / "rerun.sh"), *args],
            cwd=at, env=env | more, capture_output=True, text=True,
        )  # fmt: skip
        log = tmp_path / "log"
        return done, log.read_text().splitlines() if log.exists() else []

    run.git, run.work, run.env = git, work, env
    return run


def test_every_notebook_is_there():
    assert len(NOTEBOOKS) == 19
    for _, _, file in NOTEBOOKS.values():
        assert (HERE / file).is_file()
    listed = {HERE / file for _, _, file in NOTEBOOKS.values()}
    assert listed == set(HERE.glob("hw*/*.ipynb"))


def test_an_old_path_of_the_environment_gives_no_warning(repo):
    done, _ = repo("hw3/03", VIRTUAL_ENV="/another/place/.venv")
    assert done.returncode == 0 and "VIRTUAL_ENV" not in done.stderr


@pytest.mark.parametrize("name", ["hw3", "hw3-learn-media"])
def test_label_saves_the_folder_with_the_labels(repo, name):
    done, _ = repo("label", name, "--port", str(repo.work / PLACE / name / "labels.csv"))
    assert done.returncode == 0
    last = repo.git("log", "-1", "--format=%s", "origin/homework").strip()
    assert last == f"Run again: labels of {name}"


def test_label_starts_the_page_and_saves_the_labels(repo):
    page = repo.work / PLACE / "hw4/label.py"
    done, log = repo("label", "--port", str(page.parent / "labels.csv"))  # the imitated uv writes there
    assert done.returncode == 0, done.stderr
    assert log[:5] == ["run", "--extra", "notebooks", "python", str(page)] and log[5] == "--port"
    assert repo.git("log", "-1", "--format=%s", "origin/homework").strip() == "Run again: labels of hw4"
    assert "a result" in repo.git("show", f"origin/homework:{PLACE}/hw4/labels.csv")


def test_without_a_name_it_only_shows_the_list(repo):
    done, log = repo()
    assert done.returncode == 0 and not log
    assert all(name in done.stdout for name in NOTEBOOKS)


@pytest.mark.parametrize("name", [n for n, (cost, *_) in NOTEBOOKS.items() if cost == "paid"])
def test_a_paid_notebook_needs_the_word_real(repo, name):
    done, log = repo(name)
    assert done.returncode == 2 and not log
    assert f"rerun.sh {name} real" in done.stderr
    done, log = repo(name, "real")
    assert done.returncode == 0 and log
    assert "nebius ai endpoint list" in done.stdout and "nebius ai job list" in done.stdout


def test_only_the_word_real_may_order(repo):
    _, log = repo("hw3-learn-media/07.1", HW3_REAL="yes")  # left over from an earlier command
    assert "HW3= " in log[-1]
    _, log = repo("hw4/01", HW4_REAL="yes")
    assert "HW4= " in log[-1]
    _, log = repo("hw3-learn-media/07.1", "real")
    assert "HW3=yes" in log[-1]
    _, log = repo("hw4/01", "real")
    assert "HW4=yes" in log[-1]


def test_it_runs_saves_and_pushes(repo):
    done, log = repo("hw3-learn-media/07.2", at=repo.work / PLACE / "hw3-learn-media", HW3_VIDEOS="all")
    assert done.returncode == 0, done.stderr
    assert log[:9] == [
        "run", "--extra", "notebooks", "--with", "scikit-learn>=1.5,<2", "--with", "vega_datasets>=0.9,<1",
        "--with", "imageio-ffmpeg>=0.5,<1",
    ]  # fmt: skip
    assert log[-2].endswith(f"{PLACE}/hw3-learn-media/07.2-video-generation.ipynb")
    assert "VIDEOS=all AWS=nebius" in log[-1]
    assert repo.git("log", "-1", "--format=%s", "origin/homework").strip() == "Run again: hw3-learn-media/07.2"
    assert repo.git("status", "--porcelain") == ""


def test_a_newer_commit_on_github_is_no_problem(repo, tmp_path):
    repo.git("clone", "-q", "origin", "other", at=tmp_path)
    other = tmp_path / "other"
    (other / "new.txt").write_text("new")
    repo.git("add", "-A", at=other)
    repo.git("commit", "-qm", "somebody else", at=other)
    repo.git("push", "-q", "origin", "homework", at=other)
    done, _ = repo("hw3/03")
    assert done.returncode == 0, done.stderr
    assert (repo.work / "new.txt").exists()
    assert repo.git("rev-parse", "HEAD") == repo.git("rev-parse", "origin/homework")


@pytest.mark.parametrize("known", [False, True])
def test_a_notebook_that_is_new_on_github_runs_at_once(repo, tmp_path, known):
    """The old script does not know the name, or the old packages. It gets the new one and starts again."""
    repo.git("clone", "-q", "origin", "other", at=tmp_path)
    script = tmp_path / "other" / PLACE / "rerun.sh"
    old, new = "hw4-learn-media/01 ", "hw3/03 " if known else "hw9/01 "
    line = f"{new} free - hw3/03-batch-costs.ipynb brand-new>=1\n"
    kept = [x for x in script.read_text().splitlines(True) if not (known and x.startswith("hw3/03 "))]
    script.write_text("".join(kept).replace(f"\n{old}", f"\n{line}{old}"))
    repo.git("commit", "-qam", "a new notebook", at=script.parent)
    repo.git("push", "-q", "origin", "homework", at=script.parent)
    done = subprocess.run(
        ["bash", f"{PLACE}/rerun.sh", new.strip()], cwd=repo.work, env=repo.env, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.count("It starts again") == 1 and "There is no notebook" not in done.stderr
    assert "brand-new>=1" in (tmp_path / "log").read_text()
    assert repo.git("log", "-1", "--format=%s", "origin/homework").strip() == f"Run again: {new.strip()}"


def test_two_versions_of_one_file_leave_no_half_merge(repo, tmp_path):
    repo.git("clone", "-q", "origin", "other", at=tmp_path)
    other, file = tmp_path / "other", f"{PLACE}/hw3/03-batch-costs.ipynb"
    (other / file).write_text("another result\n")
    repo.git("commit", "-qam", "the same file", at=other)
    (tmp_path / "bin" / "uv").write_text(  # the other computer pushes while this notebook runs
        f"#!/bin/bash\necho mine > '{repo.work / file}'\ngit -C '{other}' push -q origin homework\n"
    )
    done, _ = repo("hw3/03")
    assert done.returncode == 1 and "-X ours" in done.stderr
    assert repo.git("status", "--porcelain") == ""
    assert (repo.work / file).read_text() == "mine\n"
    repo.git("pull", "--no-rebase", "--no-edit", "-X", "ours", "origin", "homework")
    repo.git("push", "origin", "homework")
    assert (repo.work / file).read_text() == "mine\n"


def test_a_broken_notebook_saves_nothing(repo):
    before = repo.git("rev-parse", "origin/homework")
    done, _ = repo("hw3/03", BREAK="yes")
    assert done.returncode != 0
    assert repo.git("rev-parse", "origin/homework") == before == repo.git("rev-parse", "HEAD")


def test_without_a_github_login_the_result_stays_in_a_commit(repo):
    repo.git("remote", "set-url", "--push", "origin", "/nowhere")
    done, _ = repo("hw3/03")
    assert done.returncode == 1 and "git push origin homework" in done.stderr
    assert repo.git("log", "-1", "--format=%s").strip() == "Run again: hw3/03"


def test_every_line_in_the_notes_is_right():
    for path in [
        *HERE.glob("*.md"),
        *HERE.glob("hw*/README.md"),
        HERE / "../../../.devcontainer/README.md",
    ]:
        for words in re.findall(r"00-homework/rerun\.sh ([^`&\n]+)", path.read_text("utf-8")):
            words = words.removesuffix(" --host 0.0.0.0 --port 8888")  # a label page in the container
            name, *real = words.split()
            if words in {"check", "label", "label hw3", "label hw3-learn-media"}:
                continue
            assert name in NOTEBOOKS and real in ([], ["real"]), (path.name, words)
            assert NOTEBOOKS[name][0] != "paid" or real, (path.name, words)


def test_it_can_leave_github_alone(repo):
    before = repo.git("rev-parse", "HEAD")
    done, _ = repo("hw3/03", NO_PUSH="1")
    assert done.returncode == 0
    assert repo.git("rev-parse", "HEAD") == before


@pytest.mark.parametrize("args", [("hw3/7",), ("hw3-learn-media/07", "yes"), ("hw3-learn-media/07", "real", "more")])
def test_a_wrong_word_is_refused(repo, args):
    done, log = repo(*args)
    assert done.returncode == 2 and not log


def test_the_check_needs_no_branch_and_saves_nothing(repo):
    repo.git("switch", "-qc", "other")
    before = repo.git("rev-parse", "HEAD")
    done, log = repo("check", at=repo.work / PLACE)
    assert done.returncode == 0, done.stderr
    assert "pytest" in log and PLACE in log and "HW2= HW3=" in log[-1]
    assert repo.git("rev-parse", "HEAD") == before
    assert repo("check", "real")[0].returncode == 2


def test_another_branch_is_refused(repo):
    repo.git("switch", "-qc", "other")
    done, log = repo("hw3/03")
    assert done.returncode == 2 and not log and "git switch homework" in done.stderr


def test_our_homework_2_project_needs_the_engine(repo):
    done, log = repo("hw2-learn-media/03")
    assert done.returncode == 2 and not log and "hw2-learn-media/README.md" in done.stderr
    (repo.work / "out/learn-media").mkdir(parents=True)
    done, log = repo("hw2-learn-media/03", "real", NO_PUSH="1")
    assert done.returncode == 0, done.stderr
    assert log[3:5] == ["--with-editable", "out/learn-media[data-science,nebius]"]
    assert "HW2=yes" in log[-1]


@pytest.mark.parametrize(
    ("old", "new"), [("hw3/07.2", "hw3-learn-media/07.2"), ("hw3/08", "hw3-learn-media/08")]
)
def test_an_old_name_finds_the_new_folder(repo, old, new):
    done, log = repo(old)
    assert done.returncode == 0, done.stderr
    assert log[-2].endswith(NOTEBOOKS[new][2])
    assert repo.git("log", "-1", "--format=%s").strip() == f"Run again: {new}"


def test_the_course_folders_hold_only_course_notebooks():
    own = {name for name in NOTEBOOKS if "-learn-media/" in name}
    assert {n for n in NOTEBOOKS if n not in own} == {
        "hw1", "hw2/03", "hw2/04", "hw3/01", "hw3/02", "hw3/03", "hw3/04", "hw3/05",
        "hw4/01", "hw4/02", "hw4/03",
    }  # fmt: skip
