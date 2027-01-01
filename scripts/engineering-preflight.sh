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

mode="${1:-development}"
case "$mode" in development|ci|backend-deployment|frontend-deployment|mobile-release) ;; *) echo "UNSUPPORTED_MODE=$mode"; exit 2 ;; esac
echo "PREFLIGHT_MODE=$mode"

if [[ -n "${EXPECTED_SHA:-}" ]]; then
  actual_sha="$(git rev-parse HEAD)"
  [[ "$actual_sha" == "$EXPECTED_SHA" ]] || { echo "GIT_LINEAGE_MISMATCH expected=$EXPECTED_SHA actual=$actual_sha"; exit 2; }
fi
if [[ "$mode" == "backend-deployment" || "$mode" == "frontend-deployment" ]]; then
  [[ -z "$(git status --porcelain)" ]] || { echo "DIRTY_WORKTREE"; exit 2; }
fi
if [[ "$mode" == "backend-deployment" ]]; then
  python_version="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
  [[ "$python_version" == "3.12" ]] || { echo "UNSUPPORTED_PYTHON=$python_version required=3.12"; exit 2; }
fi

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
