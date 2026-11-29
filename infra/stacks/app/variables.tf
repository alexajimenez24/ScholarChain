# Non-secret values come from infra/environments/<env>/app.json (-var-file).
# owner, revision and image_tag are supplied at plan time (TF_VAR_owner; scripts/plan.sh
# passes -var revision=<git HEAD> -var image_tag=<git HEAD>), never written into a file.

variable "region" {
  type    = string
  default = "us-east-2"

  validation {
    condition     = var.region == "us-east-2"
    error_message = "ScholarChain runs only in us-east-2."
  }
}

variable "environment" {
  type = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,7}$", var.environment))
    error_message = "environment: 2 to 8 lowercase letters or digits, starting with a letter."
  }
}

variable "course" {
  type = string
}

variable "owner" {
  type = string

  validation {
    condition     = can(regex("^[A-Za-z0-9 ._:/=+-]{1,128}$", var.owner))
    error_message = "owner must be a plain tag value: letters, digits, space and ._:/=+- only (no email, no placeholder brackets)."
  }
}

variable "expiration" {
  type = string

  validation {
    condition     = can(regex("^20[0-9]{2}-[01][0-9]-[0-3][0-9]$", var.expiration))
    error_message = "expiration must be YYYY-MM-DD."
  }
}

variable "revision" {
  description = "Git commit (40 hex) the plan was made from (scripts/plan.sh)."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-f]{40}$", var.revision))
    error_message = "revision must be a full 40-character git commit SHA."
  }
}

variable "image_tag" {
  description = "Git SHA tag of the three images in ECR (immutable). deploy.sh pushes them before the apply."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-f]{40}$", var.image_tag))
    error_message = "image_tag must be a full 40-character git commit SHA (images are tagged by Git SHA only)."
  }
}

variable "persistent" {
  description = "true turns on Cognito deletion protection. dev: false."
  type        = bool
  default     = false
}

variable "park_services" {
  description = "true sets every service to 0 tasks (minimum 0) after a run; false keeps the bounded minimum."
  type        = bool
  default     = false
}

variable "min_tasks" {
  description = "Minimum tasks per service (addendum: 1)."
  type        = number
  default     = 1
}

variable "max_tasks" {
  description = "Maximum tasks per service (addendum: 3)."
  type        = number
  default     = 3

  validation {
    condition     = var.max_tasks >= 1 && var.max_tasks <= 3
    error_message = "max_tasks must be 1 to 3."
  }
}

variable "task_size" {
  description = "Fargate CPU units and memory MiB per service. Phase 15: dev sets query-service to 512 CPU and 3072 MiB (infra/environments/dev/app.json; 1024 MiB ran out of memory on an emulated 100k load, 3072 is an estimate)."
  type        = map(object({ cpu = number, memory = number }))
  default = {
    query-service    = { cpu = 512, memory = 1024 }
    graph-service    = { cpu = 512, memory = 1024 }
    embedding-worker = { cpu = 512, memory = 1024 }
  }

  # Valid Linux task-level combinations up to 1 vCPU (Amazon ECS Developer Guide, "Fargate
  # task CPU and memory", https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-tasks-services.html,
  # read 2026-11-29): 256 with 512, 1024 or 2048 MiB; 512 with 1 to 4 GB; 1024 with 2 to
  # 8 GB, in whole GB. Larger sizes are refused here on purpose (bounded cost).
  validation {
    condition = alltrue([
      for s in values(var.task_size) :
      contains(lookup({
        "256"  = [512, 1024, 2048]
        "512"  = [1024, 2048, 3072, 4096]
        "1024" = [2048, 3072, 4096, 5120, 6144, 7168, 8192]
      }, tostring(s.cpu), []), s.memory)
    ])
    error_message = "Every task_size must be a valid Fargate combination of at most 1 vCPU: 256 with 512, 1024 or 2048 MiB; 512 with 1024 to 4096 MiB in 1024 steps; 1024 with 2048 to 8192 MiB in 1024 steps."
  }
}

