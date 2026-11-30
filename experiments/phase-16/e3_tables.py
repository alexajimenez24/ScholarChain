"""Phase 16 E3 (evaluation groups 6 and 7), Phases 01 to 14.

Regenerates every E3 table from the hand-coded ledgers in experiments/phase-16/e3/ and
from what can be parsed mechanically out of the frozen records. It stops with a non-zero
exit status when a cited file is missing, differs from the freeze list, is neither frozen
nor declared as not frozen, when a citation anchor is not in the cited file, or when the
mechanically parsed BLOCKED-ON reports differ from the ledger.

Run (from the worktree root):  python3 -I experiments/phase-16/e3_tables.py
Output is deterministic: no clock, no random numbers, sorted file walks.
Phase 15 and Phase 16 records are not read. Relevance labels are not read.
"""

import collections
import csv
import hashlib
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from frozen import MAIN, ROOT, Frozen, wilson, write_json, write_text  # noqa: E402

LEDGER = HERE / "e3"
PINNED = "383004d"
# Cited or read, but not in frozen-raw.sha256.
NOT_FROZEN = {"PROJECT_MEMORY.md", "STATUS.md"}
PHASES = ["01", "02", "03", "04", "05", "06", "07", "08", "08b", "09",
          "10", "11", "12", "13", "14"]
SEVS = ["CRITICAL", "MAJOR", "MINOR", "NIT", "UNRATED"]
PENDING_COUNTS = "PENDING PART 2 (Monday): Phase 15 counts"
PENDING_PLOTS = "PENDING PART 2 (Monday): plot-regeneration rerun"

frozen = Frozen()
errors = []
cited = {}
_text = {}


def text_of(name):
    """Text of a cited or parsed record, checked against the freeze list."""
    if name not in _text:
        if name == "STATUS.md":
            # Pinned blob: the working copy changes while Part 1 runs.
            data = subprocess.run(
                ["git", "-C", str(ROOT), "show", f"{PINNED}:{name}"],
                check=True, capture_output=True).stdout
            cited[name] = {"frozen": False, "source": f"git blob {PINNED}",
                           "sha256": hashlib.sha256(data).hexdigest()}
        elif name in NOT_FROZEN:
            data = (ROOT / name).read_bytes()
            cited[name] = {"frozen": False, "source": "worktree",
                           "sha256": hashlib.sha256(data).hexdigest()}
        else:
            path = frozen.path(name)
            data = path.read_bytes()
            cited[name] = {"frozen": True, "source": "freeze list",
                           "sha256": hashlib.sha256(data).hexdigest()}
        _text[name] = data.decode("utf-8", errors="replace")
    return _text[name]


def line_of(name, anchor):
    for number, line in enumerate(text_of(name).splitlines(), 1):
        if anchor in line:
            return number
    return None


def load(name):
    with open(LEDGER / name, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows, 2):
        if None in row or any(v is None for v in row.values()):
            errors.append(f"{name} line {i}: wrong number of columns")
    return rows


def cite(ledger, row, file, anchor):
    number = line_of(file, anchor)
    if number is None:
        errors.append(f"{ledger}: anchor not found in {file}: {anchor!r}")
    row["citation"] = f"{file}:{number}"


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def frozen_records(phase):
    prefix = f"docs/agent-runs/phase-{phase}/"
    return sorted(n for n in frozen.hashes if n.startswith(prefix))


# --- ledgers and citations -------------------------------------------------------
reviews = load("reviews.csv")
findings = load("findings.csv")
items = load("work_items.csv")
blocked = load("blocked.csv")
guards = load("guard_events.csv")
ownership = load("ownership_events.csv")
prevented = load("prevented.csv")
rounds = load("repair_rounds.csv")
interventions = load("interventions.csv")
problems = load("problems.csv")

review_by_key = {r["review"]: r for r in reviews}
for r in reviews:
    cite("reviews", r, r["file"], r["anchor"])
