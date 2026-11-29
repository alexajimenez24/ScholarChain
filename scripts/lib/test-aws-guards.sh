#!/usr/bin/env bash
# scripts/lib/test-aws-guards.sh: offline test of the Phase 15 C2 and C-dup guards in
# scripts/lib/common.sh (sc_running_tasks, sc_describe_tasks,
# sc_require_no_running_execution) and of their use in deploy.sh, smoke-test.sh and
# run-bounded-pipeline.sh. No AWS call, no HTTP request: a stub `aws` and a stub `curl`
# first on PATH play the API, with placeholder account 111122223333 (the IAM User Guide's
# documentation account).
#
# Usage:
#   scripts/lib/test-aws-guards.sh
#
# Checks:
#   1. list-tasks denied: sc_running_tasks FAILS (exit 1, names ecs list-tasks), never
#      "no task".
#   2. list-tasks with two tasks, with none ("None" and empty), and with output that is
#      not a task ARN (fails).
#   3. describe-tasks denied FAILS; a partial answer (fewer rows than tasks) FAILS; a full
#      answer gives one row per task. 3b: deploy.sh's exact digest query gives one row per
#      task for two tasks (the stub prints the old flat query tab-joined on one line, as
#      aws-cli text output does, and that form fails); partial and denied still fail.
#   4. list-executions denied FAILS (fail closed); one RUNNING execution refuses; none
#      ("None" and empty) passes; unreadable output refuses.
#   5. smoke-test.sh --unauthenticated-only: list-tasks denied and describe-tasks denied
#      each fail at the health step with the call named; healthy tasks pass (PASS line).
#   6. deploy.sh and smoke-test.sh read tasks only through the helpers (no process
#      substitution of list-tasks, no skip when tasks are missing), and
#      run-bounded-pipeline.sh start checks for a RUNNING execution before it arms the
#      exit guard and before any upload.
# Exit codes: 0 every check passed, 1 a check failed.

# File-wide: the stub texts, the test bodies (run by an inner bash) and the grep patterns
# (literal script text) are single-quoted on purpose.
# shellcheck disable=SC2016

set -Eeuo pipefail
IFS=$'\n\t'