variable "service_port" {
  description = "Container port of the HTTP services (config QUERY_SERVICE_PORT and the others)."
  type        = number
  default     = 8080
}

variable "llm_enabled" {
  description = "Model-written answers (config LLM_ENABLED; query-service builds rag's Bedrock synthesizer with SYNTHESIS_MODEL_ID when true). Turning it on also creates the synthesis grant (main.tf). Phase 15: true in infra/environments/dev/app.json for account sc2, where the human verified Haiku 4.5 through the US profile."
  type        = bool
  default     = false
}

variable "serving_run_manifest_uri" {
  description = "query-service SERVING_RUN_MANIFEST_URI: the Spark run manifest of the pipeline run to serve (s3://<graph bucket>/runs/<label>/spark/run-manifests/run-<hex>.json). Empty until a run exists; supplied at plan time by scripts/plan.sh --serving-manifest, never in a file."
  type        = string
  default     = ""

  validation {
    condition     = var.serving_run_manifest_uri == "" || can(regex("^s3://[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]/runs/run-[0-9]{8}t[0-9]{6}z-[0-9a-f]{7}/spark/([A-Za-z0-9=._-]+/)*run-manifests/run-[0-9a-f]+\\.json$", var.serving_run_manifest_uri))
    error_message = "serving_run_manifest_uri must be empty or s3://<graph bucket>/runs/<run label>/spark/.../run-manifests/run-<hex>.json."
  }
}

variable "synthesis_model_id" {
  description = "Bedrock synthesis model (config SYNTHESIS_MODEL_ID): a US geographic inference-profile ID (us.anthropic.*), because the grant in main.tf is the geo-profile shape. Human decision 2026-11-26: us.anthropic.claude-haiku-4-5-20251001-v1:0."
  type        = string
  default     = ""

  validation {
    condition     = var.synthesis_model_id == "" || can(regex("^us\\.anthropic\\.[a-z0-9.:-]+$", var.synthesis_model_id))
    error_message = "synthesis_model_id must be empty or a US geographic inference-profile ID of an Anthropic model (us.anthropic.<model>); other forms need a different grant."
  }
}

variable "synthesis_destination_regions" {
  description = "Destination Regions of the US geo profile from source us-east-2 (Bedrock model card, Claude Haiku 4.5, read 2026-11-26)."
  type        = list(string)
  default     = ["us-east-1", "us-east-2", "us-west-2"]

  validation {
    condition     = length(var.synthesis_destination_regions) > 0 && alltrue([for r in var.synthesis_destination_regions : can(regex("^us-[a-z]+-[0-9]$", r))])
    error_message = "synthesis_destination_regions must be US Regions."
  }
}

variable "api_throttle_rate" {
  description = "Steady-state requests per second for the whole API (cost and abuse bound)."
  type        = number
  default     = 10
}

variable "api_throttle_burst" {
  type    = number
  default = 20
}

variable "access_token_minutes" {
  description = "Access and ID token validity of the service client, in minutes (Cognito range 5 to 1440)."
  type        = number
  default     = 60

  validation {
    condition     = var.access_token_minutes >= 5 && var.access_token_minutes <= 1440 && floor(var.access_token_minutes) == var.access_token_minutes
    error_message = "access_token_minutes must be a whole number from 5 to 1440 (Cognito: 5 minutes to 1 day)."
  }
}

variable "refresh_token_days" {
  description = "Refresh token validity of the service client, in days (Cognito range 60 minutes to 10 years, Cognito default 30; the client_credentials grant issues none)."
  type        = number
  default     = 30

  validation {
    condition     = var.refresh_token_days >= 1 && var.refresh_token_days <= 3650 && floor(var.refresh_token_days) == var.refresh_token_days
    error_message = "refresh_token_days must be a whole number from 1 to 3650 (Cognito: 60 minutes to 10 years)."
  }
}

variable "log_retention_days" {
  type    = number
  default = 14
}
