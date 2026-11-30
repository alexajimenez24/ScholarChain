# Phase 16 versions

Harness: Claude Code only. Observed by the orchestrator on 2026-11-30 (Part 2).

| Item | Value | How known |
|---|---|---|
| Claude Code | 2.1.332 | `claude --version` |
| Python | 3.12.3 | `python3 --version` |
| git | 2.43.0 | `git --version` |
| Orchestrator, Part 2 | `claude-sonnet-5-5` | session model; below the high tier |
| test-engineer, Part 2 | `claude-opus-5-5` | report header |
| experiment-engineer, Part 2 | `claude-sonnet-5-5` | report headers |
| documentation-engineer (docs, repair) | `claude-sonnet-5-5` | report headers |
| documentation-engineer (STATUS edits) | `claude-haiku-5-5` | hand-back headers |
| code-reviewer (review, re-check) | `claude-sonnet-5-5` | report headers |

Applied reasoning effort was not visible to the agents that reported on it.
The first test-engineer run was requested on `sonnet`, stopped, and left no report.
Part 1 models: `run-log.md`. sbt, JDK and Scala versions were not read: Part 2 ran no
sbt. No cloud tool was used.
