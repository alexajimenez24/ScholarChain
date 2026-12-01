"""Build or check the ScholarChain release manifest (Phase 17 task T9).

Called by scripts/release-manifest.sh, never directly by a person:
  python3 -I scripts/lib/release_manifest.py build ROOT OUT HEAD DIRTY [RELEASE_COMMIT]
  python3 -I scripts/lib/release_manifest.py check ROOT OUT

Reads only files inside the repository (phase evidence, configuration, prompts,
the dataset manifest, the test-count table). No network, no AWS, no clock: the same
inputs give the same bytes. Anything the evidence does not record is written as
"not recorded". The manifest never hashes itself.
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

NOT_RECORDED = "not recorded"
PLACEHOLDER = "<RELEASE-COMMIT-SHA: filled in by the human after the release commit>"
SCHEMA = "scholarchain-release-manifest-v1"

# Release artifacts: every file the manifest checksums, in this order. Required files
# make build and --check fail when they are missing.
RELEASE_ARTIFACTS = [
    # Top level and the agent system
    "README.md",
    "LICENSE",
    "AGENTS.md",
    "CLAUDE.md",
    "docs/agents.md",
    ".agents/models.json",
    ".mcp.json",
    "toolchain/LEDGER.md",
    # Documentation deliverables (docs/deliverables.md)
    "docs/deliverables.md",
    "docs/architecture.md",
    "docs/data-lineage.md",
    "docs/threat-model.md",
    "docs/service-limits.md",
    "docs/runbook.md",
    "docs/demo-script.md",
    "docs/api.md",
    "docs/evaluation.md",
    "docs/entity-resolution.md",
    "docs/hadoop-jobs.md",
    "docs/spark-jobs.md",
    "docs/storage.md",
    "docs/embeddings.md",
    "docs/runtime-workflow.md",
    "docs/incidents/INC-001.md",
    "reports/final-report.md",
    # Module notes
    "modules/core/MODULE.md",
    "modules/hadoop/MODULE.md",
    "modules/entity-resolution/MODULE.md",
    "modules/spark/MODULE.md",
    "modules/storage/MODULE.md",
    "modules/rag/MODULE.md",
    "modules/services/MODULE.md",
    # Prompts, prompt schemas, entity-resolution prompt and policy, runtime config
    "prompts/runtime/answer-synthesis-v1.md",
    "prompts/runtime/answer-synthesis-v2.md",
    "prompts/schemas/answer-synthesis-v1.json",
    "prompts/schemas/answer-synthesis-v2.json",
    "prompts/schemas/query-plan-v1.json",
    "prompts/schemas/semantic-context-v1.json",
    "modules/entity-resolution/src/main/resources/scholarchain/er/prompts/er-adjudication-v1.md",
    "modules/entity-resolution/src/main/resources/scholarchain/er/er-policy-v1.json",
    "modules/core/src/main/resources/scholarchain/config/scholarchain-v1.yaml",
    # Dataset manifest
    "datasets/dataset-manifest.yaml",
    # Build
    "build.sbt",
    "project/build.properties",
    "project/plugins.sbt",
    "project/Versions.scala",
    ".scalafmt.conf",
    "docker/services/Dockerfile",
    # Terraform lock files, environment configuration and infrastructure notes
    "infra/README.md",
    "infra/stacks/foundation/.terraform.lock.hcl",
    "infra/stacks/data/.terraform.lock.hcl",
    "infra/stacks/compute/.terraform.lock.hcl",
    "infra/stacks/app/.terraform.lock.hcl",
    "infra/stacks/observability/.terraform.lock.hcl",
    "infra/environments/dev/foundation.json",
    "infra/environments/dev/data.json",
    "infra/environments/dev/compute.json",
    "infra/environments/dev/app.json",
    "infra/environments/dev/observability.json",
    # Operational scripts (scripts/README in the deliverable index)
    "scripts/check.sh",
    "scripts/package.sh",
    "scripts/plan.sh",
    "scripts/deploy.sh",
    "scripts/rollback.sh",
    "scripts/smoke-test.sh",
    "scripts/run-bounded-pipeline.sh",
    "scripts/run-experiment.sh",
    "scripts/archive-evidence.sh",
    "scripts/cleanup.sh",
    "scripts/release-manifest.sh",
    "scripts/lib/release_manifest.py",
    # Phase 17 test evidence the counts come from
    "docs/agent-runs/phase-17/test-report.md",
    "docs/agent-runs/phase-17/replay/t8/test-counts.tsv",
]

# Further hashed groups, listed from git (tracked plus new files that are not ignored),
# minus files already in RELEASE_ARTIFACTS. Only read and hashed, never printed.
# Terraform: never state, plans, provider caches or *.tfvars.
HASHED_GROUPS = [
    ("safety_floor", [".claude/settings.json", ".claude/hooks", ".agents/roles"]),
    ("terraform_sources", ["infra"]),
]
EXCLUDED = re.compile(r"(^|/)\.terraform/|\.tfstate(\.|$)|\.tfplan$|\.tfvars(\.json)?$")

EVIDENCE_PHASES = ["phase-14", "phase-15"]
ACCOUNT_LABEL = {
    "phase-14": "temp (first account; label from docs/agent-runs/phase-15/human-gate.md)",
    "phase-15": "sc2 (second account; label from docs/agent-runs/phase-15/human-gate.md)",
}
HEX64 = r"[0-9a-f]{64}"
HEX40 = r"[0-9a-f]{40}"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def text(root, rel):
    return (root / rel).read_text(encoding="utf-8", errors="replace")


def first(pattern, s, group=1, default=NOT_RECORDED):
    m = re.search(pattern, s, re.MULTILINE)
    return m.group(group) if m else default


def evidence_files(root, phase, prefix):
    d = root / "docs/agent-runs" / phase
    return sorted(d.glob(prefix + "*.txt"), key=lambda p: p.name)


def rel(root, p):
    return p.relative_to(root).as_posix()


def plans_section(root):
    plans = []
    for phase in EVIDENCE_PHASES:
        for p in evidence_files(root, phase, "plan-"):
            s = p.read_text(encoding="utf-8", errors="replace")
            sha = first(r"==> PLAN-SHA256 (" + HEX64 + r")", s)
            if sha == NOT_RECORDED:
                continue
            plan_file = first(r"==> PLAN-FILE \S*/plans/([^/\s]+)/([^/\s]+)\.tfplan", s, 0)
            m = re.search(r"/plans/([^/\s]+)/([^/\s]+)\.tfplan", plan_file)
            plans.append({
                "sha256": sha,
                "stack": m.group(2) if m else NOT_RECORDED,
                "environment": m.group(1) if m else NOT_RECORDED,
                "plan_revision": first(r"==> PLAN-REVISION (" + HEX40 + r")", s),
                "summary": first(r"^(Plan: .*)$", s),
                "evidence": rel(root, p),
                "phase": phase,
            })
    deploys = []
    for phase in EVIDENCE_PHASES:
        for p in evidence_files(root, phase, "deploy-"):
            s = p.read_text(encoding="utf-8", errors="replace")
            sha = first(r"applying exactly (" + HEX64 + r")", s)
            if sha == NOT_RECORDED:
                continue
            deploys.append({
                "sha256": sha,
                "apply_complete": first(r"^(Apply complete!.*)$", s, default=None),
                "deployed": first(r"deployed (\S+ at " + HEX40 + r")", s, default=None),
                "failed_steps": sorted(set(re.findall(r"FAILED step=([A-Za-z0-9_-]+)", s))),
                "evidence": rel(root, p),
                "phase": phase,
            })

    approved = []
    for phase in EVIDENCE_PHASES:
        gate = "docs/agent-runs/%s/human-gate.md" % phase
        for sha in re.findall(r"^APPROVED-PLAN-SHA256: (" + HEX64 + r")\s*$", text(root, gate), re.MULTILINE):
            hit = next((a for a in approved if a["sha256"] == sha), None)
            if hit is None:
                hit = {"sha256": sha, "approved_in": [], "approval_lines": 0}
                approved.append(hit)
            if gate not in hit["approved_in"]:
                hit["approved_in"].append(gate)
            hit["approval_lines"] += 1

    for a in approved:
        ps = [p for p in plans if p["sha256"] == a["sha256"]]
        ds = [d for d in deploys if d["sha256"] == a["sha256"]]
        a["stack"] = ps[0]["stack"] if ps else NOT_RECORDED
        a["environment"] = ps[0]["environment"] if ps else NOT_RECORDED
        a["account"] = ACCOUNT_LABEL.get(ps[0]["phase"], NOT_RECORDED) if ps else NOT_RECORDED
        a["plan_revision"] = ps[0]["plan_revision"] if ps else NOT_RECORDED
        a["plan_summary"] = ps[0]["summary"] if ps else NOT_RECORDED
        a["plan_evidence"] = [p["evidence"] for p in ps] or NOT_RECORDED
        applied = [d for d in ds if d["apply_complete"]]
        a["applied"] = bool(applied)
        a["apply_result"] = applied[0]["apply_complete"] if applied else "no completed apply recorded"
        a["deployed_at"] = applied[0]["deployed"] or NOT_RECORDED if applied else NOT_RECORDED
        a["post_apply_failed_steps"] = applied[0]["failed_steps"] if applied else []
        a["deploy_evidence"] = [d["evidence"] for d in ds] or NOT_RECORDED

    approved_shas = {a["sha256"] for a in approved}
    unapproved_applies = sorted({d["evidence"] for d in deploys if d["sha256"] not in approved_shas})
    unapproved_plans = [
        {"sha256": p["sha256"], "stack": p["stack"], "evidence": p["evidence"]}
        for p in plans if p["sha256"] not in approved_shas
    ]
    return {
        "source": "APPROVED-PLAN-SHA256 lines of docs/agent-runs/phase-14/human-gate.md and "
                  "docs/agent-runs/phase-15/human-gate.md, deduplicated in first-seen order; "
                  "stack, environment and plan revision only where a plan-*.txt records the same "
                  "PLAN-SHA256; applied only where a deploy-*.txt applies exactly that SHA-256 and "
                  "prints Apply complete",
        "approved_plans": approved,
        "approved_count_distinct": len(approved),
        "recorded_plans_not_approved": unapproved_plans,
        "applies_of_unapproved_plans": unapproved_applies,
        "new_plan_in_phase_17": "none: no terraform plan or apply was run in Phase 17",
        "final_cloud_state": {
            "state": "removed",
            "detail": "both accounts torn down with scripts/cleanup.sh run by the human: temp from a "
                      "git worktree at the Phase 14 commit, sc2 in Phase 15",
            "evidence": [
                "docs/agent-runs/phase-15/human-gate.md",
                "docs/agent-runs/phase-15/temp-cleanup-list.txt",
                "docs/agent-runs/phase-15/sc2-cleanup-list.txt",
                "docs/agent-runs/phase-15/sc2-cleanup-checks.txt",
            ],
        },
    }


def images_section(root):
    records = []
    for phase in EVIDENCE_PHASES:
        for p in evidence_files(root, phase, "deploy-app"):
            s = p.read_text(encoding="utf-8", errors="replace")
            digests = re.findall(r"OK: ([a-z][a-z-]+) digest (sha256:" + HEX64 + r")", s)
            if not digests:
                continue
            tags = dict(re.findall(r"OK: pushed ([a-z][a-z-]+):(" + HEX40 + r")", s))
            services = [
                {"service": svc, "digest": dg, "tag": tags.get(svc, NOT_RECORDED)}
                for svc, dg in sorted(set(digests))
            ]
            records.append({
                "environment": first(r"human gate \S+: commit=\S+ env=(\S+)", s),
                "account": ACCOUNT_LABEL.get(phase, NOT_RECORDED),
                "apply_result": first(r"^(Apply complete!.*)$", s, default="no completed apply recorded"),
                "failed_steps": sorted(set(re.findall(r"FAILED step=([A-Za-z0-9_-]+)", s))),
                "services": services,
                "evidence": rel(root, p),
            })
    replay = "docs/agent-runs/phase-17/replay/d1/21-sbt-dockerLocal.txt"
    exit_status = first(r"^EXIT STATUS: (\d+)", text(root, replay)) if (root / replay).is_file() else NOT_RECORDED
    dockerfile = text(root, "docker/services/Dockerfile")
    return {
        "recorded_pushes": records,
        "health": "none of these images ever became a healthy service: the Phase 14 app deploys "
                  "failed (deploy-app.txt, deploy-app-4.txt at apply; deploy-app-5.txt applied but "
                  "the ECS services did not become stable), and the Phase 15 app stack was not "
                  "deployed (docs/agent-runs/phase-14/human-gate.md, "
                  "docs/agent-runs/phase-15/human-gate.md)",
        "final_tree_images": "not built: sbt dockerLocal exited %s on the Phase 17 replay (%s); "
                             "no digest exists for the release tree" % (exit_status, replay),
        "base_image": first(r"^FROM (\S+@sha256:" + HEX64 + r")", dockerfile),
        "base_image_source": "docker/services/Dockerfile",
    }


def runs_section(root):
    starts = {}
    for phase in EVIDENCE_PHASES:
        for p in evidence_files(root, phase, "pipeline-start"):
            s = p.read_text(encoding="utf-8", errors="replace")
            rid = first(r"(run-\d{8}t\d{6}z-[0-9a-f]+)", s)
            if rid != NOT_RECORDED:
                starts.setdefault(rid, {"snapshot": first(r"snapshot=(\S+)", s), "evidence": rel(root, p)})
    runs = []
    for phase in EVIDENCE_PHASES:
        for p in evidence_files(root, phase, "pipeline-finish"):
            s = p.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"PIPELINE-FINISHED env=(\S+) run=(\S+) status=(\S+)", s)
            if not m:
                continue
            env, rid, status = m.groups()
            hit = next((r for r in runs if r["run_id"] == rid), None)
            if hit:
                hit["finish_evidence"].append(rel(root, p))
                continue
            st = starts.get(rid, {})
            runs.append({
                "run_id": rid,
                "phase": phase,
                "environment": env,
                "account": ACCOUNT_LABEL.get(phase, NOT_RECORDED),
                "snapshot": st.get("snapshot", NOT_RECORDED),
                "status": status,
                "start_evidence": st.get("evidence", NOT_RECORDED),
                "finish_evidence": [rel(root, p)],
            })
    notes = {
        "run-20261127t213754z-8e62b2a": "no pipeline-start file records it; the Phase 14 gate notes list "
                                        "it under the 25k snapshot heading: Hadoop, entity resolution "
                                        "and Spark completed, neptune-load failed on Java 8 "
                                        "(docs/agent-runs/phase-14/human-gate.md)",
        "run-20261127t214149z-8e62b2a": "duplicate start; cluster start failed on the EC2 vCPU quota "
                                        "(docs/agent-runs/phase-14/human-gate.md)",
        "run-20261128t052312z-6493ab9": "neptune-load: HttpConnectTimeoutException "
                                        "(docs/agent-runs/phase-14/human-gate.md)",
        "run-20261128t173716z-48e171a": "neptune-load: HTTP 503 Dependency Timeout, Neptune security "
                                        "group had no egress (docs/agent-runs/phase-14/human-gate.md)",
        "run-20261128t195548z-bc4d671": "25k: neptune-load completed (LOAD_COMPLETED); the execution "
                                        "failed before load-dynamo, so the DynamoDB metrics were not "
                                        "loaded (docs/agent-runs/phase-14/human-gate.md)",
        "run-20261129t161529z-383004d": "100k (experiment B): Hadoop, entity resolution and Spark "
                                        "completed; neptune-load ran out of memory; the 4 h cap ended "
                                        "the run (docs/agent-runs/phase-15/human-gate.md, "
                                        "docs/incidents/INC-001.md)",
    }
    for r in runs:
        if r["run_id"] in notes:
            r["note"] = notes[r["run_id"]]

    local = []
    seen = set()
    stages = [
        ("hadoop", "17-local-run-hadoop.txt"),
        ("entity-resolution", "18-local-run-er.txt"),
        ("spark", "19-local-run-spark.txt"),
    ]
    for stage, name in stages:
        relp = "docs/agent-runs/phase-17/replay/d1/" + name
        if not (root / relp).is_file():
            local.append({"stage": stage, "run_id": NOT_RECORDED, "evidence": relp})
            continue
        s = text(root, relp)
        ids = list(dict.fromkeys(re.findall(r"run-[0-9a-f]{16}", s)))
        new = [i for i in ids if i not in seen]
        seen.update(ids)
        entry = {
            "stage": stage,
            "run_id": new[0] if new else NOT_RECORDED,
            "input": "datasets/samples/real/ (committed sample)",
            "exit_status": first(r"^EXIT STATUS: (\d+)", s),
            "evidence": relp,
        }
        if stage == "entity-resolution":
            entry["note"] = "sbt run succeeded; exit 2 comes from an added ls proving the scratch " \
                            "folder was removed (docs/agent-runs/phase-17/replay/d1/README.md)"
        local.append(entry)
    return {"cloud_runs": runs, "phase_17_local_sample_runs": local}


def datasets_section(root, runs):
    snaps = list(dict.fromkeys(r["snapshot"] for r in runs["cloud_runs"] if r["snapshot"] != NOT_RECORDED))
    scale = {
        "2026-11-24-25k": "25k DBLP-record subset of 2026-11-24 (datasets/dataset-manifest.yaml, derived_subset_25k)",
        "2026-11-24": "100k DBLP-record snapshot (docs/agent-runs/phase-15/human-gate.md, experiment B)",
    }
    return {
        "cloud_run_snapshots": [{"snapshot_id": s, "description": scale.get(s, NOT_RECORDED)} for s in snaps],
        "committed_sample": "datasets/samples/real/ (Phase 17 local sample runs)",
        "manifest": "datasets/dataset-manifest.yaml",
        "manifest_sha256": sha256(root / "datasets/dataset-manifest.yaml"),
    }


def prompts_section(root):
    out = []
    files = [a for a in RELEASE_ARTIFACTS if a.startswith("prompts/") or "/er/prompts/" in a]
    for f in files:
        s = text(root, f)
        declared = first(r"^prompt-version: (\S+)", s, default=None)
        if declared is None:
            declared = first(r"\"schemaVersion\": \{ \"const\": \"([^\"]+)\"", s, default=None)
        if declared is None:
            declared = first(r"\(prompt ([a-z0-9-]+)\)", s, default=None)
        out.append({
            "file": f,
            "version": declared or Path(f).stem,
            "sha256": sha256(root / f),
        })
    pol = "modules/entity-resolution/src/main/resources/scholarchain/er/er-policy-v1.json"
    return {
        "prompts": out,
        "er_policy_version": first(r"\"policyVersion\": \"([^\"]+)\"", text(root, pol)),
        "er_policy_file": pol,
    }


def models_section(root):
    app = json.loads(text(root, "infra/environments/dev/app.json"))
    data = json.loads(text(root, "infra/environments/dev/data.json"))
    cfg = text(root, "modules/core/src/main/resources/scholarchain/config/scholarchain-v1.yaml")
    return {
        "synthesis_model_id": app.get("synthesis_model_id", NOT_RECORDED),
        "llm_enabled_dev": app.get("llm_enabled", NOT_RECORDED),
        "embedding_model_id": data.get("embedding_model_id", NOT_RECORDED),
        "verification_model_default": first(r"VERIFICATION_MODEL_ID:-([^}\"]+)\}", cfg),
        "entity_resolution_adjudicator": "uses models.synthesisModel (core config)",
        "sources": [
            "infra/environments/dev/app.json",
            "infra/environments/dev/data.json",
            "modules/core/src/main/resources/scholarchain/config/scholarchain-v1.yaml",
        ],
        "runtime_use": "configured only: the deployed system made no LLM or embedding call "
                       "(Bedrock NOT_AUTHORIZED in the first account; in the second account the "
                       "app stack was not deployed and run B timed out before the embedding "
                       "enqueue; docs/agent-runs/phase-15/human-gate.md)",
    }


def tests_section(root):
    src = "docs/agent-runs/phase-17/replay/t8/test-counts.tsv"
    lines = [l for l in text(root, src).splitlines() if l.strip()]
    header = lines[0].split("\t")
    rows = []
    totals = {k: 0 for k in header[1:]}
    for l in lines[1:]:
        cells = l.split("\t")
        row = {"project": cells[0]}
        for k, v in zip(header[1:], cells[1:]):
            row[k] = int(v)
            totals[k] += int(v)
        rows.append(row)
    return {
        "source": src,
        "source_sha256": sha256(root / src),
        "run": "sbt clean check in a fresh copy, Phase 17 task T8 (docs/agent-runs/phase-17/test-report.md)",
        "per_project": rows,
        "totals": totals,
    }


def terraform_providers(root):
    out = []
    for f in RELEASE_ARTIFACTS:
        if f.endswith(".terraform.lock.hcl"):
            s = text(root, f)
            for name, ver in re.findall(r"provider \"([^\"]+)\" \{\s*\n\s*version\s*=\s*\"([^\"]+)\"", s):
                out.append({"lock_file": f, "provider": name, "version": ver})
    return out


def job_jars_section(root):
    """Job and service JAR SHA-256 values only as recorded by package.sh in saved evidence."""
    recorded = []
    for phase in EVIDENCE_PHASES:
        for p in evidence_files(root, phase, "pipeline-start"):
            s = p.read_text(encoding="utf-8", errors="replace")
            run_id = first(r"(run-\d{8}t\d{6}z-[0-9a-f]+)", s)
            jars = re.findall(r"^==> PACKAGE jar (\S+) sha256=(" + HEX64 + r") (\S+)$", s, re.MULTILINE)
            if jars:
                recorded.append({
                    "run_id": run_id,
                    "jars": [{"name": n, "sha256": h, "path": jp} for n, h, jp in jars],
                    "evidence": rel(root, p),
                })
    return {
        "recorded_in_cloud_run_evidence": recorded,
        "release_tree": "not recorded: the Phase 17 sbt packageJobs replay "
                        "(docs/agent-runs/phase-17/replay/d1/20-sbt-packageJobs.txt) recorded JAR "
                        "names and sizes only, no SHA-256, and no JAR is hashed outside saved "
                        "evidence; the release commit pins the sources, not the JAR bytes",
    }


def git_files(root, paths):
    r = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--"] + paths,
        capture_output=True, timeout=60, check=True,
    )
    return sorted({f for f in r.stdout.decode("utf-8").split("\0") if f})


def artifacts(root, out_rel):
    if out_rel in RELEASE_ARTIFACTS:
        raise SystemExit("release manifest lists itself: " + out_rel)
    lists = [("release_artifacts", list(RELEASE_ARTIFACTS))]
    taken = set(RELEASE_ARTIFACTS) | {out_rel}
    for name, paths in HASHED_GROUPS:
        files = [f for f in git_files(root, paths) if f not in taken and not EXCLUDED.search(f)]
        taken.update(files)
        lists.append((name, files))
    missing = [f for _, fs in lists for f in fs if not (root / f).is_file()]
    groups = {name: [{"path": f, "sha256": sha256(root / f)} for f in fs if f not in missing]
              for name, fs in lists}
    return missing, groups


def all_files(groups):
    return [f for name in groups for f in groups[name]]


def make_manifest(root, out_rel, head, dirty, release_commit):
    missing, groups = artifacts(root, out_rel)
    if missing:
        return missing, None
    runs = runs_section(root)
    arts = all_files(groups)
    manifest = {
        "schema": SCHEMA,
        "release_commit": {
            "sha": release_commit or PLACEHOLDER,
            "note": "the manifest is part of the release commit, so it cannot name that commit "
                    "itself; the human fills it in after the release commit (scripts/release-manifest.sh "
                    "--release-commit SHA)",
        },
        "generated_from": {"head": head, "working_tree_dirty": dirty == "true"},
        "image_digests": images_section(root),
        "job_jars": job_jars_section(root),
        "terraform": plans_section(root),
        "terraform_providers": terraform_providers(root),
        "datasets": datasets_section(root, runs),
        "runs": runs,
        "prompts": prompts_section(root),
        "models": models_section(root),
        "tests": tests_section(root),
        "artifacts": {
            "note": "SHA-256 of every release artifact listed in scripts/lib/release_manifest.py "
                    "(RELEASE_ARTIFACTS), plus the safety floor (.claude/settings.json, "
                    ".claude/hooks, .agents/roles) and the Terraform sources under infra/ (git "
                    "tracked or new unignored files; never state, plans, .terraform or *.tfvars); "
                    "the manifest file itself is excluded",
            "manifest_path": out_rel,
            "count": len(arts),
            "group_counts": {name: len(groups[name]) for name in groups},
            "files": arts,
            "groups": {name: [f["path"] for f in groups[name]] for name in groups},
        },
    }
    return [], manifest


def render(manifest):
    return json.dumps(manifest, indent=2, ensure_ascii=True) + "\n"


def build(root, out, head, dirty, release_commit):
    out_rel = out.relative_to(root).as_posix()
    if not release_commit and out.is_file():
        try:
            prev = json.loads(out.read_text(encoding="utf-8")).get("release_commit", {}).get("sha", "")
        except ValueError:
            prev = ""
        if re.fullmatch(HEX40, prev or ""):
            release_commit = prev
    missing, manifest = make_manifest(root, out_rel, head, dirty, release_commit)
    if missing:
        print("==> [release-manifest] FAILED: required release artifacts missing: " + ", ".join(missing), file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(manifest), encoding="utf-8")
    print("==> [release-manifest] OK: wrote %s (%d artifacts %s, %d approved plan SHA-256 values, %d cloud runs)"
          % (out_rel, manifest["artifacts"]["count"], json.dumps(manifest["artifacts"]["group_counts"]),
             manifest["terraform"]["approved_count_distinct"], len(manifest["runs"]["cloud_runs"])))
    return 0


def check(root, out):
    try:
        out_rel = out.relative_to(root).as_posix()
    except ValueError:
        out_rel = None
    if not out.is_file():
        print("==> [release-manifest] FAILED: manifest missing: %s" % out, file=sys.stderr)
        return 1
    try:
        m = json.loads(out.read_text(encoding="utf-8"))
    except ValueError as e:
        print("==> [release-manifest] FAILED: manifest is not valid JSON: %s" % e, file=sys.stderr)
        return 1
    if out_rel is None:  # a copy outside the repository (negative tests): use its recorded path
        out_rel = m.get("artifacts", {}).get("manifest_path", "")
    listed = {f.get("path"): f.get("sha256") for f in m.get("artifacts", {}).get("files", [])}
    problems = []
    # 1. Every hashed file: present, listed, same SHA-256.
    missing, groups = artifacts(root, out_rel)
    expected = {f["path"]: f["sha256"] for f in all_files(groups)}
    for a in missing:
        problems.append("missing required file: " + a)
    for a, h in expected.items():
        if a not in listed:
            problems.append("not in manifest (regenerate): " + a)
        elif listed[a] != h:
            problems.append("checksum differs: " + a)
    for a in listed:
        if a not in expected and a not in missing:
            problems.append("listed in manifest but no longer hashed: %s" % a)
        if a == out_rel:
            problems.append("manifest hashes itself")
    # 2. The test-count source.
    src = "docs/agent-runs/phase-17/replay/t8/test-counts.tsv"
    if not (root / src).is_file():
        problems.append("missing test-count source: " + src)
    elif m.get("tests", {}).get("source_sha256") != sha256(root / src):
        problems.append("tests.source_sha256 differs from " + src)
    # 3. Full deterministic comparison: regenerate every section in memory. Only the
    # human-filled release commit and the generated_from fields are taken from the file.
    sha = m.get("release_commit", {}).get("sha", "")
    filled = sha if re.fullmatch(HEX40, sha or "") else ""
    gen = m.get("generated_from", {})
    if not missing:
        _, fresh = make_manifest(root, out_rel, gen.get("head", ""),
                                 "true" if gen.get("working_tree_dirty") else "false", filled)
        if render(fresh) != render(m):
            keys = sorted(set(fresh) | set(m))
            differ = [k for k in keys if fresh.get(k) != m.get(k)]
            problems.append("manifest content differs from a fresh generation in: %s (regenerate)"
                            % ", ".join(differ or ["formatting"]))
    for p in problems:
        print("==> [release-manifest] FAILED: " + p, file=sys.stderr)
    print("==> [release-manifest] INFO: release_commit = " + (filled or "placeholder (not yet filled)"))
    if problems:
        return 1
    print("==> [release-manifest] OK: %d hashed files and every section match %s" % (len(listed), out_rel))
    return 0


def main(argv):
    if len(argv) >= 3 and argv[0] == "build" and len(argv) in (5, 6):
        root = Path(argv[1]).resolve()
        return build(root, (root / argv[2]).resolve(), argv[3], argv[4], argv[5] if len(argv) == 6 else "")
    if len(argv) == 3 and argv[0] == "check":
        root = Path(argv[1]).resolve()
        return check(root, (root / argv[2]).resolve())
    print("usage: release_manifest.py build ROOT OUT HEAD DIRTY [RELEASE_COMMIT] | check ROOT OUT", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
