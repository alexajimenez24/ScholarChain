# shellcheck shell=bash
# scripts/lib/image_check.sh: the package-time check of one built service image (Phase 15
# C-jar). Sourced by scripts/package.sh and by its offline test
# scripts/lib/test-image-check.sh; never executed on its own. Local docker only: no
# network inside the container (--network none), no registry, no AWS call.
#
# Why: in Phase 14 COPY --chmod=0644 also gave /opt/scholarchain mode 0644, the runtime
# uid 10001 could not enter it, and every service task exited 1 with "Unable to access
# jarfile /opt/scholarchain/app.jar". The image built, so nothing failed until ECS ran it.
#
# Two checks per image, both must pass:
#   1. filesystem, as uid 10001 with a shell entrypoint: /opt/scholarchain can be entered,
#      app.jar can be read to the end, and neither the jar nor the directory is writable by
#      the runtime user (build-engineer's command, docker/services/Dockerfile, Phase 15 T2a).
#   2. JVM, the image's own entrypoint and user, no overrides: the JVM must open the jar and
#      reach the service bootstrap, which refuses to start outside AWS with the line
#      "<service>: cannot start: SCHOLARCHAIN_MODE ..." (services Bootstrap). Its exit code
#      is 1 by design, so only the output is checked; a jar the JVM cannot open prints
#      "Unable to access jarfile" instead and fails the check.
# Every result is one greppable line: ==> [<script>] IMAGE-CHECK PASS|FAIL <label> ...

SC_IMAGE_FS_CHECK='test -x /opt/scholarchain && cat /opt/scholarchain/app.jar >/dev/null && test ! -w /opt/scholarchain/app.jar && test ! -w /opt/scholarchain'
SC_IMAGE_JVM_MARKER='cannot start: SCHOLARCHAIN_MODE'

# sc_image_check IMAGE [LABEL]: 0 when IMAGE (a name:tag or an image ID) passes both
# checks, 1 otherwise. LABEL names the image in the result line (default IMAGE).
sc_image_check() {
  local img="$1" label="${2:-$1}" rc=0 out="" last=""
  timeout 60s docker run --rm --network none --user 10001:10001 --entrypoint sh "$img" \
    -c "$SC_IMAGE_FS_CHECK" >/dev/null 2>&1 || rc=$?
  if [[ "$rc" -ne 0 ]]; then
    printf '==> [%s] IMAGE-CHECK FAIL %s: as uid 10001 /opt/scholarchain is not enterable, app.jar is not readable, or one of them is writable (exit %s)\n' \
      "${SC_NAME:-image-check}" "$label" "$rc"
    return 1
  fi
  rc=0
  out="$(timeout 120s docker run --rm --network none "$img" 2>&1)" || rc=$?
  if [[ "$out" != *"$SC_IMAGE_JVM_MARKER"* ]]; then
    last="$(printf '%s\n' "$out" | tail -n 1 | tr -cd '[:print:]' | cut -c 1-200)"
    printf '==> [%s] IMAGE-CHECK FAIL %s: the JVM did not reach the service bootstrap (exit %s, last line: %s)\n' \
      "${SC_NAME:-image-check}" "$label" "$rc" "$last"
    return 1
  fi
  printf '==> [%s] IMAGE-CHECK PASS %s: uid 10001 reads app.jar and cannot write it; the JVM reached the bootstrap\n' \
    "${SC_NAME:-image-check}" "$label"
}
