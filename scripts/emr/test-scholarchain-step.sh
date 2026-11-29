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
#   Idle heartbeat (Phase 15 C-post-load): pipeline-cli load-dynamo runs end to end offline
#   (an aws stub, a stub IMDS on loopback for the credential endpoint, a stub Java 17 whose
#   CLI run deletes the isbusy file, sleeps 3 s and checks that it came back):
#   6. isbusy is touched while the CLI runs, and no heartbeat touches it after a
#      successful exit.
#   7. the same after a failed CLI (exit 1): the step fails and the heartbeat is gone.
#   8. an isbusy path that cannot be touched gives a WARNING and the step still runs.
#   9. the default path is /emr/metricscollector/isbusy, the default interval 60 s, and
#      the heartbeat is stopped in the EXIT trap and before the CLI's exit code is judged.
#  10. time bounds (Phase 15 C-neptune): spark-submit and CLI bounds fit the step timeout,
#      the Neptune file-writing margin fits the neptune-load state, and the execution
#      timeout covers CreateCluster, one step and the neptune-load state
#      (infra/environments/dev/compute.json, infra/stacks/compute/pipeline.tf).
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

# --- Idle heartbeat (checks 6 to 9) ---------------------------------------------------
# Stub IMDSv2 on loopback: a token for PUT, one role name, then placeholder credentials
# (test-only strings, never a real key). It prints its port, then serves until killed.
IMDS_PY='import http.server, json
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def send(self, text):
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_PUT(self):
        self.send("stub-imds-token")
    def do_GET(self):
        if self.path.endswith("/security-credentials/"):
            self.send("stub-role\n")
        else:
            self.send(json.dumps({"Code": "Success", "AccessKeyId": "stub-id", "SecretAccessKey": "stub-placeholder", "Token": "stub-token", "Expiration": "2099-01-01T00:00:00Z"}))
server = http.server.HTTPServer(("127.0.0.1", 0), H)
print(server.server_address[1], flush=True)
server.serve_forever()'
coproc IMDS { exec timeout 300s python3 -I -c "$IMDS_PY"; }
IMDS_PID_SAVED="${IMDS_PID:-}"
trap 'kill "$IMDS_PID_SAVED" 2>/dev/null || true; rm -rf -- "$tmp"' EXIT
imds_port=""
IFS= read -r -t 20 imds_port <&"${IMDS[0]}" || true
[[ "$imds_port" =~ ^[0-9]{2,5}$ ]] || { printf '==> [emr-step-test] FAILED: the stub IMDS did not start\n' >&2; exit 1; }

# aws stub: `aws s3 cp ... SRC DEST` creates DEST.
mkdir -p "$tmp/awsbin" "$tmp/busy"
# shellcheck disable=SC2016 # the stub's own text
printf '%s\n' '#!/usr/bin/env bash' 'for a in "$@"; do last="$a"; done' ': >"$last"' >"$tmp/awsbin/aws"
chmod 0755 "$tmp/awsbin/aws"

# Stub Java 17 that is also the CLI: -version prints the banner; a CLI run removes the
# isbusy file, sleeps 3 s, records whether it was touched again, and exits STUB_CLI_RC.
mkdir -p "$tmp/cli17/bin"
# shellcheck disable=SC2016 # the stub's own text
printf '%s\n' '#!/usr/bin/env bash' \
  'if [[ "${1:-}" == -version ]]; then echo "openjdk version \"17.0.13\" 2024-10-15 LTS" >&2; exit 0; fi' \
  'rm -f -- "$SC_ISBUSY_PATH"' \
  'sleep 3' \
  'if [[ -e "$SC_ISBUSY_PATH" ]]; then : >"$STUB_MARK"; fi' \
  'exit "${STUB_CLI_RC:-0}"' >"$tmp/cli17/bin/java"
chmod 0755 "$tmp/cli17/bin/java"

JAR="s3://stub-artifacts/pipeline/0123456789abcdef0123456789abcdef01234567/jobs/loaders.jar"
# run_cli ISBUSY RC: one offline pipeline-cli load-dynamo run; sets run_rc and run_out.
run_cli() {
  run_rc=0
  run_out="$(SC_ISBUSY_PATH="$1" STUB_CLI_RC="$2" STUB_MARK="$tmp/touched" SC_ISBUSY_INTERVAL=1 \
    SC_IMDS_BASE="http://127.0.0.1:$imds_port/latest" SC_JAVA17_HOMES="$tmp/cli17" PATH="$tmp/awsbin:$PATH" \
    timeout 60s bash "$HELPER" pipeline-cli "$JAR" load-dynamo s3a://stub-graph/runs/r1/spark - AWS_REGION=us-east-2 2>&1)" || run_rc=$?
}
# after_exit ISBUSY: 0 when no heartbeat recreates ISBUSY within 3 intervals of the exit.
after_exit() {
  rm -f -- "$1"
  sleep 3
  [[ ! -e "$1" ]]
}

# 6. Success.
rm -f -- "$tmp/touched"
run_cli "$tmp/busy/isbusy" 0
if [[ "$run_rc" -eq 0 && -e "$tmp/touched" && "$run_out" == *"idle heartbeat: touching $tmp/busy/isbusy every 1s"* ]] && after_exit "$tmp/busy/isbusy"; then
  pass "isbusy touched during the CLI run and not after a successful exit"
