#!/usr/bin/env bash
# Run one homework notebook again and save the result on GitHub.
#
#   bash cohorts/2026/00-homework/rerun.sh                             show the list
#   bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.2        run it. Nothing is paid without the word "real"
#   bash cohorts/2026/00-homework/rerun.sh hw3-learn-media/07.1 real   run it for real, this may cost money
#   bash cohorts/2026/00-homework/rerun.sh label                       label the 10 pictures of hw4 in the browser, free
#   bash cohorts/2026/00-homework/rerun.sh label hw3                   the same for the 20 judged pictures of homework 3
#   bash cohorts/2026/00-homework/rerun.sh label hw3-learn-media       the same for the 20 recordings of our own project
#   bash cohorts/2026/00-homework/rerun.sh check                       run all tests: no GPU, no login, nothing is changed
#   NO_PUSH=1 bash cohorts/2026/00-homework/rerun.sh ...               run it, but save nothing on GitHub
#
# Settings of a notebook go before the command, for example HW3_VIDEOS=all.
#
# For developers: each name has one line in LIST. "paid" in the second column means that the notebook
# always uses a GPU, so the script refuses it without "real". "check" means that it checks for free, and
# "real" sets the variable that makes it pay. The last column has the packages that it needs more.
# Everything is in functions, so that bash has read the whole file before `git pull` may change it.

set -euo pipefail

BRANCH=homework
SELF=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)/rerun.sh
PLOTS='scikit-learn>=1.5,<2|vega_datasets>=0.9,<1'
unset VIRTUAL_ENV # uv takes the .venv of this folder anyway, and an old path here only gives a warning
TRACES='mlflow>=3.18,<3.19' # as in uv.lock of the course
LIST="
hw1                  paid   -         hw1/hw1-gpu-media-worker.ipynb
hw2/03               paid   -         hw2/03-gpu-tools.ipynb
hw2/04               free   -         hw2/04-judge-loop.ipynb
hw3/01               paid   -         hw3/01-batch-jobs.ipynb
hw3/02               paid   -         hw3/02-spot-resume.ipynb
hw3/03               free   -         hw3/03-batch-costs.ipynb
hw3/04               free   -         hw3/04-run-limits.ipynb
hw3/05               check  HW3_REAL  hw3/05-factory-course.ipynb
hw4/01               check  HW4_REAL  hw4/01-media-quality.ipynb
hw4/02               free   -         hw4/02-tracing-mlflow.ipynb                     $TRACES
hw4/03               free   -         hw4/03-production-readiness.ipynb
hw2-learn-media/03   check  HW2_REAL  hw2-learn-media/03-gpu-tools-project.ipynb      LEARN_MEDIA
hw2-learn-media/04   free   -         hw2-learn-media/04-judge-loop-project.ipynb     LEARN_MEDIA
hw3-learn-media/06   check  HW3_REAL  hw3-learn-media/06-factory-sample-project.ipynb
hw3-learn-media/07   free   -         hw3-learn-media/07-factory-project.ipynb        $PLOTS
hw3-learn-media/07.1 check  HW3_REAL  hw3-learn-media/07.1-audio-generation.ipynb     $PLOTS
hw3-learn-media/07.2 free   -         hw3-learn-media/07.2-video-generation.ipynb     $PLOTS|imageio-ffmpeg>=0.5,<1
hw3-learn-media/08   check  HW3_REAL  hw3-learn-media/08-films-project.ipynb          $PLOTS|imageio-ffmpeg>=0.5,<1
hw4-learn-media/01   free   -         hw4-learn-media/01-go-or-no-go.ipynb            $TRACES
"

show() {
    sed -n '4,13s/^# \{0,1\}//p' "$1"
    echo
    printf '%-21s %-28s %s\n' "Name" "Cost" "Notebook"
    local name cost _ file _more
    while read -r name cost _ file _more; do
        case "$cost" in
            free) cost='no GPU' ;;
            paid) cost='paid, only with "real"' ;;
            check) cost='free check, paid with "real"' ;;
        esac
        [ -z "$name" ] || printf '%-21s %-28s %s\n' "$name" "$cost" "$file"
    done <<<"$LIST"
}

save() {
    local folder=$1 name=$2
    git add "$folder"
    if git diff --cached --quiet; then
        echo "Nothing has changed, so there is nothing to save"
        return
    fi
    git commit -m "Run again: $name"
    if ! git pull --no-rebase --no-edit origin "$BRANCH"; then
        git merge --abort 2>/dev/null || true # never leave half a merge behind
        echo "GitHub has another version of the same files. Your result is safe in a commit on this computer." >&2
        echo "To put your version on GitHub: git pull --no-rebase --no-edit -X ours origin $BRANCH && git push origin $BRANCH" >&2
        return 1
    fi
    if ! git push origin "$BRANCH"; then
        echo "The result is saved in a commit on this computer, but it is not on GitHub yet." >&2
        echo "Later, or where your GitHub login works: git push origin $BRANCH" >&2
        return 1
    fi
}

