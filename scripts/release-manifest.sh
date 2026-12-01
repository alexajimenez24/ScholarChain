#!/usr/bin/env bash
# scripts/release-manifest.sh: generate or check the tracked release manifest.
#
# Usage:
#   scripts/release-manifest.sh [--release-commit SHA]   regenerate scripts/release/release-manifest.json
#   scripts/release-manifest.sh --check                  verify it against the working tree
#
# The manifest records the release commit (a placeholder until the human fills it in
# after the release commit; an already filled 40-hex value is kept on regeneration), the
# HEAD it was generated from, the container image digests recorded in the Phase 14
# deploy evidence, the approved Terraform plan SHA-256 values of the Phase 14 and 15 gate
# notes with what was applied, the final cloud state, dataset snapshot IDs, cloud and
# local run IDs, prompt and model versions, the Phase 17 per-project test counts and the
# SHA-256 of every release artifact (the list lives in scripts/lib/release_manifest.py;
# the manifest never hashes itself).
# Reads repository files and git metadata only: no AWS call, no network, no clock, so
# the same tree gives the same bytes. Anything the evidence does not record is written
# as "not recorded".
# It also hashes the safety floor (.claude/settings.json, .claude/hooks, .agents/roles)
# and the Terraform sources under infra/ (git tracked or new unignored files; never state,
# plans, .terraform or *.tfvars), and records job JAR SHA-256 values only where saved
# evidence records them.
# --check exits 1 when a hashed file is missing, its SHA-256 differs from the manifest,
# the hashed-file list and the manifest disagree, tests.source_sha256 differs, or any
# section differs from a fresh in-memory generation (only the human-filled release
# commit and the generated_from fields are taken from the file).
# Exit codes: 0 success, 1 build or check failed, 2 usage or missing tool.

# shellcheck source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

usage() { sed -n '2,6p' "$0"; exit 2; }

OUT="scripts/release/release-manifest.json"
MODE="build"
RELEASE_COMMIT=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --check) MODE="check"; shift ;;
    --release-commit)
      [[ $# -ge 2 && "$2" =~ ^[0-9a-f]{40}$ ]] || usage
      RELEASE_COMMIT="$2"
      shift 2
      ;;
    *) usage ;;
  esac
done
[[ "$MODE" == "build" || -z "$RELEASE_COMMIT" ]] || usage

for t in git python3 timeout; do
  if ! command -v "$t" >/dev/null 2>&1; then
    printf '==> [%s] FAILED: required tool not found on PATH: %s\n' "$SC_NAME" "$t" >&2
    exit 2
  fi
done

cd "$SC_ROOT"
umask 022

if [[ "$MODE" == "check" ]]; then
  sc_step check "verify $OUT against the working tree"
  timeout 120s python3 -I scripts/lib/release_manifest.py check "$SC_ROOT" "$OUT"
  exit 0
fi

sc_step head "read the git HEAD the manifest is generated from"
HEAD_SHA="$(timeout 30s git rev-parse HEAD)"
DIRTY="false"
if [[ -n "$(timeout 60s git status --porcelain --untracked-files=normal -- . ":(exclude)$OUT")" ]]; then
  DIRTY="true"
fi
sc_info "HEAD $HEAD_SHA, working tree dirty: $DIRTY"

sc_step build "write $OUT from repository evidence"
if [[ -n "$RELEASE_COMMIT" ]]; then
  timeout 120s python3 -I scripts/lib/release_manifest.py build "$SC_ROOT" "$OUT" "$HEAD_SHA" "$DIRTY" "$RELEASE_COMMIT"
else
  timeout 120s python3 -I scripts/lib/release_manifest.py build "$SC_ROOT" "$OUT" "$HEAD_SHA" "$DIRTY"
fi

sc_step verify "check the new manifest"
timeout 120s python3 -I scripts/lib/release_manifest.py check "$SC_ROOT" "$OUT"
sc_ok "release manifest at $OUT"
