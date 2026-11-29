# Phase 14 versions

Tool versions below were read with their version commands at close (2026-11-28, local
time). They show the machine at close, not at each earlier step.

## Harness and models

- Harness: claude-code 2.1.332 (`claude --version`).
- Models (`.agents/models.json`): high `opus`, effort high; standard `sonnet`, effort
  medium; low `haiku`, effort high.
- Orchestrator: `claude-sonnet-5-5`, below the high tier the matrix requires (deviation).
- deploy-engineer, infra-engineer, rag-engineer: `opus`, effort high. Reports from
  steps 19a, 20, 21b and 23 name it Opus 5.5; the others say `opus` only.
- domain-engineer, storage-engineer, code-reviewer: `sonnet`
  (`claude-sonnet-5-5` where the report names the ID), effort medium.
- No role was stepped down to `low`.

## Machine tools

| Tool | Version |
|---|---|
| JDK, pinned (`toolchain/env.sh`) | Amazon Corretto 17.0.21.1 |
| JDK, default shell without `env.sh` | OpenJDK 21.0.13.1 |
| sbt (`project/build.properties`; not run at close) | 1.13.1 |
| scalafmt CLI | 3.11.5 |
| Terraform | 1.17.2 |
| AWS CLI | 2.35.21 |
| trivy | 0.76.2 |
| shellcheck | 0.11.0 |
| Docker | client 29.8.0 (server 29.8.0 in step 23) |
| uv | 0.13.9 |
| terraform-mcp-server | 1.4.1 |
| Python 3 | 3.12.3 |

Which JDK each earlier sbt run used was not re-established at close.

## Build, provider and runtime

| Item | Version | Source |
|---|---|---|
| Scala | 3.3.9 | `project/Versions.scala` |
| Hadoop (client, build) | 3.4.1 | same |
| Spark (build) | 4.0.1 | same |
| uPickle | 4.4.3 | same |
| http4s / cats-effect | 0.23.38 / 3.7.1 | same |
| munit | 1.3.6 | same |
| slf4j / logback | 2.0.20 / 1.5.38 | same |
| Terraform provider hashicorp/aws | 6.74.0 | app stack lock file |
| EMR release (configured) | emr-spark-8.0.0 | `infra/` |
| Service base image | `amazoncorretto:17.0.21-al2023-headless`, digest `sha256:dae4ff04ffa0bca0f1daf5761dc30dfaf52156025fdf8cb5ef6f340ae61cee0c` | `docker/services/Dockerfile` |

## MCP

The `github` MCP server failed to connect (HTTP 400, Authorization header badly
formatted) in step 23 and at close. It was not used.
