#!/usr/bin/env bash
# Stage a CI-approved LOCI commit without changing a live checkout or service.
set -euo pipefail
export LC_ALL=C
umask 077
repo='https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE.git'
mode=${1:---check}
fail() { printf 'BLOCKED: %s\n' "$*" >&2; exit 1; }
case "$mode" in
  --check) [[ $# -le 1 ]] || fail 'usage: --check or --stage FULL_COMMIT_SHA' ;;
  --stage) [[ $# -eq 2 && $2 =~ ^[0-9a-f]{40}$ ]] || fail 'a full lowercase Git commit SHA is required' ;;
  *) fail 'usage: --check or --stage FULL_COMMIT_SHA' ;;
esac
[[ $(id -u) -ne 0 ]] || fail 'run as the unprivileged deployment user, not root'
for cmd in git python3 sha256sum awk find sort df flock mktemp timeout; do
  command -v "$cmd" >/dev/null || fail "missing prerequisite: $cmd"
done
root="$HOME/.local/state/loci/vps-staging"
# Never create directories during read-only preflight.
probe="$root"
while [[ ! -d "$probe" ]]; do probe=$(dirname -- "$probe"); done
free_kib=$(df -Pk -- "$probe" | awk 'NR==2 {print $4}')
[[ $free_kib =~ ^[0-9]+$ && $free_kib -ge 524288 ]] || fail 'less than 512 MiB available for staging'
printf 'Disk preflight: PASS\n'
command -v chronyc >/dev/null || fail 'chrony unavailable; clock uncertainty cannot be verified'
tracking=$(timeout 5 chronyc -n tracking 2>/dev/null) || fail 'chrony tracking unavailable'
clock=$(printf '%s\n' "$tracking" | awk -F: '
  function abs(x) { return x < 0 ? -x : x }
  function numeric(s) { return s ~ /^[+-]?[0-9]+([.][0-9]+)?([eE][+-]?[0-9]+)?$/ }
  /^System time[[:space:]]*:/ { split($2,a," "); if(numeric(a[1])) { o=abs(a[1]+0); O=1 } }
  /^Root delay[[:space:]]*:/ { split($2,a," "); if(numeric(a[1])) { d=abs(a[1]+0); D=1 } }
  /^Root dispersion[[:space:]]*:/ { split($2,a," "); if(numeric(a[1]) && a[1]+0>=0) { u=a[1]+0; U=1 } }
  /^Leap status[[:space:]]*:/ { if($2 ~ /^[[:space:]]*Normal[[:space:]]*$/) L=1 }
  END { if(!(O&&D&&U&&L)) exit 1; e=o+d/2+u; if(e>0.5) exit 2; if(e>0.1) print "THROTTLED"; else print "PASS" }
') || fail 'clock unsynchronized or estimated error above 500 ms'
printf 'Clock preflight: %s\n' "$clock"
python3 -c 'import pytest' >/dev/null 2>&1 || fail 'pytest missing from the chosen Python environment; use a prepared test environment'
if [[ $mode == --check ]]; then
  printf 'Read-only preflight passed; no repository or service changed.\n'
  exit 0
fi
# A warning permits no automated transfer: human/operator can restore time health.
[[ $clock == PASS ]] || fail 'clock warning: restore clock health before staging'
commit=$2
mkdir -p -- "$root"
exec 9>"$root/.stage.lock"
flock -n 9 || fail 'another staging operation is active'
destination="$root/$commit"
if [[ -e "$destination" ]]; then
  [[ -d "$destination/.git" ]] || fail 'existing staging destination is not a Git checkout'
  [[ $(git -C "$destination" rev-parse HEAD) == "$commit" ]] || fail 'existing staging checkout has a different commit'
  [[ -z $(git -C "$destination" status --porcelain --untracked-files=all) ]] || fail 'existing staging checkout is not clean'
  work="$destination"
else
  work=$(mktemp -d "$root/.incoming-${commit:0:12}.XXXXXXXX")
  printf 'Creating isolated staging checkout (failed candidates are retained).\n'
  git -C "$work" init -q
  git -C "$work" remote add origin "$repo"
  git -C "$work" -c core.hooksPath=/dev/null fetch --no-tags --depth=1 origin "$commit"
  git -C "$work" -c core.hooksPath=/dev/null checkout -q --detach FETCH_HEAD
  [[ $(git -C "$work" rev-parse HEAD) == "$commit" ]] || fail 'fetched commit mismatch'
fi
# No external inference, package installs, production databases or live secrets.
checks=$(mktemp -d "$root/.checks-${commit:0:12}.XXXXXXXX")
mkdir -p "$checks/home" "$checks/cache"
(
  cd "$work"
  actual=$(find loci_engine -type f ! -path '*/__pycache__/*' ! -name '*.pyc' -exec sha256sum {} + | sort | sha256sum | awk '{print $1}')
  [[ $actual == "$(cat manifest.sha256)" ]] || fail 'engine manifest mismatch'
  printf 'Engine manifest: PASS\n'
  env -i PATH="$PATH" HOME="$checks/home" PYTHONPATH="$work" PYTHONPYCACHEPREFIX="$checks/cache" \
    python3 -m compileall -q loci_engine coordination_bus
  env -i PATH="$PATH" HOME="$checks/home" PYTHONPATH="$work" PYTHONDONTWRITEBYTECODE=1 \
    LOCI_DB_PATH="$checks/context.sqlite3" LOCI_GLASSBOX_PATH="$checks/glassbox.jsonl" \
    LOCI_AGENT_REGISTRY="$checks/agents.json" LOCI_FEEDBACK_PATH="$checks/feedback.jsonl" \
    python3 -m pytest -q -p no:cacheprovider tests/coordination_bus/test_garena.py tests/test_sync_rpc_contract.py
) 2>&1 | tee "$checks/validation.log"
[[ -z $(git -C "$work" status --porcelain --untracked-files=all) ]] || fail 'staged checkout changed during validation'
if [[ "$work" != "$destination" ]]; then mv -T -- "$work" "$destination"; fi
printf 'STAGED AND VALIDATED: %s\n' "$commit"
printf 'Live services, database, network topology and standby promotion remain unchanged.\n'
printf 'Separate target approval and integrity checks are required before activation.\n'
