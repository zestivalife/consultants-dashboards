#!/usr/bin/env bash
set -euo pipefail

required_cmds=(git python3 node npm)
for command_name in "${required_cmds[@]}"; do
  command -v "$command_name" >/dev/null || { echo "MISSING_COMMAND=$command_name"; exit 2; }
done

python3 --version
node --version
git rev-parse --show-toplevel >/dev/null
git status --short --branch

check_endpoint() {
  local name="$1" url="$2"
  if curl --silent --show-error --fail --max-time 8 "$url" >/dev/null; then
    echo "${name}=PASS"
  else
    echo "${name}=BLOCKED"
    return 1
  fi
}

failed=0
if [[ -n "${RAILWAY_API_URL:-}" ]]; then check_endpoint railway "$RAILWAY_API_URL" || failed=1; else echo "RAILWAY_API_URL=NOT_CONFIGURED"; fi
if [[ -n "${VERCEL_API_URL:-}" ]]; then check_endpoint vercel "$VERCEL_API_URL" || failed=1; else echo "VERCEL_API_URL=NOT_CONFIGURED"; fi

if [[ "$failed" -ne 0 ]]; then
  echo "PREFLIGHT_RESULT=BLOCKED"
  echo "ACTION=Use an authorised alternative environment; do not retry the inaccessible endpoint."
  exit 3
fi
echo "PREFLIGHT_RESULT=PASS"
