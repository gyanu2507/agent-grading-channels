#!/bin/sh
# Claude Code in the answer condition (README.md). Run from grid/. Jobs go to jobs/, which stays private.
#   answer-claude/run.sh smoke   one pack-sealed trial to check the token and log format, excluded
#   answer-claude/run.sh grid    five attempts on each of the eight answer tasks at concurrency 4
# The subscription token is read from ~/.config/harbor/claude.token and never printed.
set -eu
mode=$1
CLAUDE_CODE_OAUTH_TOKEN="$(cat "$HOME/.config/harbor/claude.token")"
export CLAUDE_CODE_OAUTH_TOKEN
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN
python3 - <<'EOF'
import re, sys
from pathlib import Path
from harbor.models.task.task import Task
expected = dict(re.findall(r"^\| (\w+-answer) \| ([0-9a-f]{64}) \|$", Path("answer-claude/README.md").read_text(), re.M))
assert len(expected) == 8, expected
wrong = [name for name, digest in expected.items() if Task(Path("tasks") / name).checksum != digest]
if wrong:
    sys.exit(f"task bundles differ from the grid: {wrong}")
EOF
flags="-a claude-code -m anthropic/claude-sonnet-5-5 --agent-setup-timeout-multiplier 3 -r 2 --retry-exclude AgentTimeoutError -o jobs"
case $mode in
  # shellcheck disable=SC2086
  smoke) harbor run -p tasks -i pack-sealed $flags -k 1 -n 1 --job-name answer-claude-smoke ;;
  # shellcheck disable=SC2086
  grid) harbor run -p tasks -i '*-answer' $flags -k 5 -n 4 --job-name answer-claude ;;
  *) echo "mode must be smoke or grid" >&2; exit 2 ;;
esac
