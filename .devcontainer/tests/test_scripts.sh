#!/usr/bin/env bash
# Offline tests: stub `nebius` and `aws`, isolated HOME per scenario. No network, no credentials.
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PASS=0; FAIL=0
for v in $(compgen -e | grep -E '^(AWS_|NEBIUS_|RUNTIME_|S3_|BUCKET$|STUB_)' || true); do unset "$v"; done

ok()   { PASS=$((PASS + 1)); printf 'ok   %s\n' "$1"; }
bad()  { FAIL=$((FAIL + 1)); printf 'FAIL %s\n' "$1"; [[ -n "${2:-}" ]] && printf '     %s\n' "$2"; }
eq()   { if [[ "$2" == "$3" ]]; then ok "$1"; else bad "$1" "expected '$2' got '$3'"; fi; }
nz()   { if [[ "$2" -ne 0 ]]; then ok "$1"; else bad "$1" "expected non-zero exit"; fi; }
has()  { if grep -q -- "$2" <<< "$3"; then ok "$1"; else bad "$1" "missing '$2'"; fi; }

STUBS="$(mktemp -d)"; trap 'rm -rf "$STUBS" "${T:-}"' EXIT
cat > "$STUBS/nebius" <<'S'
#!/usr/bin/env bash
st="${STUB_STATE:?}"; touch "$st/profiles"; echo "nebius $*" >> "$st/calls"
case "$1" in
  version) echo "0.0.0" ;;
  profile) case "$2" in
      activate) grep -qx -- "$3" "$st/profiles" ;;
      create) echo "$3" >> "$st/profiles" ;;
      list) cat "$st/profiles" ;;
    esac ;;
  iam) [[ "${STUB_NEBIUS_HANG:-0}" == 1 ]] && { echo "open this link"; exec sleep 20; }
       [[ "${STUB_NEBIUS_FAIL:-0}" == 1 ]] && { echo "permission denied" >&2; exit 1; }; echo "[]" ;;
