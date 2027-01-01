# Homework 2, optional part: a test with learn-media (my notes)

> **No homework needs this folder.** The homework is in [`hw2`](../hw2/README.md), and its answers are in [ANSWERS.md](../ANSWERS.md).
> These two notebooks use the engine of `learn-media`, a private project that is built and reviewed in
> [its own repository](https://github.com/celik-muhammed/learn-media). So only its owner can run them. Everybody can read their
> saved outputs, and `bash cohorts/2026/00-homework/rerun.sh check` runs the tests of the judge without it.
> Written with the help of an AI, checked on 2027-01-01.

> **New here, or a new chat?** [START-HERE.md](../START-HERE.md) has the results, the decisions with their reasons, and what the next projects can take.

> **Step by step:** [CHECKLIST.md](CHECKLIST.md) has the same as boxes to tick: how to make it, how to review it, and who does what, a person or an AI.

The homework is the exercise. Here the same steps make real pictures about machine learning.

## Contents

- [The files](#the-files)
- [The process](#the-process)
- [Install learn-media](#install-learn-media)
- [Run it](#run-it)
- [Troubleshooting](#troubleshooting)
- [Why the judge is built like this](#why-the-judge-is-built-like-this)
- [What the real runs showed](#what-the-real-runs-showed)

## The files

| File | What it does | State |
|---|---|---|
| [`03-gpu-tools-project.ipynb`](03-gpu-tools-project.ipynb) | an agent makes pictures for *support vector machines* | ✅ real run on 31 December: 4 pictures, one job, about $0.30 (estimate) |
| [`media_tools.py`](media_tools.py) | the three tools of the agent, one limit, a log | 33 tests in [`test_media_tools.py`](test_media_tools.py) |
| [`04-judge-loop-project.ipynb`](04-judge-loop-project.ipynb) | tests a judge, compares it with a person, decides | ✅ three real runs on 31 December. Decision: picture `e56e0b` is accepted, see [what the runs showed](#what-the-real-runs-showed) |
| [`judge_tools.py`](judge_tools.py) | test pictures with known answers, the judge, the decision | 30 tests in [`test_judge_tools.py`](test_judge_tools.py) |
| [`labels-svm.json`](labels-svm.json) | the answers of the person | proposed by an AI, confirmed by the owner. For the study a person has to answer first |

## The process

```mermaid
flowchart LR
    F["1. Facts<br/>computed, with source"] --> W["2. Wave<br/>agent, limit, job"]
    W --> L["3. Labels<br/>by a person"]
    L --> J["4. Judge<br/>measured against the labels"]
    J --> D{"5. All questions<br/>right?"}
    D -->|yes| R["Record with receipt"]
    D -->|"no, tries left"| W
    D -->|"no, none left"| X["Exact plot by code"]
```

| Lesson of the homework | What our project does |
|---|---|
| The agent praised a bow that was not there | The agent never describes a picture. The report comes from receipts |
| A limit in the code held, a limit in the prompt did not | One limit for all waves together, saved in files, open jobs counted with their worst case |
| Starting costs more than drawing | One job for many ideas. A finished picture is never made again |
| An old brief gave a clean number for the wrong question | Prompt, plot, seed and model give a picture its name, so a change gives a new name |
| The judge knows only the brief | Each idea has its own yes or no questions, and one right answer must be "no" |
| 15 of 15 on three pictures proves little | A person labels first, without knowing how the picture was made |

**Why not [Sana](https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers) as in the homework?** learn-media already has an engine with jobs, limits and receipts, and it uses FLUX.2 klein.
A second engine would repeat all of that. This way we also compare "words alone" with "words and exact plot", which is the
question of the research project, and the pilot of learn-media can take these pictures over.

## Install learn-media

Only this folder needs it. `hw1`, `hw2`, `hw3` and [`hw3-learn-media`](../hw3-learn-media/README.md#install) work without it.

`learn-media` is a **private** repository, so GitHub must know you. Clone it once, in the terminal where your GitHub login works (usually your own
computer and not the container, because the container sees the same folder):

```bash
cd "$(git rev-parse --show-toplevel)"
git clone --branch claude/nebius-pilot https://github.com/celik-muhammed/learn-media out/learn-media
```

There is nothing more to install: each command below gives the folder to `uv` with `--with-editable`, and `uv` adds the packages. Git ignores `out/`, so the
private code never gets into this public repository.

Is it right? This runs the 63 tests of this folder, without an account and without cost:

```bash
cd "$(git rev-parse --show-toplevel)"
uv run --extra notebooks --with pytest --with-editable "out/learn-media[data-science,nebius]" \
  python -m pytest -q -p no:cacheprovider cohorts/2026/00-homework/hw2-learn-media
```

| What you see | Why | What to do |
|---|---|---|
| `Repository not found` or a question for a password | GitHub does not know you here. It [takes no password](https://docs.github.com/en/get-started/git-basics/about-remote-repositories#cloning-with-https-urls) for this. | Log in with [`gh auth login`](https://cli.github.com/manual/gh_auth_login) and then `gh auth setup-git`, or clone with VS Code. |
| `Remote branch claude/nebius-pilot not found` | The work was merged, and the branch is gone. | Leave out `--branch claude/nebius-pilot`. |
| `destination path 'out/learn-media' already exists` | You have it already. | Get the newest files: `git -C out/learn-media pull` |
| `learn-media is not in: ...` | The folder is somewhere else. | Put `LEARN_MEDIA=<your folder>` before the command, and name the same folder after `--with-editable`. |

The language models also need `NEBIUS_API_KEY` in `02-multi-agent-media-workflows/code/.env`, as in homework 2. A real run needs the
[login and the bucket](../README.md#part-0--one-time-setup) too.

## Run it

First [install learn-media](#install-learn-media).

Then the [helper](../README.md#quick-rerun) has one line for each step: the dry run, the real run, and the judge.

```bash
bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/03
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/03 real
```

```bash
bash cohorts/2026/00-homework/rerun.sh hw2-learn-media/04
```

The same without the helper, and what it means:

**Dry run.** No GPU, no money, only some calls to the language model:

```bash
uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2-learn-media/03-gpu-tools-project.ipynb
```

**Real run.** About $0.18 (an estimate), never more than $1.56 for its one job:

```bash
HW2_REAL=yes uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2-learn-media/03-gpu-tools-project.ipynb
```

**No machine free?** Then the job waits for about 30 minutes, ends with `NotEnoughResources` and costs nothing. The notebook
stops and says so. Put `HW2_GPU=h100-spot` before the same command to use an H100 spot machine: about $0.25 (an estimate from
the price of November). A spot price has no upper limit, so look at the
[price of today](https://nebius.com/spot-prices) first.

**Job deleted by hand?** Then the notebook stops, because it cannot know what the job has cost. Look at the cost under
**Billing → Usage** and close the job in the book, here with $0:

```bash
uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python cohorts/2026/00-homework/hw2-learn-media/media_tools.py close hw2-21f906f3-002 --usd 0 --why "deleted before it got a machine"
```

It refuses to close a job that the cloud still knows.

**What is it doing?** In a second terminal: `tail -f out/learn-media/runs/hw2-progress.txt`

**Notebook 04, the judge.** No GPU, about 30 calls to language models. First write your answers into `labels-svm.json`,
because the judge's answers about our pictures stay hidden until then:

```bash
uv run --extra notebooks --with-editable "out/learn-media[data-science,nebius]" \
  python -m nbconvert --to notebook --execute --inplace cohorts/2026/00-homework/hw2-learn-media/04-judge-loop-project.ipynb
```

> [!NOTE]
> **Notebook 04 starts no Job and no Endpoint**, so the Jobs and Endpoints pages of Nebius show nothing. It runs on your
> computer and sends the pictures to language models in Nebius [Token Factory](https://tokenfactory.nebius.com/). Only notebook 03 starts a GPU Job.

**What is it doing?** In a second terminal, count the saved answers:

```bash
watch -n 2 'grep -c "\"model\"" cohorts/2026/00-homework/hw2-learn-media/judge-memory.json'
```

The file keeps the answers of earlier runs, so look at how much the number grows. After a change of the questions,
a full run adds 30:

| Step | New answers |
|---|---|
| first model, 9 test pictures | 9 |
| second model, 9 test pictures | 9 |
| the best model, your 4 pictures, 3 times each | 12 |

- **The number stands still:** the model is probably busy. The notebook asks again, for up to about 6 minutes per answer.
- **You stopped it:** saved answers are not lost. Start the same command again, and only the missing ones are asked.
- **It ends below 30:** an answer is missing, no judge passed the test, or the questions did not change.

## Troubleshooting

Login, busy judge and bucket: [troubleshooting of homework 2](../hw2/README.md#troubleshooting). These messages come only here:

| What you see | Why | What to do |
|---|---|---|
| `NotEnoughResources` | No machine was free. It costs nothing. | Try later, or use [`HW2_GPU=h100-spot`](#run-it). |
| `There is no open job ...` or `The cloud still knows ...` | Messages of `media_tools.py close`. | See "Job deleted by hand?" in [Run it](#run-it). |

## Why the judge is built like this

| Choice | Reason | Source |
|---|---|---|
| Test the judge on pictures with known answers | "test a judge on images with known verdicts before you trust it" | [lesson 2.4](../../../../02-multi-agent-media-workflows/04-judge-loop.md) |
| Fewest wrong `PASS` first, then right answers, then tokens | a wrong `PASS` is the worse mistake | lesson 2.4 |
| One pinned model, no fallback | a fallback is "a model you didn't test" | lesson 2.4 |
| Rules in code | "Nothing in the prompt makes it do that" | lesson 2.4 |
| A model with an error cannot win | "leave that model out: it can't be your judge" | lesson 2.4 |
| The test pictures are drawn by code | our own addition: the right answers are computed, so no label can be wrong by opinion | [`judge_tools.py`](judge_tools.py) |
| The judge only answers questions, code gives the verdict | our own addition: we see which question failed | [`judge_tools.py`](judge_tools.py) |

## What the real runs showed

| Finding | What it means |
|---|---|
| Only `GLM-5.3-Flash` may judge: 29 of 31 test answers right. `Nemotron-3.5-Super-VL` had 26 and refused a right picture | The test finds differences that three pictures did not show |
| GLM said "exactly 2 rings" for the picture with three | It refused that picture only because of a second, also wrong, answer. So counting is its weak side |
| Picture `ce435b` got `PASS` three times, but it has an extra group of dots | Our four questions did not ask about extra dots. Repaired with a fifth question and a test picture with an extra group. In the second run GLM found the extra group in the test picture and in all three looks at `ce435b` |
| One call gave no answer, and our code counted that as a mistake of the picture | Repaired: it stays `OPEN`, and only this answer is asked again |
| Second run: the good picture `e56e0b` got `RETRY`, because one of three looks said that dots are between the dashed lines | The judge meant the two ringed dots **on** the dashed lines. It made the same mistake with the correct test picture `right-2`. Question 3 did not say if such dots count, so we changed the question, not the picture: "A dot on a dashed line does not count." |
| Third run: GLM gave 44 of 44 right test answers, `e56e0b` got `PASS` three times, and the other three pictures got `RETRY` | The clearer question works. Nine test pictures and one idea are still a small test |
| Third run: one of three looks did not see the extra group in `ce435b` | One look is not enough. The rule "all three looks must be right" caught it |

> [!NOTE]
> The test pictures look like exact plots. A judge that passes this test can still be wrong about hand-drawn pictures.
> That is why your own answers count as well.

> [!IMPORTANT]
> Keep the folder `out/learn-media`. Its `store/` and `runs/` hold the pictures, the receipts and the money that is spent.
> Without `runs/` the limit begins again at zero.