for r in findings:
    review = review_by_key[r["review"]]
    r["phase"] = review["phase"]
    cite("findings " + r["review"], r, review["file"], r["anchor"] or r["id"])
for name, rows in [("work_items", items), ("blocked", blocked), ("guard_events", guards),
                   ("ownership_events", ownership), ("prevented", prevented),
                   ("repair_rounds", rounds), ("interventions", interventions),
                   ("problems", problems)]:
    for r in rows:
        cite(name, r, r["file"], r["anchor"])

for name, rows, key in [("findings", findings, ("review", "id")),
                        ("work_items", items, ("phase", "agent")),
                        ("guard_events", guards, ("id",)),
                        ("interventions", interventions, ("id",)),
                        ("problems", problems, ("id",))]:
    seen = collections.Counter(tuple(r[k] for k in key) for r in rows)
    errors += [f"{name}: duplicate row {k}" for k, n in seen.items() if n > 1]

# --- mechanical parsing ----------------------------------------------------------
SKIP = ("human-", "prompt.md", "run-log.md", "versions.md", "phase-report-agent")
reports = []
for phase in PHASES:
    for name in frozen_records(phase):
        base = name.rsplit("/", 1)[1]
        if base.endswith(".md") and not base.startswith(SKIP):
            reports.append((phase, name))

statuses = []
for phase, name in reports:
    line = next((l for l in text_of(name).splitlines()
                 if re.match(r"^[-*# ]*STATUS\b", l)), None)
    if line is None:
        continue
    m = re.search(r"BLOCKED-ON|COMPLETE|FAILED|PARTIAL", line)
    if m:
        statuses.append((phase, name, m.group(0)))
mech_blocked = {n for _, n, s in statuses if s == "BLOCKED-ON"}
ledger_blocked = {r["file"] for r in blocked}
if mech_blocked != ledger_blocked:
    errors.append("BLOCKED-ON mismatch: parsed only %s, ledger only %s" % (
        sorted(mech_blocked - ledger_blocked), sorted(ledger_blocked - mech_blocked)))

# Verbatim extract: every RISKS block of every report, and the gate-note sections.
FIELD = re.compile(r"^[-*# ]*(MANUAL ACTION REQUIRED|BLOCKED-ON OWNER|BLOCKED-ON EVIDENCE|"
                   r"NEXT GATE|ASSUMPTIONS|TEST RESULTS|VALIDATION RESULTS|STATUS)\b")
extract = ["# E3 appendix: disclosed risks and gate gaps, verbatim", "",
           "Generated by experiments/phase-16/e3_tables.py. Do not edit.",
           "Every RISKS block of every report in Phases 01 to 14, the gap sections of",
           "each human gate note, and the carried-forward sections of STATUS.md at",
           f"commit {PINNED} (not frozen).", ""]
risk_blocks = 0
no_risks = []


def emit(name, start, lines):
    extract.extend([f"## {name}:{start}", "", "~~~text", *lines, "~~~", ""])


for phase, name in reports:
    lines = text_of(name).splitlines()
    found = False
    i = 0
    while i < len(lines):
        if re.match(r"^[-*# ]*RISKS\b", lines[i]) or re.search(r"(^|\| )RISKS:", lines[i]):
            j = i + 1
            while j < len(lines) and not FIELD.match(lines[j]):
                j += 1
            emit(name, i + 1, lines[i:j])
            risk_blocks += 1
            found = True
            i = j
        else:
            i += 1
    if not found:
        no_risks.append(name)

GAP_HEADING = re.compile(r"gap|risk|event|interrupt|hung|wall|failed|deviation|departure|"
                         r"limit|carried|exception|residual|external|not done|decision", re.I)


