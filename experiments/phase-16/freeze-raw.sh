#!/usr/bin/env bash
# Phase 16 Part 1, task T1: select and hash the raw inputs that exist before any
# computation. Read-only on every input; writes only the output list.
#
# Usage: bash experiments/phase-16/freeze-raw.sh <output file>
# Verify: cd <worktree root> && sha256sum -c <output file>
#
# Tracked files are listed repo-relative (hashed in this worktree). Files that exist
# only in the main checkout (git-ignored) are listed with absolute paths.
# Phase 15 inputs are not selected here; they are added in Part 2.
set -euo pipefail
export LC_ALL=C

out=${1:?usage: freeze-raw.sh <output file>}
out=$(realpath -m -- "$out")
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
main=${SCHOLARCHAIN_MAIN:-/home/ajcreator/scholarchain}
case "$out" in "$main"/*) echo "refusing to write under $main" >&2; exit 2 ;; esac
cd "$root"

tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

# 1. Tracked inputs. Phase records 01 to 14 (E3 counts them; they hold the Phase 05,
#    06-08, 08b, 09, 13 and 14 evidence). Not phase-15, not phase-16.
git ls-files -z -- \
  'docs/agent-runs/phase-0*' \
  'docs/agent-runs/phase-1[0-4]/*' \
  datasets/dataset-manifest.yaml \
  datasets/gold \
  datasets/samples/real \
  modules/entity-resolution/src/main/resources/scholarchain/er/er-policy-v1.json \
  modules/entity-resolution/src/main/resources/scholarchain/er/er-eval-v1.json \
  tests/benchmark/questions_v1.py \
  tests/adversarial/resources/benchmark \
  'tests/adversarial/scholarchain/adversarial/rag/Benchmark*.scala' \
  >"$tmp/tracked"

: >"$tmp/differs"
while IFS= read -r -d '' f; do
  cmp -s -- "$f" "$main/$f" || printf '%s\n' "$f" >>"$tmp/differs"
done <"$tmp/tracked"

# 2. Inputs that exist only in the main checkout.
dirs=(
  target/er-eval
  target/er-review
  target/er-source-run
  target/er-source-run-v1b
  target/er-match-run
  target/er-match-run-v1b
  target/spark-local-run
  target/phase-08
  modules/spark/target/local-run
  modules/spark/target/local-run-r1
  datasets/samples/local/2026-11-24
  datasets/samples/local/2026-11-24-25k
  # Phase 14 pipeline runs, by the five run IDs the Phase 14 records name.
  # run-20261129t161529z-383004d is Phase 15 (commit 383004d) and is left out.
  target/pipeline-evidence/run-20261127t213754z-8e62b2a
  target/pipeline-evidence/run-20261127t214149z-8e62b2a
  target/pipeline-evidence/run-20261128t052312z-6493ab9
  target/pipeline-evidence/run-20261128t173716z-48e171a
  target/pipeline-evidence/run-20261128t195548z-bc4d671
  # Package manifests of the Phase 13 and 14 commits (383004d is Phase 15). Jars are
  # build outputs, not selected; SHA256SUMS records their checksums.
  target/package/90370d8fe5187008de582f40aa13ee31d1da8913-dirty
  target/package/8e62b2a7c3521d9deffbd4671410046e39a3ed5e
  target/package/6493ab9719ee1856f8c103d5fc777a9d6d783ab2
  target/package/48e171a1cf85c8b710da00cbee71233ebbae9d2e
  target/package/bc4d6715ed213e57c85ceef9a86a52f66310a2b1
  target/package/69daf658fe54505aa9bc2631301096fca164add9
)
: >"$tmp/external"
for d in "${dirs[@]}"; do
  [ -d "$main/$d" ] || { echo "missing directory: $main/$d" >&2; exit 1; }
  # Excluded scratch: Spark checkpoints, Hadoop local tmp, ER-J1 profile
  # intermediates and Hadoop local-filesystem .crc sidecars.
  find "$main/$d" \
    \( -type d \( -name _checkpoints -o -name _local-tmp -o -name _er-profiles \) -prune \) \
    -o \( -type f ! -name '*.crc' -print0 \) >>"$tmp/external"
done
# Phase 06 to 08 logs that the phase records cite.
find "$main/modules/spark/target" -maxdepth 1 -type f -name '*.log' -print0 >>"$tmp/external"
printf '%s\0' "$main/target/phase-08-sbt-check-r1.txt" \
  "$main/target/phase-08-sbt-check-r2.txt" >>"$tmp/external"

cat "$tmp/tracked" "$tmp/external" | sort -z -u | xargs -0 sha256sum -- >"$tmp/list"
sort -k2 "$tmp/list" >"$out"

echo "tracked files: $(tr -cd '\0' <"$tmp/tracked" | wc -c)"
echo "main-checkout files: $(sort -z -u "$tmp/external" | tr -cd '\0' | wc -c)"
echo "lines written: $(wc -l <"$out")"
echo "tracked files differing from the main checkout: $(wc -l <"$tmp/differs")"
cat "$tmp/differs"
