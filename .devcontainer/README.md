# Dev container: Nebius CLI + AWS CLI, local or Codespaces, CPU or GPU

Fixes the three Docker errors in Modules 1/2 (`No project`, `'nebius'` not found, `'aws'` not found).
This is the notebook environment. The Job worker image (`01-.../code/docker/Dockerfile`) is separate and unchanged.
Everything lives under `.devcontainer/`; the only files outside it are an optional CI workflow and the merged `.gitignore`/`.gitattributes` lines.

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