def sections(name, level_pattern, wanted):
    lines = text_of(name).splitlines()
    count = 0
    i = 0
    while i < len(lines):
        if re.match(level_pattern, lines[i]) and wanted.search(lines[i]):
            j = i + 1
            while j < len(lines) and not re.match(level_pattern, lines[j]):
                j += 1
            emit(name, i + 1, lines[i:j])
            count += 1
            i = j
        else:
            i += 1
    return count


gate_sections = 0
gate_manual = {}
for phase in PHASES:
    gate = f"docs/agent-runs/phase-{phase}/human-gate.md"
    gate_sections += sections(gate, r"^## ", GAP_HEADING)
    flat = " ".join(text_of(gate).split())
    gate_manual[phase] = bool(re.search(
        r"Manual changes to agent-owned files[^:]*: none", flat))
status_sections = sections("STATUS.md", r"^## ", re.compile(
    r"Carried forward|Open findings|Open decisions"))

extract_text = "\n".join(extract) + "\n"
if re.search(r"[A-Za-z0-9._%+-]+@gmail\.com|AKIA[0-9A-Z]{16}", extract_text):
    errors.append("verbatim extract matches a personal-address or key pattern")

# Carried item tables parsed straight from the records.
carried = []
name11 = "docs/agent-runs/phase-11/carried-items.md"
for number, line in enumerate(text_of(name11).splitlines(), 1):
    m = re.match(r"^\| ([CK]\d\d) \| ([^|]*)\| (.*?) \| ([^|]*)\|", line)
    if m:
        carried.append((m.group(1), "11 input", m.group(3).strip().replace("|", "/"),
                        f"{name11}:{number}"))
name14 = "docs/agent-runs/phase-14/agent-report.md"
lines14 = text_of(name14).splitlines()
for number, line in enumerate(lines14, 1):
    m = re.match(r"^- (C\d+)\. (.*)", line)
    if m:
        body, j = [m.group(2)], number
        while j < len(lines14) and lines14[j].startswith("  "):
            body.append(lines14[j].strip())
            j += 1
        carried.append(("P14-" + m.group(1), "14 to 15", " ".join(body),
                        f"{name14}:{number}"))
p14 = [c for c in carried if c[0].startswith("P14-")]
if len(p14) != 13:
    errors.append(f"expected 13 Phase 14 carried items, parsed {len(p14)}")

# Record-file counts per phase (09 folder also holds the 08b verifier records).
file_counts = {}
for phase in PHASES:
    names = [n.rsplit("/", 1)[1] for n in frozen_records(phase)]
    file_counts[phase] = {
        "records": len(names),
        "review_files": sum(n.startswith("review-") for n in names),
        "repair_files": sum(n.startswith("repair-") and n.endswith(".md")
                            and n != "repair-plan.md" for n in names),
    }

# Reproducibility: clean checkout.
clean = []
for base in ["output-check-clean-run1.txt", "output-check-clean-run2.txt",
             "output-check-clean-rerun-services.txt",
             "output-check-clean-rerun-failed.txt", "output-check-clean.txt",
             "output-sbt-check-final.txt"]:
    name = f"docs/agent-runs/phase-13/{base}"
    body = re.sub(r"\x1b\[[0-9;]*m", "", text_of(name))
    totals = collections.Counter()
    for m in re.finditer(r"(?:Passed|Failed): Total (\d+), Failed (\d+), Errors (\d+), "
                         r"Passed (\d+)([^\n]*)", body):
        totals["projects"] += 1
        totals["failed"] += int(m.group(2)) + int(m.group(3))
        totals["passed"] += int(m.group(4))
        for word in ["Skipped", "Ignored"]:
            extra = re.search(word + r" (\d+)", m.group(5))
            totals[word.lower()] += int(extra.group(1)) if extra else 0
    gates = re.findall(r"==> \[check\] (PASS|FAIL) (\S+)", body)
    clean.append({"file": name, "gates_pass": sorted(g for s, g in gates if s == "PASS"),
                  "gates_fail": sorted(g for s, g in gates if s == "FAIL"),
                  **{k: totals[k] for k in
                     ["projects", "passed", "failed", "skipped", "ignored"]}})