check() {
    local part packages=(--with pytest --with pytest-xdist)
    while read -r part; do packages+=(--with "$part"); done < <(tr '|' '\n' <<<"$PLOTS|$TRACES|imageio-ffmpeg>=0.5,<1")
    uv run --extra notebooks "${packages[@]}" python -m pytest "$1" -q -n auto -p no:cacheprovider
}

update() { # go to the main folder and get the newest files. A newer script starts again with the same words
    local before
    before=$(cksum <"$SELF")
    cd "$(git rev-parse --show-toplevel)"
    if [ "$(git branch --show-current)" != "$BRANCH" ]; then
        echo "You are on the branch $(git branch --show-current). First: git switch $BRANCH" >&2
        return 2
    fi
    git pull --no-rebase --no-edit origin "$BRANCH" || return
    if [ "$(cksum <"$SELF")" != "$before" ]; then
        echo "This script is newer now. It starts again."
        exec bash "$SELF" "$@"
    fi
}

main() {
    local wanted=${1:-} real=${2:-} folder line name cost variable file more part
    if [ -z "$wanted" ]; then
        show "$SELF"
        return
    fi
    if [ "$*" = check ]; then
        cd "$(dirname "$SELF")/../../.."
        check cohorts/2026/00-homework
        return
    fi
    if [ "$wanted" = label ]; then # everything after the word goes to label.py
        cd "$(dirname "$SELF")"
        folder=$PWD
        update "$@"
        uv run --extra notebooks python "$folder/hw4/label.py" "${@:2}"
        case "${2:-}" in
            hw3 | hw3-learn-media) name=$2 ;;
            *) name=hw4 ;;
        esac
        [ -n "${NO_PUSH:-}" ] || save "$folder/$name" "labels of $name"
        return
    fi
    if [ $# -gt 2 ] || { [ -n "$real" ] && [ "$real" != real ]; }; then
        echo "After the name only the word \"real\" is allowed" >&2
        return 2
    fi
    case "$wanted" in # old names, from before our own notebooks got their own folders
        hw3/06 | hw3/07 | hw3/07.1 | hw3/07.2 | hw3/08) wanted=hw3-learn-media/${wanted#hw3/} ;;
        hw2/03p | hw2/04p) wanted=hw2-learn-media/${wanted:4:2} ;;
    esac
    line=$(awk -v wanted="$wanted" '$1 == wanted' <<<"$LIST")
    if [ -z "$line" ]; then
        cd "$(dirname "$SELF")"
        update "$@" || true # perhaps the name is new on GitHub
        echo "There is no notebook with the name $wanted. The list:" >&2
        show "$SELF" >&2
        return 2
    fi
    read -r name cost variable file more <<<"$line"
    if [ "$cost" = paid ] && [ "$real" != real ]; then
        echo "$name always uses a GPU and costs money. If you want that, add the word real:" >&2
        echo "  bash cohorts/2026/00-homework/rerun.sh $name real" >&2
        return 2
    fi
    if [ "$variable" != - ]; then
        unset "$variable" # only the word "real" may order something
        [ "$real" != real ] || export "$variable=yes"
    fi

    cd "$(dirname "$SELF")"
    folder=$PWD
    update "$@"

    local packages=()
    if [ "$more" = LEARN_MEDIA ]; then
        if [ ! -d out/learn-media ]; then
            echo "out/learn-media is missing. How to get it: hw2-learn-media/README.md, \"Install learn-media\"" >&2
            return 2
        fi
        packages=(--with-editable "out/learn-media[data-science,nebius]")
    elif [ -n "$more" ]; then
        while read -r part; do packages+=(--with "$part"); done < <(tr '|' '\n' <<<"$more")
    fi

    export AWS_PROFILE=${AWS_PROFILE:-nebius}
    uv run --extra notebooks ${packages[@]+"${packages[@]}"} \
        python -m nbconvert --to notebook --execute --inplace "$folder/$file"
    if [ "$real" = real ]; then
        nebius ai endpoint list || echo "Look at the Endpoints page, none may be RUNNING"
        nebius ai job list || echo "Look at the Jobs page, none may be open"
    fi
    [ -n "${NO_PUSH:-}" ] || save "$folder/${file%%/*}" "$name"
}

main "$@"
exit
