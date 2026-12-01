# Phase 17 step 0: factory-engineer report

Saved by the orchestrator.
The report text is the agent's, with one change: its inline full diff is replaced by a
pointer to `output-step-00.diff` (the same working-tree diff, saved with `git diff`).

HARNESS: claude-code
MODEL: opus, effort high (high tier in .agents/models.json; the work order names no override)

## Summary
I set `.agents/roles/code-reviewer.md` back to `tier: high` and re-rendered it. The rendered Claude adapter now has `model: opus` and `effort: high`. The Codex adapter has `gpt-6.2-sol` with `model_reasoning_effort = "high"`. I also rewrote the three texts that would have gone stale (AGENTS.md, docs/agents.md section 4 in two places, and the `_code_reviewer` comment in .agents/models.json). They now state the current rule, keep the history that Phases 12 to 16 ran on standard, and make high code-reviewer's floor. I made no other change. Nothing here is in force until the human ratifies it and restarts the session.

## Full `git diff` (verbatim)
See `output-step-00.diff`.

## Why each file changed (authority-matrix row)
All of these changes carry out text the human already ratified: docs/agents.md section 4, code-reviewer, says "before Phase 17, factory-engineer returns `.agents/roles/code-reviewer.md` to `tier: high` and re-renders". The human's Step 0 work order asks for the same thing.
- **.agents/roles/code-reviewer.md** (list A, factory-engineer): the one change the ratified row asks for, `tier: standard` to `tier: high`. The tools line and the description are unchanged.
- **.claude/agents/code-reviewer.md and .codex/agents/code-reviewer.toml** (list B, written only by render.sh): `.agents/render.sh` wrote both. I edited neither by hand.
- **.agents/models.json** (list A): only the `_code_reviewer` comment changed. Its text "before Phase 17 ... returns" would have gone stale. The tier maps are unchanged.
- **AGENTS.md** (list A): the per-task model rule now says code-reviewer is high, with high as its floor, and keeps the Phases 12 to 16 history.
- **docs/agents.md** (list A), two places in section 4:
  - The tier bullet's "except code-reviewer, whose floor is standard" would have been false once the role is high-tier. It now says the high-tier rule holds code-reviewer at high, and keeps the history.
  - The code-reviewer Tier entry now states the high tier and its floor, plus the history. It keeps the fallback (a work order raises the role to opus) for any session in which the change is not yet in force.

## Audits
- **Fence:** not widened. code-reviewer's tools are still `Read, Grep, Glob, Bash`, with no Write or Edit. I changed no tools field, territory row or MCP grant.
- **Floor:** not weakened. I touched no hooks, deny rules, settings.json, .mcp.json or .codex config. code-reviewer's model floor goes up, from standard to high: it now falls under "a high-tier role never runs below high". No text anywhere lets it run below high.
- **Autonomy:** nothing widened. The change only raises the model tier.
- **Collision, orphan and one-writer checks:** unchanged, because no description and no ownership row changed. The validator confirms one writer for each of 1150 files.
- **MCP:** 4 servers, unchanged and fenced as before (validator output below).
- **Routing:** no description changed, so law 7 does not require the routing suite.

## Check output (verbatim)
- `timeout 5m .agents/render.sh`:
  ```
  wrote .claude/agents/code-reviewer.md
  wrote .codex/agents/code-reviewer.toml
  render OK: 44 generated files
  exit=0
  ```
- `timeout 5m .agents/render.sh --check`:
  ```
  render --check OK: 44 generated files match their sources
  exit=0
  ```
- `timeout 5m .claude/hooks/validate-agent-files.sh`:
  ```
  validate-agent-files OK: 19 roles, 19 Claude agents, 19 Codex agents, 4 MCP servers, 1150 files with one writer
  exit=0
  ```
- Parse checks: `models.json parses`, `code-reviewer.toml parses` (python3 json and tomllib).
- `.agents/routing-suite.sh`: **not run.** It makes live model calls (claude -p on the low tier, per its header), and no routing description changed, so law 7 does not require it.

STATUS: COMPLETE
OWNER: factory-engineer
WORK ORDER: Phase 17 step 0. Restore code-reviewer to the high tier (model and effort), re-render, update the text that would go stale, and stop for ratification.
FILES CREATED: none
FILES MODIFIED:
- /home/ajcreator/scholarchain/.agents/roles/code-reviewer.md
- /home/ajcreator/scholarchain/.agents/models.json
- /home/ajcreator/scholarchain/AGENTS.md
- /home/ajcreator/scholarchain/docs/agents.md
- rendered by render.sh: /home/ajcreator/scholarchain/.claude/agents/code-reviewer.md and /home/ajcreator/scholarchain/.codex/agents/code-reviewer.toml
COMMANDS RUN:
- `timeout 5m .agents/render.sh`
- `timeout 5m .agents/render.sh --check`
- `timeout 5m .claude/hooks/validate-agent-files.sh`
- python3 json and tomllib parse checks
- git status and git diff
- grep and sed reads
TEST RESULTS: no sbt run; none is needed because no source changed.
VALIDATION RESULTS:
- JSON and TOML parse: OK.
- bash -n: not run, because no hook or script changed.
- Executable bits: unchanged.
- Frontmatter and unique names: validator OK (19 roles, 19 Claude agents, 19 Codex agents).
- render --check: OK, 44 files.
- Audits: pass (see above).
- Routing: not run (live model calls; no description changed).
ASSUMPTIONS:
- The models.json comment and the docs/agents.md history line say the change was "ratified". That is true only once the human ratifies this diff.
- I kept the "until in force, raise to opus" fallback because steps before the restart may still spawn code-reviewer.
RISKS:
- Until the human ratifies and restarts the session, a running session still loads the old adapter (sonnet, medium). Any code-reviewer spawn before then needs `model: opus` in its work order, and its effort stays medium.
- Further changes I noticed but did not make:
  - STATUS.md lines 664 and 770 mention the standard-tier change and say "to be ratified separately". These lines are historical and belong to documentation-engineer; that agent may want to record step 0's outcome after ratification.
  - Nothing else needs changing.
- No commit was made, and nothing was written under docs/agent-runs/. The working tree has the 6 modified files above plus the untracked docs/agent-runs/phase-17/, which was already there.
MANUAL ACTION REQUIRED: the human reviews and ratifies this diff, commits it, and restarts the Claude Code session before step 7. A useful check after the restart: spawn code-reviewer and confirm its report header names opus, effort high. Codex trust is not applicable (out of scope).
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: human ratification and session restart. No constitutional change in this report is in force before then.