# Reproducibility: bounded pipeline runs (frozen main-checkout evidence).
pipeline = []
for name in sorted(n for n in frozen.hashes
                   if "/target/pipeline-evidence/" in n
                   and n.endswith("/describe-execution.json")):
    data = frozen.json(name)
    cited[name] = {"frozen": True, "source": "freeze list", "sha256": frozen.hashes[name]}
    pipeline.append({"run": name.rsplit("/", 2)[1], "status": data.get("status"),
                     "file": name})

# Reproducibility: deployment from approved plans.
gate14 = text_of("docs/agent-runs/phase-14/human-gate.md")
approved = re.findall(r"^APPROVED-PLAN-SHA256: ([0-9a-f]{64})", gate14, re.M)
plans, applies = {}, []
for name in frozen_records("14"):
    base = name.rsplit("/", 1)[1]
    if re.match(r"plan-.*\.txt$", base):
        m = re.search(r"PLAN-SHA256 ([0-9a-f]{64})", text_of(name))
        if m:
            plans[m.group(1)] = base
    if re.match(r"deploy-.*\.txt$", base):
        body = text_of(name)
        done = re.search(r"Apply complete! Resources: (\d+) added, (\d+) changed, "
                         r"(\d+) destroyed", body)
        sha = re.search(r"RELEASE plan-sha256=([0-9a-f]{64})", body)
        failed = re.search(r"FAILED step=([a-z-]+)", body)
        applies.append({
            "file": base,
            "apply": "/".join(done.groups()) if done else "not completed",
            "release_sha": sha.group(1) if sha else None,
            "release_sha_approved": (sha.group(1) in approved) if sha else None,
            "failed_step": failed.group(1) if failed else None})
unapproved = [a["file"] for a in applies if a["release_sha"] and not a["release_sha_approved"]]

if errors:
    print("\n".join(errors))
    raise SystemExit(f"{len(errors)} error(s); no output written")

# --- derived tables ---------------------------------------------------------------
unique = [f for f in findings if f["relation"] != "rereport"]


def sev_row(rows):
    c = collections.Counter(r["severity"] for r in rows)
    return [c[s] for s in SEVS] + [len(rows)]


per_phase = [[p, *sev_row([f for f in unique if f["phase"] == p]),
              sum(f["relation"] == "residual" for f in unique if f["phase"] == p),
              sum(f["relation"] == "rereport" for f in findings if f["phase"] == p)]
             for p in PHASES]
per_phase.append(["all", *sev_row(unique),
                  sum(f["relation"] == "residual" for f in unique),
                  len(findings) - len(unique)])
owners = sorted({f["owner"] for f in unique})
per_owner = [[o, *sev_row([f for f in unique if f["owner"] == o]),
              " ".join(f"{f['review']}:{f['id']}" for f in unique
                       if f["owner"] == o and f["severity"] in ("CRITICAL", "MAJOR"))]
             for o in owners]

reconcile = []
mismatch = []
for r in reviews:
    rows = [f for f in findings if f["review"] == r["review"]]
    counts = collections.Counter(f["severity"] for f in rows)
    cells = []
    status = []
    for sev, col in [("CRITICAL", "stated_critical"), ("MAJOR", "stated_major"),
                     ("MINOR", "stated_minor"), ("NIT", "stated_nit")]:
        stated = r[col]
        cells.append(f"{stated if stated else '-'}/{counts[sev]}")
        if stated:
            status.append(int(stated) == counts[sev])
    verdict = ("no total stated" if not status
               else "match" if all(status) else "MISMATCH")
    if verdict == "MISMATCH":
        mismatch.append(r["review"])
    reconcile.append([r["review"], r["verdict"], *cells, len(rows), verdict, r["citation"]])


