#!/usr/bin/env bash
# Rebuild Holiday Cable every 15 minutes on the clock (:10 :25 :40 :55, which is
# build_cable.py's 5 minute lookahead before each slot). GitHub's own cron skips
# most 15 minute runs, so one job stays up and does the timing itself.
# Usage: cable_loop.sh [seconds to keep going]
set -u
end=$(( $(date +%s) + ${1:-19800} ))
git config user.name "github-actions[bot]"
git config user.email "41898978+github-actions[bot]@users.noreply.github.com"

refresh() {
  # always start from the newest main, so other pushes are picked up and never overwritten
  git fetch -q origin main && git reset -q --hard origin/main || return 1
  python build_cable.py || return 1
  git add cable
  if [ -z "$(git diff --cached -I '"generated":' --name-only --stat)" ]; then
    echo "lineup unchanged"; return 0
  fi
  git commit -qm "cable: on now" && git push -q origin HEAD:main
}

fails=0
while :; do
  echo "== $(date -u +%FT%TZ)"
  if refresh || { sleep 10; refresh; }; then fails=0; else fails=$((fails + 1)); fi
  # broken for an hour: stop red instead of looping; the cron starts a fresh try later
  [ "$fails" -ge 4 ] && exit 1
  now=$(date +%s)
  nap=$(( 900 - (now - 610) % 900 ))
  [ $(( now + nap )) -ge "$end" ] && exit 0
  sleep "$nap"
done
