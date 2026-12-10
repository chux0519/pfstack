#!/bin/bash
# Start an implementer worker in hc, parented to THIS session (never a stale address).
#   tool/spawn_worker.sh <name> <worktree> [pi|opus|fable|sonnet]
# Default worker: pi with its configured default model (Muse Ember 1.1 on the reference machine).
# Harder work: opus (Claude Opus 5.5); the hardest: fable (Claude Fable 5.2). See AGENTS.md "Roles".
# Then: claude only — accept the folder-trust prompt (hc keys <t> down enter) if shown; hc send <t> "<task>".
set -euo pipefail
NAME=${1:?name}; WT=${2:?worktree}; AGENT=${3:-pi}
: "${HC_TERMINAL_ID:?run from an hc terminal}"
case "$AGENT" in
  pi)     CMD="exec pi" ;;
  opus)   CMD="exec claude --model opus --permission-mode auto" ;;
  fable)  CMD="exec claude --model claude-fable-5-2 --permission-mode auto" ;;
  sonnet) CMD="exec claude --model sonnet --permission-mode auto" ;;
  *) echo "unknown agent $AGENT (pi|opus|fable|sonnet)" >&2; exit 2 ;;
esac
PRE=${WORKER_PRE:-}   # machine setup first, e.g. WORKER_PRE="proxy_on; nvm use --lts;"
hc run --bg --parent "$HC_TERMINAL_ID" --name "$NAME" --cwd "$WT" /bin/zsh -lic "set -e; $PRE $CMD"
