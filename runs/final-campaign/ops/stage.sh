#!/bin/bash
set -eu
t=runs/final-campaign/ops/$3
date -u +%FT%TZ > "$t.start"
trap 'echo $? > "$t.exit"; date -u +%FT%TZ > "$t.end"' EXIT
export PYTHONUNBUFFERED=1
/usr/bin/time -v -o "$t.time" .work/llm-env/bin/python study/final/launch.py "$1" --execute --workers "$2"
if [[ $1 == nominal || $1 == companion ]]; then
  .work/llm-env/bin/python study/final/analysis.py "$1"
fi