esac
S
cat > "$STUBS/aws" <<'S'
#!/usr/bin/env bash
st="${STUB_STATE:?}"; echo "aws $*" >> "$st/calls"
if [[ "$1 $2" == "configure get" ]]; then [[ "${STUB_AWS_HAS_CREDS:-0}" == 1 ]]; exit; fi
if [[ "$1 $2" == "s3 ls" && "${STUB_S3_FAIL:-0}" == 1 ]]; then printf "\nNoSuchBucket\n" >&2; exit 1; fi
exit 0
S
cat > "$STUBS/uv" <<'S'
#!/usr/bin/env bash
echo "uv $* in $PWD VIRTUAL_ENV=${VIRTUAL_ENV:-}" >> "${STUB_STATE:?}/calls"
S
chmod +x "$STUBS"/*

new_env() {
    T="$(mktemp -d)"; mkdir -p "$T/home" "$T/ws/.devcontainer" "$T/state"
    cp "$REPO/.devcontainer/policy.json" "$T/ws/.devcontainer/policy.json"
}
run() { # run <script> [args]; env knobs are passed through the caller's environment
    local s="$1"; shift
    HOME="$T/home" PATH="$STUBS:$PATH" WORKSPACE_DIR="$T/ws" STUB_STATE="$T/state" bash "$s" "$@"
}
INIT="$REPO/.devcontainer/scripts/init-runtime.sh"
CLOUD="$REPO/.devcontainer/scripts/check-cloud.sh"
AUTH="$REPO/.devcontainer/scripts/auth-nebius-user.sh"
calls() { grep -c -- "$1" "$T/state/calls" 2>/dev/null || true; }

# --- 0. login: an existing profile is not enough -----------------------------
new_env; echo course > "$T/state/profiles"
NEBIUS_PROJECT_ID=project-x run "$AUTH" >/dev/null 2>&1; eq "auth: existing profile with a working login" 0 $?
out="$(NEBIUS_PROJECT_ID=project-x STUB_NEBIUS_FAIL=1 run "$AUTH" 2>&1)"; nz "auth: existing profile with an expired login fails" $?
has "auth: the expired login is named" "does not work" "$out"
out="$(STUB_AWS_HAS_CREDS=1 run "$INIT" 2>&1)"; has "init: says how to use the AWS profile" "export AWS_PROFILE=" "$out"

# --- 1. .env parsing ---------------------------------------------------------
new_env
cat > "$T/ws/.env" <<'E'
# comment
A=1   # inline comment
B="x y # kept"
C='single'
export D=4
E=$(touch PWNED)
PRESET=fromfile
E
out="$(cd "$T" && PRESET=fromenv bash -c "source '$REPO/.devcontainer/scripts/lib.sh'; load_dotenv '$T/ws/.env'; printf '%s|%s|%s|%s|%s|%s' \"\$A\" \"\$B\" \"\$C\" \"\$D\" \"\$E\" \"\$PRESET\"")"
# shellcheck disable=SC2016
eq "dotenv: comments, quotes, export, no execution, env wins" '1|x y # kept|single|4|$(touch PWNED)|fromenv' "$out"
if [[ -e "$T/PWNED" ]]; then bad "dotenv executed a command substitution"; else ok "dotenv: nothing executed"; fi

# --- 2. init: idempotence and fingerprint -------------------------------------
new_env; touch "$T/state/profiles"; echo course >> "$T/state/profiles"
run "$INIT" >/dev/null 2>&1; rc=$?; eq "init: first run exits 0" 0 "$rc"
n1="$(calls 'configure set')"; if [[ "$n1" -ge 7 ]]; then ok "init: AWS settings applied ($n1 calls)"; else bad "init: expected >=7 configure calls" "$n1"; fi
run "$INIT" >/dev/null 2>&1
eq "init: second run applies nothing (fingerprint)" "$n1" "$(calls 'configure set')"
run "$INIT" --force >/dev/null 2>&1
eq "init: --force re-applies" "$((n1 * 2))" "$(calls 'configure set')"
perm="$(stat -c %a "$T/home/.aws")"; eq "init: ~/.aws is 700" 700 "$perm"

# --- 3. credential validation -------------------------------------------------
new_env; echo course > "$T/state/profiles"
AWS_ACCESS_KEY_ID=x run "$INIT" >/dev/null 2>&1; nz "init: access key without secret fails" $?
AWS_SECRET_ACCESS_KEY=x run "$INIT" >/dev/null 2>&1; nz "init: secret without access key fails" $?
AWS_ACCESS_KEY_ID=a AWS_SECRET_ACCESS_KEY=b run "$INIT" >/dev/null 2>&1; eq "init: env credentials accepted" 0 $?
if grep -rq 'aws_secret_access_key' "$T/home" 2>/dev/null; then bad "init wrote a secret"; else ok "init: secrets never written to disk"; fi

# --- 4. service-account path ---------------------------------------------------
new_env
export NEBIUS_PROJECT_ID=proj-1 NEBIUS_SERVICE_ACCOUNT_CREDENTIALS='{"a":1}'
run "$INIT" >/dev/null 2>&1; eq "sa: first run exits 0" 0 $?
eq "sa: profile created once" 1 "$(calls 'profile create')"
eq "sa: credentials file mode 600" 600 "$(stat -c %a "$T/home/.nebius/course-credentials.json")"
run "$INIT" >/dev/null 2>&1
eq "sa: second run does not recreate" 1 "$(calls 'profile create')"
NEBIUS_PROJECT_ID=proj-2 run "$INIT" >"$T/o" 2>&1; has "sa: project drift is reported" "different project" "$(cat "$T/o")"
NEBIUS_SERVICE_ACCOUNT_CREDENTIALS='not json' run "$INIT" >/dev/null 2>&1; nz "sa: invalid JSON rejected" $?
leak=0; for f in "$T"/home/.nebius/.credentials.*; do [[ -e "$f" ]] && leak=1; done
if ((leak)); then bad "sa: temp credential file leaked"; else ok "sa: no temp files left behind"; fi
unset NEBIUS_PROJECT_ID NEBIUS_SERVICE_ACCOUNT_CREDENTIALS

# --- 5. modes, strictness, validation -----------------------------------------
new_env
run "$INIT" >/dev/null 2>&1; eq "auto: nothing configured is a warning, exit 0" 0 $?
RUNTIME_STRICT=true run "$INIT" >/dev/null 2>&1; nz "strict: missing auth fails" $?
NEBIUS_AUTH_MODE=none AWS_ACCESS_KEY_ID=a AWS_SECRET_ACCESS_KEY=b RUNTIME_STRICT=true run "$INIT" >/dev/null 2>&1; eq "mode none + env creds passes strict" 0 $?
NEBIUS_AUTH_MODE=bogus run "$INIT" >/dev/null 2>&1; nz "invalid auth mode rejected" $?
AWS_DEFAULT_REGION='eu north' run "$INIT" >/dev/null 2>&1; nz "invalid region rejected" $?
AWS_MAX_ATTEMPTS=abc run "$INIT" >/dev/null 2>&1; nz "non-numeric setting rejected" $?
S3_ENDPOINT=http://insecure run "$INIT" >/dev/null 2>&1; nz "non-https endpoint rejected" $?
NEBIUS_AUTH_MODE=service-account run "$INIT" >/dev/null 2>&1; nz "service-account mode requires the secret" $?

# --- 6. cloud checks ------------------------------------------------------------
new_env; echo course > "$T/state/profiles"
BUCKET=my-bucket run "$CLOUD" >/dev/null 2>&1; eq "cloud: all pass" 0 $?
BUCKET=my-bucket STUB_S3_FAIL=1 run "$CLOUD" >"$T/o" 2>&1; nz "cloud: bucket failure exits non-zero" $?
has "cloud: names the bucket and the reason" "FAIL  s3 .*my-bucket.*NoSuchBucket" "$(cat "$T/o")"
has "cloud: still reports nebius check after s3 failure" "PASS  nebius" "$(cat "$T/o")"
BUCKET=my-bucket STUB_NEBIUS_FAIL=1 run "$CLOUD" >"$T/o" 2>&1; has "cloud: nebius failure reported" "FAIL  nebius" "$(cat "$T/o")"
BUCKET=s3://x run "$CLOUD" >/dev/null 2>&1; nz "cloud: s3:// bucket rejected" $?
run "$CLOUD" >/dev/null 2>&1; nz "cloud: missing BUCKET fails" $?

CMD_TIMEOUT=1 BUCKET=my-bucket STUB_NEBIUS_HANG=1 run "$CLOUD" >"$T/o" 2>&1; nz "cloud: an expired login that waits for a browser fails" $?
has "cloud: and it says how to log in again" "FAIL  nebius .*whoami --no-browser" "$(cat "$T/o")"

# --- 6b. the .env of the notebooks ------------------------------------------------
if grep -q notebooks <<< "$(BUCKET=b run "$CLOUD")"; then bad "notebooks: no check without the course folder"; else ok "notebooks: no check without the course folder"; fi
M="02-multi-agent-media-workflows/code"; mkdir -p "$T/ws/$M"
out="$(BUCKET=b run "$CLOUD")"; eq "notebooks: a missing file is no failure" 0 $?
has "notebooks: but it is named" "WARN  notebooks .*env.example" "$out"
printf 'BUCKET=\nNEBIUS_API_KEY=\n' > "$T/ws/.env"
printf 'BUCKET=good\nNEBIUS_API_KEY=sk-secret\n' > "$T/ws/$M/.env"
out="$(run "$CLOUD")"; eq "notebooks: an empty line in .env does not hide the value of the module" 0 $?
has "notebooks: the same bucket passes" "PASS  notebooks" "$out"
has "notebooks: the key is found" "PASS  api-key" "$out"
if grep -q sk-secret <<< "$out"; then bad "notebooks: the key was printed"; else ok "notebooks: the key is never printed"; fi
has "notebooks: another bucket is named" "WARN  notebooks .*'good'.*'other'" "$(BUCKET=other run "$CLOUD")"
mkdir -p "$T/ws/01-gpu/code"; printf 'BUCKET=your-existing-bucket\n' > "$T/ws/01-gpu/code/.env"
has "notebooks: the example bucket of module 1 hides nothing" "PASS  notebooks" "$(run "$CLOUD")"
printf 'BUCKET=...\nNEBIUS_API_KEY=...\n' > "$T/ws/$M/.env"
out="$(BUCKET=good NEBIUS_API_KEY=x run "$CLOUD")"
has "notebooks: a placeholder is no bucket" "WARN  notebooks" "$out"
has "notebooks: a placeholder is no key" "WARN  api-key" "$out"

# --- 6c. setup: everything in one go ----------------------------------------------
SETUP="$REPO/.devcontainer/scripts/setup-plain-docker.sh"
new_env; out="$(run "$SETUP" 2>&1)"; nz "setup: stops without a project ID" $?
has "setup: says what is missing" "env.example" "$out"
if [[ -e "$T/state/calls" ]]; then bad "setup: and has started nothing" "$(cat "$T/state/calls")"; else ok "setup: and has started nothing"; fi
printf 'NEBIUS_PROJECT_ID=project-x\nBUCKET=b\n' > "$T/ws/.env"
out="$(VIRTUAL_ENV=/old STUB_AWS_HAS_CREDS=1 run "$SETUP" 2>&1)"; eq "setup: a new container" 0 $?
has "setup: ends with the next step" "export AWS_PROFILE=nebius" "$out"
eq "setup: packages in the main folder, nothing removed, no old path" 1 "$(calls "^uv sync --inexact --extra notebooks in $T/ws VIRTUAL_ENV=\$")"
eq "setup: the login was made" 1 "$(calls 'profile create')"
run "$SETUP" notebooks gpu >/dev/null 2>&1; eq "setup: a second time" 0 $?
eq "setup: no second login" 1 "$(calls 'profile create')"
eq "setup: more extras" 1 "$(calls '--extra notebooks --extra gpu')"
run "$SETUP" '--all' >/dev/null 2>&1; nz "setup: a wrong word is refused" $?
STUB_S3_FAIL=1 run "$SETUP" >/dev/null 2>&1; nz "setup: a failed check is a failure" $?

# --- 7. runtime report and generator -------------------------------------------
bash "$REPO/.devcontainer/scripts/check-runtime.sh" --json | python3 -m json.tool >/dev/null; eq "runtime: --json is valid JSON" 0 $?
python3 "$REPO/.devcontainer/scripts/gen_devcontainer.py" --check; eq "generator: committed files match policy" 0 $?
GEN_DIR="$REPO/.devcontainer/scripts"
gen_check() { python3 -c "import sys; sys.path.insert(0, '$GEN_DIR'); import gen_devcontainer as g; p = g.load_policy(); $1"; }
gen_check "p['docker']='docker-in-docker'; b = g.build(p, 'cpu'); assert 'features' in b; assert '--cap-drop=ALL' not in b['runArgs']"; eq "generator: docker feature drops conflicting hardening" 0 $?
gen_check "b = g.build(p, 'cpu'); assert 'features' not in b; assert '--cap-drop=ALL' in b['runArgs']"; eq "generator: default keeps hardening, no docker" 0 $?
gen_check "b = g.build(p, 'gpu'); assert '--gpus=all' in b['runArgs']; assert b['build']['args']['UV_EXTRAS'] == 'notebooks,gpu'"; eq "generator: gpu variant args" 0 $?

# --- 8. env_files: root first, module files next, env wins ---------------------
new_env; mkdir -p "$T/ws/01-x/code"
printf 'BUCKET=root-bucket\nSHARED=root\n' > "$T/ws/.env"
printf 'BUCKET=module-bucket\nONLY_MODULE=yes\nSHARED=module\n' > "$T/ws/01-x/code/.env"
out="$(SHARED=fromenv bash -c "source '$REPO/.devcontainer/scripts/lib.sh'; init_context '$T/ws'; printf '%s|%s|%s' \"\$BUCKET\" \"\$ONLY_MODULE\" \"\$SHARED\"")"
eq "env_files: earlier file wins, module file adds keys, environment wins" "root-bucket|yes|fromenv" "$out"
out="$(RUNTIME_ENV_FILES='*/code/.env' bash -c "source '$REPO/.devcontainer/scripts/lib.sh'; init_context '$T/ws'; printf '%s' \"\$BUCKET\"")"
eq "env_files: RUNTIME_ENV_FILES overrides the policy list" "module-bucket" "$out"