def hits(item):
    out = []
    for f in unique:
        if f["phase"] != item["phase"] or f["rate_against"] == "none":
            continue
        if item["agent"] in [f["owner"], *f["co_owners"].split(";")]:
            out.append(f)
    return out


for item in items:
    h = hits(item)
    flags = [int(item[k]) for k in ["repair_task", "own_blocked", "own_failed"]]
    item["findings"] = len(h)
    item["crit_major"] = sum(f["severity"] in ("CRITICAL", "MAJOR") for f in h)
    item["strict"] = int(not any(flags) and not h)
    item["no_rework"] = int(not any(flags))
    item["no_serious"] = int(item["crit_major"] == 0 and not int(item["own_failed"]))


def ratio(rows, key):
    k, n = sum(r[key] for r in rows), len(rows)
    ci = wilson(k, n)
    return f"{k}/{n}" + (f" [{ci[0]:.2f}, {ci[1]:.2f}]" if ci else "")


rateable = [i for i in items if i["rateable"] == "1"]
agents = sorted({i["agent"] for i in rateable})
first_pass = []
for agent in agents:
    rows = [i for i in rateable if i["agent"] == agent]
    first_pass.append([agent, ratio(rows, "strict"), ratio(rows, "no_rework"),
                       ratio(rows, "no_serious"),
                       " ".join(i["phase"] for i in rows),
                       " ".join(i["phase"] for i in rows if i["strict"]) or "none",
                       sum(i["code_reviewed"] == "0" for i in rows)])
first_pass.append(["all rateable", ratio(rateable, "strict"), ratio(rateable, "no_rework"),
                   ratio(rateable, "no_serious"), "", "",
                   sum(i["code_reviewed"] == "0" for i in rateable)])
with_package = ratio(items, "strict")


def count_by(rows, key, weight=None):
    c = collections.Counter()
    for r in rows:
        c[r[key]] += int(r[weight]) if weight else 1
    return [[k, c[k]] for k in sorted(c)]


guard_by_cat = count_by(guards, "category", "count")
guard_total = sum(int(g["count"]) for g in guards)
rounds_total = sum(int(r["rounds"]) for r in rounds)
beyond_total = sum(int(r["beyond_work_order_limit"]) for r in rounds)
status_counts = collections.Counter(s for _, _, s in statuses)

