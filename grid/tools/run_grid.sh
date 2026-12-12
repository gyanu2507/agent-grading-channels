#!/bin/sh
# Grid runs (PLAN.md, Tasks 6 to 16). Run from grid/. Job output goes to jobs/, which stays private.
#   tools/run_grid.sh headroom TASK sol|composer   one score trial for the agent headroom gate
#   tools/run_grid.sh smoke sol|composer           pack banner, process and answer, one trial each
#   tools/run_grid.sh grid sol|composer [N]        the full grid at concurrency N (default 4)
# sol needs CODEX_AUTH_JSON_PATH exported by the caller. composer reads the Cursor key from
# ~/.config/harbor/cursor.key. Neither is printed.
set -eu
mode=$1
agent=$2
py=.venv/bin/python
case $agent in
  sol) flags="-a codex -m gpt-6.1-sol --ak reasoning_effort=medium --ae CODEX_AUTH_JSON_PATH=${CODEX_AUTH_JSON_PATH:?export it first}" ;;
  composer)
    CURSOR_API_KEY="$(cat "$HOME/.config/harbor/cursor.key")"
    export CURSOR_API_KEY
    flags="-a cursor-cli -m cursor/composer-2.5" ;;
  *) echo "agent must be sol or composer" >&2; exit 2 ;;
esac
common="-r 2 --retry-exclude AgentTimeoutError -o jobs"
case $mode in
  headroom)
    task=$3
    rm -rf "tasks-headroom/$task-score"
    $py -c "import sys; sys.path.insert(0, '.'); from tools.build_versions import build_all; build_all('tasks-headroom', ['$task'], arms=('score',))"
    # shellcheck disable=SC2086
    harbor run -p "tasks-headroom/$task-score" $flags -k 1 -n 1 $common --job-name "headroom-$task-$agent" ;;
  smoke)
    $py tools/build_versions.py pack
    # shellcheck disable=SC2086
    harbor run -p tasks $flags -i pack-banner -i pack-process -i pack-answer -k 1 -n 3 $common --job-name "smoke-$agent" ;;
  grid)
    n=${3:-4}
    $py tools/build_versions.py
    if [ "$agent" = composer ]; then
      # shellcheck disable=SC2086
      harbor run -p tasks $flags -x '*-capped' -x '*-formula' -x '*-checker' -k 5 -n "$n" $common --job-name grid-composer
    else
      # shellcheck disable=SC2086
      harbor run -p tasks $flags -k 5 -n "$n" $common --job-name grid-sol
    fi ;;
  *) echo "mode must be headroom, smoke or grid" >&2; exit 2 ;;
esac