# --- 9. git merge is idempotent and preserves existing content -----------------
new_env; printf 'node_modules/\n*.pyc' > "$T/ws/.gitignore"
WORKSPACE_DIR="$T/ws" bash "$REPO/.devcontainer/scripts/setup-git.sh" >/dev/null
first="$(cat "$T/ws/.gitignore" "$T/ws/.gitattributes")"
WORKSPACE_DIR="$T/ws" bash "$REPO/.devcontainer/scripts/setup-git.sh" >/dev/null
eq "git: second run changes nothing" "$first" "$(cat "$T/ws/.gitignore" "$T/ws/.gitattributes")"
has "git: original .gitignore lines preserved" '^node_modules/$' "$(cat "$T/ws/.gitignore")"
eq "git: block added once" 1 "$(grep -c '>>> devcontainer-runtime' "$T/ws/.gitignore")"
has "git: .env is ignored" '^\.env$' "$(cat "$T/ws/.gitignore")"

# --- 10. *_FILE credentials and compose output ----------------------------------
new_env; echo '{"a":1}' > "$T/sa.json"
NEBIUS_PROJECT_ID=p1 NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE="$T/sa.json" run "$INIT" >/dev/null 2>&1; eq "file creds: accepted" 0 $?
eq "file creds: profile created" 1 "$(calls 'profile create')"
NEBIUS_PROJECT_ID=p1 NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE="$T/missing.json" run "$INIT" >/dev/null 2>&1; nz "file creds: unreadable file rejected" $?
gen_check "c = g.render_compose(p, 'cpu'); assert '127.0.0.1:8888:8888' in c and 'cap_drop: [ALL]' in c and 'nebius-config' in c and 'required: false' in c"; eq "compose: cpu is localhost-bound, hardened, persists profiles" 0 $?
gen_check "c = g.render_compose(p, 'gpu'); assert 'driver: nvidia' in c and 'UV_EXTRAS: notebooks,gpu' in c and ':gpu' in c"; eq "compose: gpu overlay requests NVIDIA and gpu extras" 0 $?
if python3 -c 'import yaml' 2>/dev/null; then
    python3 -c "import yaml,sys; [yaml.safe_load(open(f)) for f in sys.argv[1:]]" "$REPO/.devcontainer/compose.yaml" "$REPO/.devcontainer/compose.gpu.yaml"; eq "compose: valid YAML" 0 $?
else ok "compose: YAML parse skipped (PyYAML not installed)"; fi

echo; echo "passed=$PASS failed=$FAIL"
((FAIL == 0))