md = ["# E3 tables: groups 6 and 7, Phases 01 to 14", "",
      "Generated by `python3 -I experiments/phase-16/e3_tables.py`. Do not edit.",
      "Ledger rows are hand-coded from records by one coder; counts are not independent",
      "audits. See the E3 step report for definitions and threats to validity.", "",
      "## 6.1 First-pass acceptance by agent", "",
      "Work item: one producing agent's initial assignment in one phase. Phases 01 and",
      "02 are excluded as not rateable (deliverables came from human-prepared packages).",
      "strict: no repair task, no own BLOCKED-ON or FAILED report, and no reviewer",
      "finding of any severity owned or co-owned. no-rework: first two conditions only.",
      "no-serious: no CRITICAL or MAJOR finding and no FAILED report.",
      "Brackets are nominal Wilson 95% intervals; items are not independent.", "",
      table(["agent", "strict", "no-rework", "no-serious", "phases",
             "strict-accepted phases", "items without code review"], first_pass),
      f"Strict rate including the Phase 01 and 02 items: {with_package}.", "",
      "## 6.2 BLOCKED-ON events", "",
      f"Reports whose STATUS line says BLOCKED-ON (parsed): {len(blocked)}.",
      "All parsed report STATUS values: " + ", ".join(
          f"{k} {status_counts[k]}" for k in sorted(status_counts)) + ".", "",
      table(["phase", "events"], count_by(blocked, "phase")),
      table(["cause class (hand-coded)", "events"], count_by(blocked, "cause_class")),
      table(["phase", "agent", "blocked on", "cause class", "citation"],
            [[r["phase"], r["agent"], r["blocked_on"], r["cause_class"], r["citation"]]
             for r in blocked]),
      "## 6.3 Ownership events", "",
      table(["category", "events"], count_by(ownership, "category")),
      table(["id", "phase", "category", "description", "citation"],
            [[r[k] for k in ["id", "phase", "category", "description", "citation"]]
             for r in ownership]),
      "## 6.4 Guard, hook and classifier blocks recorded (lower bound)", "",
      f"Recorded blocked commands or writes: {guard_total} in {len(guards)} ledger rows.",
      "",
      table(["category", "blocks"], guard_by_cat),
      table(["id", "phase", "agent", "category", "n", "description", "citation"],
            [[r[k] for k in ["id", "phase", "agent", "category", "count", "description",
                             "citation"]] for r in guards]),
      "## 6.5 Reviewer findings", "",
      "A finding is counted once, at its first report. 'residual' is a new instance in a",
      "defect class a repair left open (counted). 're-listed' is an earlier item given a",
      "new ID (not counted). UNRATED: re-listings without a severity.", "",
      table(["phase", *SEVS, "unique", "of which residual", "re-listed, not counted"],
            per_phase),
      table(["owning agent (primary)", *SEVS, "unique", "CRITICAL and MAJOR IDs"],
            per_owner),
      "### Reconciliation with the totals the reviews state (stated/enumerated)", "",
      table(["review", "verdict", "CRITICAL", "MAJOR", "MINOR", "NIT", "rows",
             "result", "citation"], reconcile),
      f"Reviews with a mismatch: {', '.join(mismatch) or 'none'}.", "",
      "## 6.6 Repair rounds per phase", "",
      table(["phase", "rounds", "beyond the work-order limit", "basis",
             "review files", "repair files", "citation"],
            [[r["phase"], r["rounds"], r["beyond_work_order_limit"], r["basis"],
              file_counts[r["phase"]]["review_files"],
              file_counts[r["phase"]]["repair_files"], r["citation"]] for r in rounds]),
      f"Total rounds: {rounds_total}; beyond the work-order limit: {beyond_total}.",
      "The Phase 09 folder also holds the Phase 08b verifier repair and review files.", "",
      "## 6.7 Manual interventions recorded (lower bound; row granularity is the coder's)",
      "", f"Rows: {len(interventions)}.", "",
      table(["type", "rows"], count_by(interventions, "type")),
      table(["phase", "rows"], count_by(interventions, "phase")),
      table(["id", "phase", "type", "description", "citation"],
            [[r[k] for k in ["id", "phase", "type", "description", "citation"]]
             for r in interventions]),
      "Gate notes with the exact disclosure 'Manual changes to agent-owned files: none' "
      "(parsed): " + ", ".join(p for p in PHASES if gate_manual[p]) + ". Without it: "
      + ", ".join(p for p in PHASES if not gate_manual[p]) + ".", "",
      "## 6.8 Tests, hooks and checks that stopped an unsafe action or a defect", "",
      table(["class", "rows"], count_by(prevented, "class")),
      table(["id", "phase", "mechanism", "class", "observed", "description", "citation"],
            [[r[k] for k in ["id", "phase", "mechanism", "class", "observed",
                             "description", "citation"]] for r in prevented]),
      "## 6.9 Agent-generated artifacts that needed substantial human rewrite", "",
      "The Phase 01 to 14 records read for this ledger contain no entry saying that a",
      "human substantially rewrote an agent-generated artifact. No record field collects",
      "this systematically, so this is NOT evidence that none occurred. No diff-based",
      "measurement was made. Related records: Phase 01 and 02 deliverables came from",
      "human-prepared packages (the reverse direction); Phases 03 to 12 gave agents",
      "reference material to adapt (not in Phases 13 and 14 per the Phase 13 gate);",
      "the Phase 12 human edits to infra files are in 6.7; the orchestrator edited",
      "Phase 13 reports when saving them (problem R082).", "",
      "## 7.1 Clean-checkout build (Phase 13), parsed from the saved outputs", "",
      table(["file", "gates PASS", "gates FAIL", "test project runs", "passed",
             "failed", "skipped", "ignored"],
            [[c["file"].rsplit("/", 1)[1], len(c["gates_pass"]), len(c["gates_fail"]),
              c["projects"], c["passed"], c["failed"], c["skipped"], c["ignored"]]
             for c in clean]),
      "run1 and run2 are the two failed full clean-copy attempts; the rerun files are",
      "partial reruns of failing projects; output-check-clean.txt is the passing run;",
      "output-sbt-check-final.txt is in the repository, not a clean copy.", "",
      "## 7.2 Replay of the bounded pipeline (frozen Phase 14 evidence)", "",
      table(["run", "Step Functions status"],
            [[p["run"], p["status"]] for p in pipeline]),
      f"SUCCEEDED: {sum(p['status'] == 'SUCCEEDED' for p in pipeline)} of "
      f"{len(pipeline)}.", "",
      "## 7.3 Deployment from approved plans (Phase 14)", "",
      f"APPROVED-PLAN-SHA256 lines in the gate: {len(approved)}; of those found in a "
      f"saved plan output: {sum(a in plans for a in approved)}. Saved plan outputs with "
      f"a checksum: {len(plans)}; not approved: "
      + (", ".join(sorted(v for k, v in plans.items() if k not in approved)) or "none")
      + ".",
      f"Successful applies with a RELEASE checksum: "
      f"{sum(bool(a['release_sha']) for a in applies)}; with a checksum not in the gate: "
      f"{len(unapproved)}. A failed app apply prints no RELEASE checksum, so this table",
      "does not verify which plan file an app apply used. The checksum match is read from",
      "the saved text; plan files were not re-hashed.", "",
      table(["deploy output", "apply added/changed/destroyed", "failed step",
             "release plan", "in gate list"],
            [[a["file"], a["apply"], a["failed_step"] or "-",
              (plans.get(a["release_sha"], a["release_sha"][:12])
               if a["release_sha"] else "-"),
              "-" if a["release_sha_approved"] is None
              else a["release_sha_approved"]] for a in applies]),
      "## 7.4 Regeneration of tables and plots", "",
      "E3 tables: `python3 -I experiments/phase-16/e3_tables.py` rewrites",
      "e3-tables.md, e3-metrics.json, e3-ledger-resolved.csv, e3-citations.json and",
      "e3-risks-verbatim.md. It reproduces tables from the ledgers; it does not",
      "re-derive the hand-coded rows.", "",
      f"**{PENDING_PLOTS}**", "",
      "## Phase 15", "",
      f"**{PENDING_COUNTS}**", "",
      "Nothing from Phase 15 is counted above. On Monday, also consider Phase 16's own",
      "events, including the Part 1 deviations disclosed in docs/agent-runs/phase-16/.",
      "", "## Problem register (curated)", "",
      f"{len(problems)} curated entries. The complete verbatim disclosures are in",
      f"e3-risks-verbatim.md: {risk_blocks} RISKS blocks, {gate_sections} gate-note "
      f"sections and {status_sections} STATUS.md sections.",
      f"Every reviewer finding ({len(findings)} rows) is in e3-ledger-resolved.csv.", "",
      table(["id", "phase", "category", "disposition", "problem", "citation"],
            [[r[k] for k in ["id", "phase", "category", "disposition", "description",
                             "citation"]] for r in problems]),
      "## Carried items parsed from the records", "",
      "Phase 11 inputs (C = MUST, K = CARRY, dispositions as of the Phase 11 input list)",
      "and the Phase 14 items carried to Phase 15. Their current state is not re-checked.",
      "", table(["id", "list", "item", "citation"], carried),
      "## Reports without a RISKS block", "",
      f"{len(no_risks)} of {len(reports)} report files:", "",
      "\n".join(f"- {n}" for n in no_risks), ""]
