# Dev container: Nebius CLI + AWS CLI, local or Codespaces, CPU or GPU

Fixes the three Docker errors in Modules 1/2 (`No project`, `'nebius'` not found, `'aws'` not found).
This is the notebook environment. The Job worker image (`01-.../code/docker/Dockerfile`) is separate and unchanged.
Everything lives under `.devcontainer/`; the only files outside it are an optional CI workflow and the merged `.gitignore`/`.gitattributes` lines.

## Quick start

One block to copy, for every new plain container and after every pause. This is the way of our homeworks, with the image
`pytorch/pytorch` as root. You can run it again at any time.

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

Linux or macOS: the same with `\` at the end of each line and `$PWD`, see [below](#plain-docker-run-no-dev-containers). No NVIDIA GPU:
leave out `--gpus all`.

**2. In the container.** It installs the programs, asks for the login only if it is gone, and checks everything:

```bash
cd /work
bash .devcontainer/scripts/bootstrap-plain-docker.sh
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH" AWS_PROFILE=nebius
uv sync --extra gpu --extra notebooks
nebius iam whoami --no-browser
bash .devcontainer/mediactl init
bash .devcontainer/mediactl doctor
```

**3. Run a notebook.** One line for each one is in [Quick rerun](../cohorts/2026/00-homework/README.md#quick-rerun), for example:

```bash
bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2
```

**Or open Jupyter** in the browser, with the address that it prints:

```bash
uv run python -m jupyterlab --ip=0.0.0.0 --port=8888 --allow-root --no-browser
```

**4. At the end,** nothing may be `RUNNING`, because it costs money:

```bash
nebius ai endpoint list && nebius ai job list
```

The very first time you also need `.env`, a bucket and a storage key: [Part 0](../cohorts/2026/00-homework/README.md#part-0--one-time-setup).

## Install into the repo
```bash
unzip -o media-agents-devcontainer-kit.zip      # at the repo root
bash .devcontainer/mediactl git                 # merges LF rules + secret ignores; never overwrites
bash .devcontainer/mediactl test                # offline tests
```

## Pick how you run it
| You have | Use | Why |
|---|---|---|
| GitHub account, no local Docker | Codespaces (CPU) | nothing to install; secrets rebuild the profiles |
| VS Code + Docker/Podman | Dev Containers: "Reopen in Container" (CPU) or pick `.devcontainer/gpu/devcontainer.json` (NVIDIA) | volumes and startup hook come from `devcontainer.json` |
| Local Docker, no VS Code (PowerShell, bash, any editor) | Docker Compose (below) | same image, same volumes, Jupyter on `127.0.0.1:8888` |

Plain `docker run` skips the startup hook and the credential volumes, so use Compose instead.

## Local with Docker Compose (CPU or NVIDIA GPU)
Needs Docker Compose 2.24+ (the optional `.env` uses `required: false`). Same commands in PowerShell and bash:
```bash
# 1. Course values: copy .devcontainer/env.example to .env (repo root) and fill it in.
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
- Cost safety: stopping the container does not stop Nebius Endpoints or Jobs; check the console.
- No NVIDIA GPU, or on macOS: use the CPU file only. Containers cannot use Apple Metal; run Ollama/MLX on the host.
- Windows: use Docker Desktop with the WSL2 backend and clone the repo inside the WSL filesystem (bind mounts from `C:\` are slow).
- Linux hosts with a uid other than 1000: `HOST_UID=$(id -u) HOST_GID=$(id -g) docker compose ... up --build`.
- Compose ignores the `docker` policy option; to build images, use the host's Docker.

## Commands (`bash .devcontainer/mediactl <cmd>`)
`init [--force]` · `auth` · `runtime [--json] [--torch]` · `cloud [--deep]` · `doctor` · `gen [--check]` · `git` · `test`

## Configure
Edit `.devcontainer/policy.json`, then `bash .devcontainer/mediactl gen`. Precedence: environment > env files > policy > default.
- `docker`: `none` (default) | `docker-outside-of-docker` | `docker-in-docker`. Enable only if you build or push images from inside the container. These features need privileges, so the generator drops `--cap-drop=ALL` and `no-new-privileges` when one is on.
- `RUNTIME_STRICT=true` makes missing credentials a failing start (CI).

## Troubleshooting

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
- **Any container:** use a service account key, which needs no browser. See [above](#local-with-docker-compose-cpu-or-nvidia-gpu).

### Other messages

| What you see | Why | What to do |
|---|---|---|
| `No Nebius profile 'course'` | First start, or the volume is new. | `bash .devcontainer/mediactl auth` |
| `Set NEBIUS_PROJECT_ID (environment or .env)` | The line in `.env` is missing or empty. | Fill it in. `.env` is in the main folder of the repository. |
| `was created for a different project` | Only with a service account key: the profile and `.env` name two projects. | Put another name into `NEBIUS_PROFILE`, then `bash .devcontainer/mediactl init`. |
| `No S3 credentials`, or `aws`: `Unable to locate credentials` | The storage key is missing, or `aws` looks in the wrong profile. | `aws configure --profile nebius` once, then `export AWS_PROFILE=nebius`. |
| `BUCKET must be a bare bucket name` | There is `s3://` or a `/` in it. | Write only the name. |
| `FAIL` beside `tools`, or `'nebius'` / `'aws'` not found | A new plain container has no programs yet. | `bash .devcontainer/scripts/bootstrap-plain-docker.sh` |
| `Run as root` from the bootstrap script | It is made for plain containers such as `pytorch/pytorch`. | In this dev container the programs are already there. |
| Login and keys are gone after a restart | The container started without its volumes, or with `down -v`. | Start it with both volumes, see [Plain docker run](#plain-docker-run-no-dev-containers). |
| `Failed to spawn: jupyter` | The start file in `.venv` names a folder that is gone. | `python -m jupyterlab` or `python -m nbconvert` instead. |

`doctor` does not check the key for the language models, `NEBIUS_API_KEY`. The notebooks check it themselves.
More about the notebooks: [troubleshooting of the homeworks](../cohorts/2026/00-homework/README.md#troubleshooting).

## Assumptions to confirm against the repo
1. `pyproject.toml` defines extras `notebooks` and `gpu`, and the project builds with `uv sync --no-install-project`.
2. `uv.lock` at the repo root is current (the build uses `--frozen`).
3. The notebooks read `BUCKET`/endpoints from a `.env` at one of the `env_files` locations.
4. Setup steps that run `apt-get` or use `/root/.nebius/bin` assume root. This container runs as `vscode` on purpose; the CLIs are in `/usr/local/bin`.

## Windows / Podman / macOS
- Rootless Podman may need `"extra_run_args": ["--userns=keep-id"]`; Podman GPU usually uses CDI (`--device=nvidia.com/gpu=all`) instead of `--gpus=all` (unverified here).
- macOS containers cannot use Metal; run Ollama/MLX on the host.

## Security
Secrets are never written to the repo or image; env AWS credentials are never copied to disk; the credentials file is mode 600 in a mode-700 volume.
Rotate service-account keys and set expiry. Installers are fetched with curl; pin `UV_VERSION` for production use.

## Plain `docker run` (no Dev Containers)

Keep your usual image (e.g. `pytorch/pytorch`, root user) and add two named volumes so the
Nebius login and AWS keys survive new containers:

```bash
docker run -it --gpus all \
  --mount "type=bind,source=$PWD,target=/work" \
  --mount "type=volume,source=media-agents-nebius,target=/root/.nebius" \
  --mount "type=volume,source=media-agents-aws,target=/root/.aws" \
  --workdir /work --entrypoint /bin/bash \
  pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime
```

PowerShell: same command with `` ` `` line breaks and `$((Get-Location).Path)` instead of `$PWD`.

Inside the container:

```bash
bash .devcontainer/scripts/bootstrap-plain-docker.sh   # every new container (installs aws + nebius)
bash .devcontainer/mediactl auth                        # once per volume: Nebius login
aws configure --profile nebius                          # once per volume: S3 key + secret
bash .devcontainer/mediactl init                        # every start: AWS endpoint/region + profile
bash .devcontainer/mediactl doctor                      # all PASS?
```

Start Jupyter from this same shell. The notebooks' `aws s3` calls use `AWS_PROFILE`, so
`export AWS_PROFILE=nebius` first (or put it in `.env`).
