# The container for the course

> A place where `python`, `uv`, `nebius` and `aws` all work, in a terminal and in Jupyter. It repairs three errors of modules 1 and 2:
> `No project`, `'nebius'` not found, `'aws'` not found. Written with the help of an AI, checked on 2027-01-01.

## Contents

- [TL;DR](#tldr)
- [Quick start](#quick-start)
- [Which way fits you?](#which-way-fits-you)
- [Docker Compose](#docker-compose)
- [Commands](#commands)
- [Settings](#settings)
- [Troubleshooting](#troubleshooting)
- [What was tried, and what not](#what-was-tried-and-what-not)
- [Other systems](#other-systems)
- [Security](#security)
- [The files](#the-files)
- [Sources](#sources)

## TL;DR

1. **Start a container** with two volumes, so that your login and your storage key survive.
2. **Run one line in it,** after every start: `bash .devcontainer/mediactl setup && export AWS_PROFILE=nebius`. You can run it again at any time.
3. **Run a notebook:** `bash cohorts/2026/00-homework/rerun.sh`, without a name, shows the list.
4. **Stop what costs money.** Closing the container does not stop an Endpoint or a Job at Nebius.

```mermaid
flowchart LR
    A["docker run<br/>with two volumes"] --> B["mediactl setup"]
    B --> C["programs<br/>nebius, aws, uv"]
    C --> D["Python packages<br/>from uv.lock"]
    D --> E["login<br/>only if it is gone"]
    E --> F{"check:<br/>login, bucket, .env"}
    F -- PASS --> G["run a notebook"]
    F -- FAIL --> H["repair the line,<br/>run setup again"]
    H --> B
```

## Quick start

For every new plain container and after every pause. This is the way of our homeworks, with the image `pytorch/pytorch` as root.

> [!NOTE]
> **The very first time** you also need your `.env`, a bucket and a storage key: [Part 0](../cohorts/2026/00-homework/README.md#part-0--one-time-setup).

**1. On your computer,** in the main folder of the repository. PowerShell:

```powershell
docker run -it --gpus all `
  -p 127.0.0.1:8888:8888 `
  --mount "type=bind,source=$((Get-Location).Path),target=/work" `
  --mount "type=volume,source=media-agents-nebius,target=/root/.nebius" `
  --mount "type=volume,source=media-agents-aws,target=/root/.aws" `
  --workdir /work --entrypoint /bin/bash `
  pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime
```

<details>
<summary>The same for Linux and macOS</summary>

```bash
docker run -it --gpus all \
  -p 127.0.0.1:8888:8888 \
  --mount "type=bind,source=$PWD,target=/work" \
  --mount "type=volume,source=media-agents-nebius,target=/root/.nebius" \
  --mount "type=volume,source=media-agents-aws,target=/root/.aws" \
  --workdir /work --entrypoint /bin/bash \
  pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime
```
</details>

No NVIDIA GPU: leave out `--gpus all`. The homeworks do not need one, because their GPUs are at Nebius.

**2. In the container.** One command installs what is missing, asks for the login only if it is gone, and checks everything:

```bash
cd /work
bash .devcontainer/mediactl setup && export AWS_PROFILE=nebius
```

At the end it must say `Ready`. What the lines of the check mean:

| Line | `PASS` means | If not |
|---|---|---|
| `tools` | `nebius` and `aws` are installed | run `setup` again |
| `nebius` | the login works | [log in again](#log-in-again) |
| `s3` | your bucket can be read | [other messages](#other-messages) |
| `notebooks` | the notebooks use the same bucket | `WARN`: repair `BUCKET` in `02-multi-agent-media-workflows/code/.env` |
| `api-key` | there is a `NEBIUS_API_KEY` for agent and judge. It is not tested and never shown | `WARN`: write it into the same file |

**3. Run a notebook.** One line for each one is in [Quick rerun](../cohorts/2026/00-homework/README.md#quick-rerun), for example:

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2
```

**Or open Jupyter** in the browser, with the address that it prints:

```bash
uv run --extra notebooks python -m jupyterlab --ip=0.0.0.0 --port=8888 --allow-root --no-browser
```

**4. At the end,** nothing may be `RUNNING`, because it costs money:

```bash
nebius ai endpoint list && nebius ai job list
```

## Which way fits you?

| You have | Use | Why |
|---|---|---|
| Docker, and you want it simple | [Quick start](#quick-start), a plain container | no image to build. This is the way that we use |
| Docker, and you want everything built into one image | [Docker Compose](#docker-compose) | not root, fewer rights, Jupyter starts by itself |
| VS Code with Docker or Podman | Dev Containers: "Reopen in Container", or pick `.devcontainer/gpu/devcontainer.json` for an NVIDIA GPU | volumes and start command come from `devcontainer.json` |
| a GitHub account and no Docker | Codespaces, without a GPU | nothing to install. Secrets make the profiles new |

A plain container has no start command, so `mediactl setup` does that work. In the other ways the programs are in the image, and `mediactl init` runs at
each start.

## Docker Compose

Needs Docker Compose 2.24+ (the optional `.env` uses `required: false`). Same commands in PowerShell and bash:
```bash
# 1. Course values: copy .devcontainer/env.example to .env (main folder of the repository) and fill it in.
# 2. Start (CPU)
docker compose -f .devcontainer/compose.yaml up --build
# 2b. Start (NVIDIA GPU)
docker compose -f .devcontainer/compose.yaml -f .devcontainer/compose.gpu.yaml up --build
# 3. Jupyter URL + token are printed in the log
docker compose -f .devcontainer/compose.yaml logs dev
```
First-time credentials (kept in named volumes, so they survive `down`, rebuilds and image updates):
```bash
docker compose -f .devcontainer/compose.yaml run --rm dev aws configure --profile nebius
```
For Nebius, prefer a service-account key locally too: single-line the JSON (`jq -c . credentials.json`) into `.env` as
`NEBIUS_SERVICE_ACCOUNT_CREDENTIALS='...'` plus `NEBIUS_PROJECT_ID`, or mount the file and set `NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE`.
The interactive `mediactl auth` login redirects to a random `127.0.0.1` port inside the container, which Compose does not publish.
Check anything with `docker compose -f .devcontainer/compose.yaml run --rm dev bash .devcontainer/mediactl doctor`.

- `docker compose ... down` keeps your credentials; `down -v` deletes them.
- No NVIDIA GPU, or on macOS: use only the first file.
- Linux hosts with a uid other than 1000: `HOST_UID=$(id -u) HOST_GID=$(id -g) docker compose ... up --build`.
- Compose ignores the `docker` policy option; to build images, use the host's Docker.

## Commands

`bash .devcontainer/mediactl <command>`

| Command | What it does |
|---|---|
| `setup [extra ...]` | plain container: programs, packages, login, settings, check. `setup notebooks gpu` also loads torch, for models on your own GPU |
| `doctor` | shows the machine, then checks login, bucket and the `.env` of the notebooks. It changes nothing |
| `cloud [--deep]` | only the second half of `doctor`. `--deep` also writes, reads and deletes one tiny file in the bucket |
| `runtime [--json] [--torch]` | only the first half: processor, memory, GPU, programs |
| `auth` | login at Nebius, once for each volume |
| `init [--force]` | writes the settings of `aws` and turns the Nebius profile on |
| `gen [--check]` | makes the files of Dev Containers and Compose again from `policy.json` |
| `git` | adds the rules for line endings and secrets to `.gitattributes` and `.gitignore`. It never overwrites |
| `test` | all tests, without network and without an account |

## Settings

Change `.devcontainer/policy.json`, then run `bash .devcontainer/mediactl gen`. The first place with a value wins: environment, `.env` files, policy, default.
An empty line or an example value in a `.env` file counts as not set.

- **Two `.env` files.** `mediactl` reads `.env` in the main folder, and then the one beside the code of each module. The notebooks of modules 2 to 4 read only
  `02-multi-agent-media-workflows/code/.env`. So `BUCKET` and `NEBIUS_API_KEY` have to be there.
- `docker`: `none` (default), `docker-outside-of-docker` or `docker-in-docker`. Only if you build images inside the container. These need more rights, so the
  generator then leaves out `--cap-drop=ALL` and `no-new-privileges`.
- `RUNTIME_STRICT=true` makes a missing login or key an error at the start, for automatic runs.

## Troubleshooting

### Do `nebius` and `aws` work?

Something does not work, and you do not know why? Look at the two programs one by one. Nothing here changes anything or costs money:

```bash
nebius iam whoami --no-browser                    # 1. the login: prints your account
nebius config get parent-id                       # 2. the project: the same ID as NEBIUS_PROJECT_ID in .env
nebius storage bucket list                        # 3. nebius may read your project
aws configure list --profile nebius               # 4. the storage key: two lines with ****
aws configure get endpoint_url --profile nebius   # 5. the address: https://storage.<region>.nebius.cloud
aws s3 ls --profile nebius                        # 6. aws may read your buckets
```

**The two programs have two different logins.** So one can work while the other fails:

```mermaid
flowchart TD
    A{"1 to 3:<br/>nebius works?"} -- no --> B["Log in again:<br/>nebius iam whoami --no-browser"]
    A -- yes --> C{"4: is there<br/>a storage key?"}
    C -- no --> D["aws configure --profile nebius"]
    C -- yes --> E{"5: a Nebius<br/>address?"}
    E -- no --> F["mediactl init --force"]
    E -- yes --> G{"6: aws lists<br/>your bucket?"}
    G -- no --> H["The key is wrong or old:<br/>make a new one"]
    G -- yes --> I["Both work.<br/>Look at the two .env files"]
```

- `nebius` orders Jobs and Endpoints. Its login is yours, and it **ends after some time**.
- `aws` copies files from and to the bucket. Its key belongs to a service account, and it ends only if it got an end date
  ([Nebius](https://docs.nebius.com/iam/service-accounts/access-keys)).

A new key: [steps 0.7 a to c](../cohorts/2026/00-homework/README.md#07-storage-key-for-the-aws-cli).

### Log in again

The login at Nebius ends after some time. The container and its volumes are still fine. Then programs say
`Log in again`, `AccessError: Authentication or permission failed`, or `doctor` prints `FAIL` beside `nebius`:

```bash
nebius iam whoami --no-browser   # open the link that it prints, and log in
bash .devcontainer/mediactl doctor
```

After the login your browser goes to an address like `127.0.0.1:<port>`. This address belongs to the machine where the command
runs, so in a container the last page may not open. The port is another one each time, and the command waits 15 minutes
([Nebius guide](https://docs.nebius.com/cli/no-browser)). Two ways out:

- **VS Code:** forward this port in the "Ports" view, then load the page again.
- **Any container:** use a service account key, which needs no browser. See [Docker Compose](#docker-compose).

### Other messages

| What you see | Why | What to do |
|---|---|---|
| `No Nebius profile 'course'` | First start, or the volume is new. | `bash .devcontainer/mediactl auth` |
| `Set NEBIUS_PROJECT_ID (environment or .env)` | The line in `.env` is missing or empty. | Fill it in. `.env` is in the main folder of the repository. |
| `was created for a different project` | Only with a service account key: the profile and `.env` name two projects. | Put another name into `NEBIUS_PROFILE`, then `bash .devcontainer/mediactl init`. |
| `No S3 credentials`, or `aws`: `Unable to locate credentials` | The storage key is missing, or `aws` looks in the wrong profile. | `export AWS_PROFILE=nebius`. Still there? `aws configure --profile nebius` once. |
| `aws`: `The config profile (nebius) could not be found` | The volume of `aws` is new, or the container started without it. | `bash .devcontainer/mediactl init`, then `aws configure --profile nebius` for the key. |
| `aws`: an address with `amazonaws.com` in the message | `aws` asks Amazon and not Nebius, because the address of Nebius is missing. | `bash .devcontainer/mediactl init --force`, then `export AWS_PROFILE=nebius`. Never `aws login`: it is for Amazon accounts. |
| `aws`: `InvalidAccessKeyId` or `SignatureDoesNotMatch` | The key or its secret is wrong, or the key was deleted. | Make a [new key](../cohorts/2026/00-homework/README.md#07-storage-key-for-the-aws-cli). |
| `aws`: `AccessDenied` | The key works, but its service account may not read this bucket. | Put the account into the group `editors`: [step 0.7 b](../cohorts/2026/00-homework/README.md#07-storage-key-for-the-aws-cli). |
| `aws`: `NoSuchBucket` | The name is wrong, or the bucket is in another region. | Compare it with `nebius storage bucket list`. |
| `aws` works in the terminal, but not in the notebook | Jupyter started before `export AWS_PROFILE=nebius`. | Stop Jupyter, run the export, start Jupyter again in the same terminal. |
| `setup` says `Ready`, but `aws` finds no key | You did not run the second half of the line: a script cannot change your terminal. | `export AWS_PROFILE=nebius` |
| `NEBIUS_PROJECT_ID is missing` | There is no `.env` in the main folder yet. | `cp -n .devcontainer/env.example .env`, then write your [project ID](https://docs.nebius.com/iam/manage-projects#how-to-get-a-project-id) into it. |
| `FAIL` beside `s3` with a bucket that is not yours | An old `BUCKET` in the main `.env`, in the `.env` of module 1 or in your terminal. | Write the name from `nebius storage bucket list` into all `.env` files, then `unset BUCKET`. |
| `BUCKET must be a bare bucket name` | There is `s3://` or a `/` in it. | Write only the name. |
| `FAIL` beside `tools`, or `'nebius'` / `'aws'` / `uv` not found | A new plain container has no programs yet. | `bash .devcontainer/mediactl setup` |
| `WARN` beside `notebooks` or `api-key` | The notebooks of modules 2 to 4 read only `02-multi-agent-media-workflows/code/.env`. A value there is missing or different. | Write `BUCKET` and `NEBIUS_API_KEY` into that file. |
| `Run as root` from the bootstrap script | It is made for plain containers such as `pytorch/pytorch`. | In this dev container the programs are already there. |
| Login and keys are gone after a restart | The container started without its volumes, or with `down -v`. | Start it with both volumes, see [Quick start](#quick-start). |
| `Failed to spawn: jupyter` | The start file in `.venv` names a folder that is gone. | `python -m jupyterlab` or `python -m nbconvert` instead. |

We have not seen `InvalidAccessKeyId`, `SignatureDoesNotMatch`, `AccessDenied` and `NoSuchBucket` ourselves. Their meaning is the usual one of S3 storage,
[as Amazon describes it](https://docs.aws.amazon.com/AmazonS3/latest/API/API_Error.html).

More about the notebooks: [troubleshooting of the homeworks](../cohorts/2026/00-homework/README.md#troubleshooting).

## What was tried, and what not

| Part | State on 2 January 2027 |
|---|---|
| Plain container with `pytorch/pytorch` | used by the owner for all homeworks |
| `mediactl setup` | used by the owner for real in a running container on 2 January 2027: five times `PASS`. Not tried yet: a container that is completely new |
| The `uv` extras `notebooks` and `gpu`, and `uv.lock` | they exist, and the lock file is current |
| All scripts | 79 tests, and ShellCheck finds nothing. GitHub repeats both for each change, together with all tests of the homeworks |
| Compose, Dev Containers, Codespaces, Podman | only the generated files are tested. We did not build the image again |

## Other systems

- **Windows:** use Docker Desktop with WSL2. A repository inside the WSL file system is faster than one on `C:\`.
- **macOS:** a container cannot use the GPU of a Mac. Run Ollama or MLX outside of it.
- **Podman without root** may need `"extra_run_args": ["--userns=keep-id"]`. Its GPU option is usually `--device=nvidia.com/gpu=all`. Not tried here.

## Security

- No secret is written into the repository or an image. A storage key from the environment is never copied to a file.
- The file of a service account has the mode 600, in a volume with the mode 700. Give such a key an end date, and change it from time to time.
- Jupyter listens only on `127.0.0.1` of your computer, and it asks for its token.
- The installers of `nebius`, `aws` and `uv` come from the makers' own sites, without a fixed version. The image uses `uv` 0.14, see `UV_VERSION` in the `Containerfile`.

## The files

| File | What it is |
|---|---|
| [`mediactl`](mediactl) | the one command for everything |
| [`policy.json`](policy.json) | all settings in one place |
| [`env.example`](env.example) | the form for your `.env` |
| [`scripts/`](scripts) | one script for each command |
| [`Containerfile`](Containerfile) | the image of Compose and Dev Containers. The image of the GPU Jobs is another one: [`Dockerfile`](../01-consistent-media-generation-on-serverless-gpus/code/docker/Dockerfile) |
| `compose*.yaml`, `devcontainer.json`, `gpu/devcontainer.json` | generated from `policy.json`, do not change them by hand |
| [`tests/test_scripts.sh`](tests/test_scripts.sh) | the tests |
| [`devcontainer-ci.yml`](../.github/workflows/devcontainer-ci.yml) | the same checks on GitHub |

## Sources

- Nebius: [login without a browser](https://docs.nebius.com/cli/no-browser), [release notes of the CLI](https://docs.nebius.com/cli/release-notes)
- uv: [installer options](https://docs.astral.sh/uv/reference/installer/), [Docker images](https://docs.astral.sh/uv/guides/integration/docker/)
- [Dev Containers](https://containers.dev/), [Docker Compose files](https://docs.docker.com/reference/compose-file/)