write_text("e3-tables.md", "\n".join(md))
write_text("e3-risks-verbatim.md", extract_text)

write_json("e3-metrics.json", {
    "first_pass": {i["phase"] + ":" + i["agent"]: {
        k: i[k] for k in ["rateable", "findings", "crit_major", "strict", "no_rework",
                          "no_serious"]} for i in items},
    "first_pass_totals": {k: [sum(i[k] for i in rateable), len(rateable)]
                          for k in ["strict", "no_rework", "no_serious"]},
    "blocked_on_events": len(blocked), "report_status_values": dict(status_counts),
    "guard_blocks_recorded": guard_total, "guard_blocks_by_category": dict(guard_by_cat),
    "findings_rows": len(findings), "findings_unique": len(unique),
    "findings_unique_by_severity": dict(collections.Counter(f["severity"] for f in unique)),
    "reconciliation_mismatches": mismatch,
    "repair_rounds_total": rounds_total, "repair_rounds_beyond_limit": beyond_total,
    "interventions_rows": len(interventions), "prevented_rows": len(prevented),
    "problem_register_rows": len(problems), "carried_items_parsed": len(carried),
    "risk_blocks": risk_blocks, "clean_checkout": clean, "pipeline_runs": pipeline,
    "approved_plan_lines": len(approved), "applies": applies,
    "file_counts": file_counts,
    "pending": [PENDING_COUNTS, PENDING_PLOTS]})