HERE="$(cd "$(dirname "$0")" && pwd)"
LIB="$HERE/common.sh"
SCRIPTS="$HERE/.."
[[ -r "$LIB" ]] || { printf '==> [aws-guards-test] FAILED: %s not found\n' "$LIB" >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/empty"
: >"$tmp/empty/aws"
export STUB_LOG="$tmp/aws.log"
export STUB_SHA="0123456789abcdef0123456789abcdef01234567"
export STUB_DIGEST="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
export STUB_LIST=two STUB_DESCRIBE=healthy STUB_EXEC=empty
# Never a real profile or credential, even if the stub were bypassed.
unset AWS_PROFILE AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
export AWS_CONFIG_FILE="$tmp/empty/aws" AWS_SHARED_CREDENTIALS_FILE="$tmp/empty/aws"

# The stubs' own text: their expansions run in the stub, not here.
# shellcheck disable=SC2016
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'printf "%s\n" "$*" >>"$STUB_LOG"' \
  'while [[ "${1:-}" == --region || "${1:-}" == --no-cli-pager ]]; do if [[ "$1" == --region ]]; then shift 2; else shift; fi; done' \
  'svc="${1:-}" op="${2:-}"; shift 2 || true' \
  'q="" name=""' \
  'while [[ $# -gt 0 ]]; do case "$1" in --query) q="$2"; shift 2 ;; --name) name="$2"; shift 2 ;; *) shift ;; esac; done' \
  'deny() { echo "An error occurred (AccessDeniedException) when calling the $1 operation: User: arn:aws:sts::111122223333:assumed-role/scholarchain-dev-deployment/s is not authorized to perform: $2" >&2; exit 254; }' \
  'T1=arn:aws:ecs:us-east-2:111122223333:task/scholarchain-dev/0123456789abcdef0123456789abcdef' \
  'T2=arn:aws:ecs:us-east-2:111122223333:task/scholarchain-dev/fedcba9876543210fedcba9876543210' \
  'D="sha256:$STUB_DIGEST"' \
  'case "$svc $op" in' \
  '  "sts get-caller-identity") if [[ "$q" == Account ]]; then echo 111122223333; else echo arn:aws:sts::111122223333:assumed-role/scholarchain-dev-deployment/s; fi ;;' \
  '  "ssm get-parameter") case "$name" in */api/endpoint) echo https://abc123.execute-api.us-east-2.amazonaws.com ;; */ecs/cluster-name) echo scholarchain-dev ;; */deploy/image-tag) echo "$STUB_SHA" ;; *) echo unknown ;; esac ;;' \
  '  "ecs describe-services") if [[ "$q" == *taskDefinition* ]]; then echo arn:aws:ecs:us-east-2:111122223333:task-definition/scholarchain-dev-x:1; else printf "2\t2\n"; fi ;;' \
  '  "ecs describe-task-definition") echo "111122223333.dkr.ecr.us-east-2.amazonaws.com/scholarchain-dev-x:$STUB_SHA" ;;' \
  '  "ecs list-tasks") case "$STUB_LIST" in denied) deny ListTasks ecs:ListTasks ;; none) echo None ;; empty) ;; garbage) echo not-a-task-arn ;; *) printf "%s\t%s\n" "$T1" "$T2" ;; esac ;;' \
  '  "ecs describe-tasks") case "$STUB_DESCRIBE" in denied) deny DescribeTasks ecs:DescribeTasks ;; partial) if [[ "$q" == *imageDigest* ]]; then echo "$D"; else printf "RUNNING\tHEALTHY\n"; fi ;; *) case "$q" in "tasks[].containers[0].imageDigest") printf "%s\t%s\n" "$D" "$D" ;; *imageDigest*) printf "%s\n%s\n" "$D" "$D" ;; *) printf "RUNNING\tHEALTHY\nRUNNING\tHEALTHY\n" ;; esac ;; esac ;;' \
  '  "stepfunctions list-executions") case "$STUB_EXEC" in denied) deny ListExecutions states:ListExecutions ;; running) echo run-20261129t010203z-abcdef1 ;; none) echo None ;; garbage) echo "two words" ;; *) ;; esac ;;' \
  '  *) echo "stub: unexpected call $svc $op" >&2; exit 2 ;;' \
  'esac' >"$tmp/bin/aws"
# shellcheck disable=SC2016
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'url="${!#}"' \
  'if [[ "$url" == */healthz ]]; then printf 404; else printf 401; fi' >"$tmp/bin/curl"
chmod 0755 "$tmp/bin/aws" "$tmp/bin/curl"
export PATH="$tmp/bin:$PATH"

failures=0 checks=0
pass() {
  checks=$((checks + 1))
  printf '==> [aws-guards-test] PASS %s\n' "$1"
}
fail() {
  checks=$((checks + 1))
  printf '==> [aws-guards-test] FAIL %s\n' "$1" >&2
  failures=$((failures + 1))
}

# run_lib BODY: runs BODY (bash code) in a fresh bash that sources common.sh; prints its
# stdout and stderr together; returns its exit code.
run_lib() {
  timeout 60s bash -c 'source "$1"; SC_NAME=aws-guards-test; eval "$2"' _ "$LIB" "$1" 2>&1
}

expect() { # NAME WANT_RC TEXT BODY: BODY exits WANT_RC and its output holds TEXT
  local name="$1" want="$2" text="$3" body="$4" out rc=0
  out="$(run_lib "$body")" || rc=$?
  if [[ "$rc" -eq "$want" && "$out" == *"$text"* ]]; then pass "$name"; else fail "$name (rc=$rc, out=$(printf '%s' "$out" | tr '\n' ' '))"; fi
}

# 1 and 2. sc_running_tasks.
STUB_LIST=denied expect "list-tasks denied fails" 1 "could not list the running tasks of query-service" \
  'sc_running_tasks scholarchain-dev query-service; echo "LISTED ${#SC_TASKS[@]}"'
STUB_LIST=two expect "list-tasks lists two tasks" 0 "LISTED 2" \
  'sc_running_tasks scholarchain-dev query-service; echo "LISTED ${#SC_TASKS[@]}"'
STUB_LIST=none expect "list-tasks None is no task" 0 "LISTED 0" \
  'sc_running_tasks scholarchain-dev query-service; echo "LISTED ${#SC_TASKS[@]}"'
STUB_LIST=empty expect "list-tasks empty is no task" 0 "LISTED 0" \
  'sc_running_tasks scholarchain-dev query-service; echo "LISTED ${#SC_TASKS[@]}"'
STUB_LIST=garbage expect "list-tasks output that is not a task ARN fails" 1 "unexpected ecs list-tasks output" \
  'sc_running_tasks scholarchain-dev query-service; echo "LISTED ${#SC_TASKS[@]}"'

# 3. sc_describe_tasks.
STUB_DESCRIBE=denied expect "describe-tasks denied fails" 1 "could not describe 2 task(s)" \
  'sc_running_tasks c s; sc_describe_tasks c "tasks[].[lastStatus,healthStatus]"; echo ROWS'
STUB_DESCRIBE=partial expect "describe-tasks partial answer fails" 1 "described 1 of 2 task(s)" \
  'sc_running_tasks c s; sc_describe_tasks c "tasks[].[lastStatus,healthStatus]"; echo ROWS'
STUB_DESCRIBE=healthy expect "describe-tasks gives one row per task" 0 "ROWS 2" \
  'sc_running_tasks c s; sc_describe_tasks c "tasks[].[lastStatus,healthStatus]"; echo "ROWS ${#SC_TASK_ROWS[@]}"'

# 3b. deploy.sh's exact digest query (Phase 15 review MAJOR): the stub prints a flat
# 'tasks[].containers[0].imageDigest' as aws-cli --output text does, every digest on ONE
# tab-joined line, and an inner-list query one line per task.
DEPLOY_Q="$(sed -n "s/^ *sc_describe_tasks \"\$cluster\" '\([^']*\)'.*/\1/p" "$SCRIPTS/deploy.sh")"
export DEPLOY_Q
if [[ "$DEPLOY_Q" == 'tasks[].[containers[0].imageDigest]' ]]; then
  pass "deploy.sh asks describe-tasks for one digest row per task"
