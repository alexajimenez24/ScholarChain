#!/usr/bin/env bash
# Phase 16 Part 2, task P2-T1: select and hash the inputs APPENDED to the Part 1 freeze
# list before anything is computed from them. It writes only the appended lines, never
# the whole list; freeze-raw.sh (Part 1) is not rerun. Read-only on every input.
#
# Usage:  bash experiments/phase-16/extend-freeze.sh <freeze list> <output appendix>
# Append: cat <output appendix> >> <freeze list>        (once, to the 1314-line list)
# Verify: cd <worktree root> && sha256sum --quiet -c <freeze list>
#
# <freeze list> may be the list before or after the append: only its first 1314 lines
# are read, and their SHA-256 must be the Part 1 value. As in Part 1, tracked files are
# repo-relative and git-ignored files are absolute.
set -euo pipefail
export LC_ALL=C

base_lines=1314
base_sha=e1419a027f81e4df86829b5f9ec31be698515c2ad351228dfda3d684767c22a6
usage='usage: extend-freeze.sh <freeze list> <output appendix>'
list=${1:?$usage}
out=${2:?$usage}
list=$(realpath -e -- "$list")
out=$(realpath -m -- "$out")
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
main=${SCHOLARCHAIN_MAIN:-/home/ajcreator/scholarchain}
case "$out" in
  "$main"/* | "$root"/docs/agent-runs/*) echo "refusing to write $out" >&2; exit 2 ;;
esac
[ "$out" != "$list" ] || { echo "output must not be the freeze list" >&2; exit 2; }
cd "$root"

tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

head -n "$base_lines" -- "$list" >"$tmp/base"
got=$(sha256sum <"$tmp/base")
[ "${got%% *}" = "$base_sha" ] || { echo "first $base_lines lines changed" >&2; exit 1; }

# 0. Each Phase 15 raw run must pass its own SHA256SUMS and list every one of its files.
for run in experiments/b-emr-burst/raw/*/; do
  (cd "$run" && sha256sum --quiet --strict -c SHA256SUMS)
  (cd "$run" && find . -type f ! -name SHA256SUMS -printf '%P\n' | sort) >"$tmp/found"
  sed -E 's/^[0-9a-f]{64} [ *](\.\/)?//' "${run}SHA256SUMS" | sort >"$tmp/named"
  cmp -s "$tmp/found" "$tmp/named" ||
    { echo "SHA256SUMS does not list exactly the files of $run" >&2; exit 1; }
  echo "SHA256SUMS ok: $run ($(wc -l <"$tmp/named") files)"
done

# 1. Tracked inputs.
p16=docs/agent-runs/phase-16
res=experiments/phase-16/results
specs=(
  # Phase 15 raw data, derived tables and plots, and records.
  experiments/b-emr-burst
  experiments/derived
  docs/agent-runs/phase-15
  # Analysis code and tests that Part 2 reruns, with the collector code beside them.
  experiments/analysis
  experiments/lib
  experiments/README.md
  experiments/aws-api-calls.md
  # Manifests, configs and entrypoints of A and C to G (A, C to G have no raw/ run).
  experiments/a-emr-baseline
  experiments/c-embedding-backlog
  experiments/d-query-load
  experiments/e-retrieval-modes
  experiments/f-poison-message
  experiments/g-benchmark-capture
  # Phase 16 Part 1 final records. Not run-log.md (Part 2 appends to it).
  "$p16/prompt.md"
  "$p16/step-00f-experiment-engineer-report.md"
  "$p16/step-00t-test-engineer-report.md"
  "$p16/step-01a-experiment-engineer-report.md"
  "$p16/step-03a-experiment-engineer-report.md"
  # Phase 16 Part 1 results of groups 1 and 2. Not e3/ or results/e3-* (Part 2
  # completes E3).
  "$res/er-metrics.json"
  "$res/er-tables.md"
  "$res/graph-census-25k.json"
  "$res/graph-check.stdout.log"
  "$res/graph-provenance-audit.json"
  "$res/graph-provenance-audit.md"
  "$res/graph-recorded-runs.json"
  "$res/sbt-sparkAnalytics-test.log"
  "$res/spark-known-graph-tests.json"
)
for s in "${specs[@]}"; do
  [ -n "$(git ls-files -- "$s")" ] || { echo "nothing tracked at $s" >&2; exit 1; }
done
git diff --quiet HEAD -- "${specs[@]}" ||
  { echo "a selected tracked file differs from HEAD" >&2; exit 1; }
extra=$(git ls-files --others --exclude-standard -- "${specs[@]}")
[ -z "$extra" ] || { printf 'untracked, not selected:\n%s\n' "$extra" >&2; exit 1; }
git ls-files -z -- "${specs[@]}" >"$tmp/tracked"

differs=0
while IFS= read -r -d '' f; do
  case "$f" in "$p16"/* | experiments/phase-16/*) continue ;; esac
  cmp -s -- "$f" "$main/$f" || { echo "differs from main checkout: $f"; differs=$((differs + 1)); }
done <"$tmp/tracked"

# 2. Git-ignored Phase 15 inputs that exist only in the main checkout (the two
#    directories that Part 1 left out as Phase 15). target/experiments/b-emr-burst there
#    is the import source of the committed raw runs and is not listed again.
: >"$tmp/external"
for d in "$main/target/pipeline-evidence/run-20261129t161529z-383004d" \
  "$main/target/package/383004d7aad4b7986af1f94cdd9b61e23453ade0"; do
  [ -d "$d" ] || { echo "missing directory: $d" >&2; exit 1; }
  find "$d" -type f -print0 >>"$tmp/external"
done

# 3. Git-ignored JUnit XML of the Part 1 sparkAnalytics test run: spark_test_summary.py
#    counted from it and Part 1 did not freeze it. It holds local user properties, so it
#    is listed by hash and not copied into the repository. A later run of the
#    sparkAnalytics tests overwrites these files.
reports=$root/modules/spark/target/test-reports
[ -d "$reports" ] || { echo "missing directory: $reports" >&2; exit 1; }
find "$reports" -maxdepth 1 -type f -name 'TEST-*.xml' -print0 >>"$tmp/external"

cat "$tmp/tracked" "$tmp/external" | sort -z -u | xargs -0 sha256sum -- >"$tmp/new"
sort -k2 "$tmp/new" >"$tmp/sorted"

cut -c67- "$tmp/base" | sort >"$tmp/base-paths"
cut -c67- "$tmp/sorted" | sort >"$tmp/new-paths"
dup=$( (cat "$tmp/base-paths" "$tmp/new-paths") | sort | uniq -d)
[ -z "$dup" ] || { printf 'duplicate paths:\n%s\n' "$dup" >&2; exit 1; }

cp -- "$tmp/sorted" "$out"
echo "tracked files: $(tr -cd '\0' <"$tmp/tracked" | wc -c)"
echo "git-ignored files: $(tr -cd '\0' <"$tmp/external" | wc -c)"
echo "appended lines: $(wc -l <"$out")"
echo "tracked Phase 15 and experiment files differing from the main checkout: $differs"
