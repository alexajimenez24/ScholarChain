#!/usr/bin/env bash
# scripts/lib/test-image-check.sh: offline test of the package-time image check (Phase 15
# C-jar, scripts/lib/image_check.sh and scripts/package.sh --check-images). No Docker
# daemon, no image, no AWS call: a stub `docker` first on PATH plays three images.
#
# Usage:
#   scripts/lib/test-image-check.sh
#
# Stub images: "good" (filesystem check exits 0, the JVM prints the bootstrap refusal),
# "baddir" (the filesystem check exits 1, like the Phase 14 images whose directory had
# mode 0644) and "badjvm" (the filesystem check passes, the JVM prints "Unable to access
# jarfile").
# Checks:
#   1. a good image passes (exit 0, one PASS line).
#   2. a bad-directory image fails (exit 1, a FAIL line naming uid 10001) and its JVM is
#      never started.
#   3. a bad-JVM image fails (exit 1, the FAIL line quotes the JVM's last line).
#   4. the filesystem run carries --rm --network none --user 10001:10001 --entrypoint sh;
#      the JVM run carries --rm --network none and neither --user nor --entrypoint.
#   5. package.sh --check-images exits 1 when any image fails and 0 when all pass.
#   6. package.sh checks every image before its first tag, and tags the checked image ID.
# Exit codes: 0 every check passed, 1 a check failed.

set -Eeuo pipefail
IFS=$'\n\t'

HERE="$(cd "$(dirname "$0")" && pwd)"
LIB="$HERE/image_check.sh"
PACKAGE="$HERE/../package.sh"
[[ -r "$LIB" && -r "$PACKAGE" ]] || { printf '==> [image-check-test] FAILED: %s or %s not found\n' "$LIB" "$PACKAGE" >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/bin"
export STUB_LOG="$tmp/docker.log"
# The stub's own text: its expansions run in the stub, not here.
# shellcheck disable=SC2016
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'printf "%s\n" "$*" >>"$STUB_LOG"' \
  'ep=false img=""' \
  'for a in "$@"; do' \
  '  case "$a" in' \
  '    --entrypoint) ep=true ;;' \
  '    baddir | badjvm | good) img="$a" ;;' \
  '  esac' \
  'done' \
  'if [[ "$ep" == true ]]; then [[ "$img" != baddir ]]; exit; fi' \
  'if [[ "$img" == good ]]; then echo "svc: cannot start: SCHOLARCHAIN_MODE must be aws" >&2; exit 1; fi' \
  'echo "Error: Unable to access jarfile /opt/scholarchain/app.jar" >&2' \
  'exit 1' >"$tmp/bin/docker"
chmod 0755 "$tmp/bin/docker"
export PATH="$tmp/bin:$PATH"

# shellcheck source=lib/image_check.sh
source "$LIB"
SC_NAME=image-check-test

failures=0
pass() { printf '==> [image-check-test] PASS %s\n' "$1"; }
fail() {
  printf '==> [image-check-test] FAIL %s\n' "$1" >&2
  failures=$((failures + 1))
}

# 1. Good image.
: >"$STUB_LOG"
out="" rc=0
out="$(sc_image_check good)" || rc=$?
if [[ "$rc" -eq 0 && "$out" == *"IMAGE-CHECK PASS good"* ]]; then pass "a good image passes"; else fail "a good image passes (rc=$rc, out=$out)"; fi

# 4. Flags of both runs (from the good image's two calls).
fs_call="$(sed -n 1p "$STUB_LOG")"
jvm_call="$(sed -n 2p "$STUB_LOG")"
fs_ok=true
for f in 'run --rm --network none --user 10001:10001 --entrypoint sh good -c' 'test ! -w /opt/scholarchain'; do
  [[ "$fs_call" == *"$f"* ]] || fs_ok=false
done
if [[ "$fs_ok" == true && "$jvm_call" == "run --rm --network none good" ]]; then
  pass "hardened docker run flags"
else
  fail "hardened docker run flags (fs=$fs_call, jvm=$jvm_call)"
fi

# 2. Bad directory: fails, and no JVM run follows.
: >"$STUB_LOG"
out="" rc=0
out="$(sc_image_check baddir)" || rc=$?
calls="$(wc -l <"$STUB_LOG")"
if [[ "$rc" -eq 1 && "$out" == *"IMAGE-CHECK FAIL baddir: as uid 10001"* && "$calls" -eq 1 ]]; then
  pass "a bad-directory image fails before its JVM starts"
else
  fail "a bad-directory image fails before its JVM starts (rc=$rc, calls=$calls, out=$out)"
fi

# 3. Bad JVM start.
out="" rc=0
out="$(sc_image_check badjvm)" || rc=$?
if [[ "$rc" -eq 1 && "$out" == *"IMAGE-CHECK FAIL badjvm"*"Unable to access jarfile"* ]]; then
  pass "an image whose JVM cannot open the jar fails"
else
  fail "an image whose JVM cannot open the jar fails (rc=$rc, out=$out)"
fi

# 5. The package step itself: one bad image fails it; all good passes.
rc=0
timeout 120s bash "$PACKAGE" --check-images good baddir good >"$tmp/pkg-bad.out" 2>&1 || rc=$?
if [[ "$rc" -eq 1 ]] && grep -q 'FAILED step=image-check: 1 of 3 images failed' "$tmp/pkg-bad.out"; then
  pass "package.sh --check-images fails on a bad image"
else
  fail "package.sh --check-images fails on a bad image (rc=$rc: $(tr '\n' ' ' <"$tmp/pkg-bad.out"))"
fi
rc=0
timeout 120s bash "$PACKAGE" --check-images good good >"$tmp/pkg-good.out" 2>&1 || rc=$?
if [[ "$rc" -eq 0 ]] && grep -q 'OK: 2 of 2 images passed' "$tmp/pkg-good.out"; then
  pass "package.sh --check-images passes good images"
else
  fail "package.sh --check-images passes good images (rc=$rc: $(tr '\n' ' ' <"$tmp/pkg-good.out"))"
fi

# 6. Order in the build path (the pattern matches the literal text).
# shellcheck disable=SC2016
check_line="$(grep -n -m1 -F 'sc_image_check "$id"' "$PACKAGE" | cut -d: -f1)"
# shellcheck disable=SC2016
tag_line="$(grep -n -m1 -F 'docker tag "${IMAGE_ID[$img]}"' "$PACKAGE" | cut -d: -f1)"
# shellcheck disable=SC2016
if [[ -n "$check_line" && -n "$tag_line" && "$check_line" -lt "$tag_line" ]] && ! grep -q -F 'docker tag "scholarchain-$img:local"' "$PACKAGE"; then
  pass "images are checked before tagging, and the checked ID is tagged"
else
  fail "images are checked before tagging, and the checked ID is tagged (check=$check_line, tag=$tag_line)"
fi

if [[ "$failures" -gt 0 ]]; then
  printf '==> [image-check-test] RESULT FAIL: %s of 6 checks failed\n' "$failures" >&2
  exit 1
fi
printf '==> [image-check-test] RESULT PASS: 6 of 6 checks passed\n'