else
  fail "deploy.sh asks describe-tasks for one digest row per task (query: ${DEPLOY_Q:-none found})"
fi
DIGEST_BODY='sc_running_tasks c s; sc_describe_tasks c "$Q"; mapfile -t d < <(printf "%s\n" "${SC_TASK_ROWS[@]}" | sort -u); echo "ROWS ${#SC_TASK_ROWS[@]} DIGESTS ${#d[@]} ${d[0]}"'
STUB_DESCRIBE=healthy Q="$DEPLOY_Q" expect "deploy.sh digest query: two tasks, one row each, one digest" 0 \
  "ROWS 2 DIGESTS 1 sha256:$STUB_DIGEST" "$DIGEST_BODY"
STUB_DESCRIBE=healthy Q='tasks[].containers[0].imageDigest' expect "flat digest query (the bug) is one tab-joined row for two tasks" 1 \
  "described 1 of 2 task(s)" "$DIGEST_BODY"
STUB_DESCRIBE=partial Q="$DEPLOY_Q" expect "deploy.sh digest query: partial answer fails" 1 \
  "described 1 of 2 task(s)" "$DIGEST_BODY"
STUB_DESCRIBE=denied Q="$DEPLOY_Q" expect "deploy.sh digest query: denied fails" 1 \
  "could not describe 2 task(s)" "$DIGEST_BODY"

# 4. sc_require_no_running_execution.
SM=arn:aws:states:us-east-2:111122223333:stateMachine:scholarchain-dev-pipeline
STUB_EXEC=denied expect "list-executions denied refuses (fail closed)" 1 "could not list the RUNNING executions" \
  "sc_require_no_running_execution $SM; echo STARTED"
STUB_EXEC=running expect "a RUNNING execution refuses" 1 "already RUNNING (run-20261129t010203z-abcdef1)" \
  "sc_require_no_running_execution $SM; echo STARTED"