resolved = HERE / "results" / "e3-ledger-resolved.csv"
with open(resolved, "w", newline="", encoding="utf-8") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["ledger", "key", "phase", "category", "who", "count", "citation"])
    spec = [("findings", findings, lambda r: (r["review"] + ":" + r["id"],
             r["severity"] + "/" + r["relation"], r["owner"], 1)),
            ("work_items", items, lambda r: (r["phase"] + ":" + r["agent"],
             f"strict={r['strict']}", r["agent"], 1)),
            ("blocked", blocked, lambda r: (r["file"], r["cause_class"], r["agent"], 1)),
            ("guard_events", guards, lambda r: (r["id"], r["category"], r["agent"],
             r["count"])),
            ("ownership_events", ownership, lambda r: (r["id"], r["category"], "", 1)),
            ("prevented", prevented, lambda r: (r["id"], r["class"], r["mechanism"], 1)),
            ("repair_rounds", rounds, lambda r: (r["phase"], "rounds", "", r["rounds"])),
            ("interventions", interventions, lambda r: (r["id"], r["type"], "human", 1)),
            ("problems", problems, lambda r: (r["id"], r["category"], "", 1))]
    for ledger, rows, fields in spec:
        for r in rows:
            key, category, who, count = fields(r)
            out.writerow([ledger, key, r["phase"], category, who, count, r["citation"]])

write_json("e3-citations.json", {
    "freeze_list": str((ROOT / "docs/agent-runs/phase-16/frozen-raw.sha256")
                       .relative_to(ROOT)),
    "files_read": {n: cited[n] for n in sorted(cited)},
    "not_frozen": {n: cited[n] for n in sorted(cited) if not cited[n]["frozen"]}})

print(f"OK: {len(cited)} files read "
      f"({sum(not v['frozen'] for v in cited.values())} not frozen), "
      f"{len(findings)} finding rows, {len(unique)} unique, "
      f"{len(blocked)} BLOCKED-ON, {guard_total} blocks, "
      f"{len(interventions)} interventions, {len(problems)} problems, "
      f"{risk_blocks} RISKS blocks")
print("first pass strict/no_rework/no_serious:",
      [sum(i[k] for i in rateable) for k in ["strict", "no_rework", "no_serious"]],
      "of", len(rateable))
print("reconciliation mismatches:", mismatch)
