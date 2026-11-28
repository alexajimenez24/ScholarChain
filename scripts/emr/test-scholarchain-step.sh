#!/usr/bin/env bash
# scripts/emr/test-scholarchain-step.sh: offline test of the EMR step helper's Java 17
# selection (Phase 14 step 09). No AWS call, no EMR node, no real JVM: stub Java homes in
# a temporary directory print the version banners of Java 8, 17 and 21.
#
# Usage:
#   scripts/emr/test-scholarchain-step.sh
#
# Checks:
#   1. java17 picks the first home whose java reports major version 17, skipping a
#      missing home, a Java 8 home and a later Java 21 home.
#   2. java17 fails (exit 1, a FAILED line naming Java 17) when no home is Java 17, and
#      never falls back to the java on PATH (a Java 17 stub is put first on PATH).
#   3. java17 refuses arguments.
#   4. The default homes start with /usr/lib/jvm/jre-17 (EMR Release Guide JVM override
#      example) and include the aarch64 Corretto 17 directory (m6g nodes).
#   5. pipeline-cli launches PipelineCli with the resolved "$java_bin", never a bare java.
# Exit codes: 0 every check passed, 1 a check failed.

set -Eeuo pipefail
IFS=$'\n\t'

HELPER="$(cd "$(dirname "$0")" && pwd)/scholarchain-step.sh"
[[ -r "$HELPER" ]] || { printf '==> [emr-step-test] FAILED: helper not found: %s\n' "$HELPER" >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

# stub_java DIR BANNER: DIR/bin/java prints BANNER on stderr, as java -version does.
stub_java() {
  mkdir -p "$1/bin"
  printf '%s\n' "$2" >"$1/banner"
  printf '#!/usr/bin/env bash\ncat -- "%s/banner" >&2\n' "$1" >"$1/bin/java"
  chmod 0755 "$1/bin/java"
}
stub_java "$tmp/j8" 'openjdk version "1.8.0_432"'
stub_java "$tmp/j17" 'openjdk version "17.0.13" 2024-10-15 LTS'
stub_java "$tmp/j21" 'openjdk version "21.0.5" 2024-10-15 LTS'
stub_java "$tmp/path" 'openjdk version "17.0.13" 2024-10-15 LTS'

failures=0
pass() { printf '==> [emr-step-test] PASS %s\n' "$1"; }
fail() {
  printf '==> [emr-step-test] FAIL %s\n' "$1" >&2
  failures=$((failures + 1))
}

# 1. First Java 17 home wins.
out="" rc=0
out="$(SC_JAVA17_HOMES="$tmp/missing:$tmp/j8:$tmp/j17:$tmp/j21" timeout 60s bash "$HELPER" java17 2>/dev/null)" || rc=$?
if [[ "$rc" -eq 0 && "$out" == "$tmp/j17/bin/java" ]]; then pass "selects the Java 17 home"; else fail "selects the Java 17 home (rc=$rc, out=$out)"; fi

# 2. No Java 17 home: hard failure, no PATH fallback.
err="" rc=0
err="$(PATH="$tmp/path/bin:$PATH" SC_JAVA17_HOMES="$tmp/j8:$tmp/j21" timeout 60s bash "$HELPER" java17 2>&1 >/dev/null)" || rc=$?
if [[ "$rc" -eq 1 && "$err" == *"no Java 17 runtime found"* ]]; then pass "fails without a Java 17 home"; else fail "fails without a Java 17 home (rc=$rc, err=$err)"; fi

# 3. Arguments refused.
rc=0
SC_JAVA17_HOMES="$tmp/j17" timeout 60s bash "$HELPER" java17 extra >/dev/null 2>&1 || rc=$?
if [[ "$rc" -eq 1 ]]; then pass "java17 refuses arguments"; else fail "java17 refuses arguments (rc=$rc)"; fi

# 4. Default homes.
defaults="$(sed -n -E 's/^JAVA17_HOMES_DEFAULT="([^"]*)"$/\1/p' "$HELPER")"
if [[ "$defaults" == /usr/lib/jvm/jre-17:* && "$defaults" == *"/usr/lib/jvm/java-17-amazon-corretto.aarch64"* ]]; then
  pass "default Java 17 homes"
else
  fail "default Java 17 homes ($defaults)"
fi

# 5. PipelineCli runs on the resolved binary (the pattern matches the literal text).
# shellcheck disable=SC2016
if grep -q -E '"\$java_bin" -Xmx4g -cp "\$work/loaders\.jar" scholarchain\.storage\.PipelineCli' "$HELPER" &&
  ! grep -q -E '(^|[[:space:]])java -Xmx' "$HELPER"; then
  pass "PipelineCli launched with the Java 17 binary"
else
  fail "PipelineCli launched with the Java 17 binary"
fi

if [[ "$failures" -gt 0 ]]; then
  printf '==> [emr-step-test] RESULT FAIL: %s of 5 checks failed\n' "$failures" >&2
  exit 1
fi
printf '==> [emr-step-test] RESULT PASS: 5 of 5 checks passed\n'