STUB_EXEC=none expect "None RUNNING passes" 0 "STARTED" \
  "sc_require_no_running_execution $SM; echo STARTED"
STUB_EXEC=empty expect "no RUNNING execution passes" 0 "STARTED" \
  "sc_require_no_running_execution $SM; echo STARTED"
STUB_EXEC=garbage expect "unreadable list-executions output refuses" 1 "unexpected list-executions output" \
  "sc_require_no_running_execution $SM; echo STARTED"

# 5. smoke-test.sh end to end against the stubs (unauthenticated checks only).
smoke() {
  timeout 120s bash "$SCRIPTS/smoke-test.sh" --env dev --expect-commit "$STUB_SHA" --unauthenticated-only 2>&1
}
for mode in denied:list denied:describe; do
  out="" rc=0
  if [[ "$mode" == denied:list ]]; then
    out="$(STUB_LIST=denied smoke)" || rc=$?
    want="FAILED step=health: could not list the running tasks"
  else
    out="$(STUB_DESCRIBE=denied smoke)" || rc=$?
    want="FAILED step=health: could not describe 2 task(s)"
  fi
  if [[ "$rc" -eq 1 && "$out" == *"$want"* && "$out" != *"SMOKE env="* ]]; then
    pass "smoke-test.sh fails at the health step when $mode"
  else
    fail "smoke-test.sh fails at the health step when $mode (rc=$rc, out=$(printf '%s' "$out" | tail -3 | tr '\n' ' '))"
  fi
done
out="" rc=0
out="$(smoke)" || rc=$?
if [[ "$rc" -eq 0 && "$out" == *"query-service: 2 task(s) RUNNING HEALTHY"* && "$out" == *"result=PASS-UNAUTHENTICATED-ONLY"* ]]; then
  pass "smoke-test.sh passes with healthy tasks (unauthenticated checks)"
else
  fail "smoke-test.sh passes with healthy tasks (rc=$rc, out=$(printf '%s' "$out" | tail -3 | tr '\n' ' '))"
fi

# 6. Static checks of the three scripts (the patterns are the literal script text).
static_ok=true
for f in deploy.sh smoke-test.sh; do
  if grep -q -E 'sc_aws ecs (list-tasks|describe-tasks)' "$SCRIPTS/$f"; then static_ok=false; fi
  grep -q 'sc_running_tasks "$cluster" "$svc"' "$SCRIPTS/$f" || static_ok=false
  grep -q 'sc_describe_tasks "$cluster"' "$SCRIPTS/$f" || static_ok=false
done
if grep -q -F 'if [[ "${#tasks[@]}" -gt 0 ]]' "$SCRIPTS/deploy.sh"; then static_ok=false; fi
if [[ "$static_ok" == true ]]; then
  pass "deploy.sh and smoke-test.sh read tasks only through the failing helpers"
else
  fail "deploy.sh and smoke-test.sh read tasks only through the failing helpers"
fi
P="$SCRIPTS/run-bounded-pipeline.sh"
check_line="$(grep -n -m1 -F 'sc_require_no_running_execution "$SM_ARN"' "$P" | cut -d: -f1)"
arm_line="$(grep -n -F 'sc_guard_arm "$ENV" "starts_with(Name' "$P" | cut -d: -f1)"
upload_line="$(grep -n -m1 -F 'put_once "$SNAPSHOT_DIR' "$P" | cut -d: -f1)"
if [[ -n "$check_line" && -n "$arm_line" && -n "$upload_line" && "$check_line" -lt "$arm_line" && "$check_line" -lt "$upload_line" ]]; then
  pass "run-bounded-pipeline.sh start refuses a RUNNING execution before the guard and any upload"
else
  fail "run-bounded-pipeline.sh start refuses a RUNNING execution before the guard and any upload (check=$check_line arm=$arm_line upload=$upload_line)"
fi

if [[ "$failures" -gt 0 ]]; then
  printf '==> [aws-guards-test] RESULT FAIL: %s of %s checks failed\n' "$failures" "$checks" >&2
  exit 1
fi
printf '==> [aws-guards-test] RESULT PASS: %s of %s checks passed\n' "$checks" "$checks"