else
  fail "isbusy touched during the CLI run and not after a successful exit (rc=$run_rc, out=$run_out)"
fi

# 7. Failure.
rm -f -- "$tmp/touched"
run_cli "$tmp/busy/isbusy" 1
if [[ "$run_rc" -eq 1 && -e "$tmp/touched" && "$run_out" == *"PipelineCli load-dynamo exited 1"* ]] && after_exit "$tmp/busy/isbusy"; then
  pass "the heartbeat stops after a failed CLI"
else
  fail "the heartbeat stops after a failed CLI (rc=$run_rc, out=$run_out)"
fi

# 8. A path that cannot be touched: WARNING, the step still runs.
rm -f -- "$tmp/touched"
run_cli "$tmp/no-such-dir/isbusy" 0
if [[ "$run_rc" -eq 0 && ! -e "$tmp/touched" && "$run_out" == *"WARNING: idle heartbeat cannot touch"* && "$run_out" == *"PipelineCli load-dynamo finished"* ]]; then
  pass "an untouchable isbusy path warns and the step runs"
else
  fail "an untouchable isbusy path warns and the step runs (rc=$run_rc, out=$run_out)"
fi

# 9. Defaults and wiring (the patterns match the literal text).
# shellcheck disable=SC2016
if grep -q -x 'ISBUSY_DEFAULT="/emr/metricscollector/isbusy"' "$HELPER" &&
  grep -q -x 'ISBUSY_INTERVAL="${SC_ISBUSY_INTERVAL:-60}"' "$HELPER" &&
  grep -q -F "trap 'stop_heartbeat; stop_credential_endpoint; rm -rf -- \"\$work\"' EXIT" "$HELPER" &&
  grep -q -x '    stop_heartbeat' "$HELPER"; then
  pass "heartbeat defaults and stop points"
else
  fail "heartbeat defaults and stop points"
fi

# 10. Time bounds (Phase 15 C-neptune): the helper's own bounds sit inside the state
# machine's (infra/environments/dev/compute.json and infra/stacks/compute/pipeline.tf).
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
spark_bound="$(sed -n -E 's/^.*redacted timeout ([0-9]+)s spark-submit .*$/\1/p' "$HELPER")"
cli_bound="$(sed -n -E 's/^    max_seconds=([0-9]+)$/\1/p' "$HELPER")"
bounds_out="" rc=0
# shellcheck disable=SC2016 # Python source: its $ signs are regular expressions
bounds_out="$(timeout 60s python3 -I -c 'import json, re, sys
c = json.load(open(sys.argv[1], encoding="utf-8"))
tf = open(sys.argv[2], encoding="utf-8").read()
helper = open(sys.argv[3], encoding="utf-8").read()
spark, cli = int(sys.argv[4]), int(sys.argv[5])
step, wait, run = c["step_timeout_seconds"], c["neptune_wait_seconds"], c["pipeline_timeout_seconds"]
m = re.search(r"neptune_step_timeout_seconds = var\.neptune_wait_seconds \+ (\d+)", tf)
h = re.search(r"max_seconds=\$\(\(10#\$limit \+ (\d+)\)\)", helper)
assert m and h, "bound expressions not found"
nstep, files = int(m.group(1)), int(h.group(1))
problems = []
if spark + 300 > step: problems.append("spark-submit bound %d + 300 > step %d" % (spark, step))
if cli + 600 + 300 > step: problems.append("CLI bound %d + jar 600 + 300 > step %d" % (cli, step))
if files + 600 + 300 > nstep: problems.append("neptune files %d + jar 600 + 300 > step margin %d" % (files, nstep))
if run < 2700 + max(step, wait + nstep): problems.append("execution %d < 2700 + max(%d, %d + %d)" % (run, step, wait, nstep))
if run > 14400: problems.append("execution %d > 14400 (4 h outer bound)" % run)
if wait > 7200: problems.append("neptune wait %d > 7200" % wait)
if 600 + wait + files > run - 2700: problems.append("neptune helper bound 600 + %d + %d > execution %d - 2700" % (wait, files, run))
print("; ".join(problems) or "ok spark=%d cli=%d step=%d wait=%d neptune-step=%d execution=%d" % (spark, cli, step, wait, wait + nstep, run))
sys.exit(1 if problems else 0)' "$ROOT/infra/environments/dev/compute.json" "$ROOT/infra/stacks/compute/pipeline.tf" "$HELPER" "${spark_bound:-0}" "${cli_bound:-0}" 2>&1)" || rc=$?
if [[ "$rc" -eq 0 && "$bounds_out" == ok* ]]; then
  pass "helper bounds inside the state machine bounds ($bounds_out)"
else
  fail "helper bounds inside the state machine bounds (rc=$rc: $bounds_out)"
fi

if [[ "$failures" -gt 0 ]]; then
  printf '==> [emr-step-test] RESULT FAIL: %s of 10 checks failed\n' "$failures" >&2
  exit 1
fi
printf '==> [emr-step-test] RESULT PASS: 10 of 10 checks passed\n'
