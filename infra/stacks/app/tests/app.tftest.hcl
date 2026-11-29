# Offline plan test of the app stack's Cognito service client (Phase 14 step 09: the
# apply failed with "Invalid range for token validity").
# Run: terraform -chdir=infra/stacks/app test (scripts/check.sh, terraform gate).
#
# mock_provider: no AWS call; data sources and computed attributes get placeholder
# values. Ranges (provider aws_cognito_user_pool_client 6.74.0 and the
# CreateUserPoolClient API reference, read 2026-11-27): access and ID tokens 5 minutes to
# 1 day, refresh tokens 60 minutes to 10 years.

# Data sources are known at plan time and pass through the provider's validators (ARNs,
# policy JSON), so their mocked values are shaped like the real ones. Every SSM input gets
# the same role ARN, which is a valid value for every attribute it reaches in a plan.
mock_provider "aws" {
  mock_data "aws_ssm_parameter" {
    defaults = {
      insecure_value = "arn:aws:iam::111122223333:role/scholarchain-dev-test"
    }
  }

  mock_data "aws_iam_policy_document" {
    defaults = {
      json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}"
    }
  }

  mock_data "aws_caller_identity" {
    defaults = {
      account_id = "111122223333"
    }
  }

  mock_data "aws_partition" {
    defaults = {
      partition = "aws"
    }
  }
}

variables {
  environment = "dev"
  course      = "cs441"
  owner       = "test owner"
  expiration  = "2026-12-31"
  revision    = "0123456789abcdef0123456789abcdef01234567"
  image_tag   = "0123456789abcdef0123456789abcdef01234567"

  # Phase 15: the committed dev environment file (the values plan.sh passes with -var-file).
  env = jsondecode(file("../../environments/dev/app.json"))
}

run "token_validity_in_range" {
  command = plan

  assert {
    condition = (
      aws_cognito_user_pool_client.service.access_token_validity == 60 &&
      aws_cognito_user_pool_client.service.id_token_validity == 60 &&
      aws_cognito_user_pool_client.service.refresh_token_validity == 30
    )
    error_message = "The service client must set access 60, ID 60 and refresh 30 explicitly."
  }

  assert {
    condition = (
      aws_cognito_user_pool_client.service.token_validity_units[0].access_token == "minutes" &&
      aws_cognito_user_pool_client.service.token_validity_units[0].id_token == "minutes" &&
      aws_cognito_user_pool_client.service.token_validity_units[0].refresh_token == "days"
    )
    error_message = "Token validity units must be minutes, minutes and days."
  }

  # Every validity Cognito checks is set and in range for its unit.
  assert {
    condition = (
      aws_cognito_user_pool_client.service.access_token_validity >= 5 && aws_cognito_user_pool_client.service.access_token_validity <= 1440 &&
      aws_cognito_user_pool_client.service.id_token_validity >= 5 && aws_cognito_user_pool_client.service.id_token_validity <= 1440 &&
      aws_cognito_user_pool_client.service.refresh_token_validity >= 1 && aws_cognito_user_pool_client.service.refresh_token_validity <= 3650
    )
    error_message = "A token validity is outside the Cognito range for its unit."
  }
}

run "access_token_below_range_rejected" {
  command = plan

  variables {
    access_token_minutes = 1
  }

  expect_failures = [var.access_token_minutes]
}

run "refresh_token_above_range_rejected" {
  command = plan

  variables {
    refresh_token_days = 3651
  }

  expect_failures = [var.refresh_token_days]
}

# Phase 15 (LLM and query-service memory): the dev environment file plans LLM_ENABLED=true
# with Haiku 4.5 through the US geographic inference profile, and query-service at 512 CPU
# and 3072 MiB. Grant shape: Bedrock User Guide, "Geographic cross-Region inference"; US
# profile destinations from us-east-2 (model card "Claude Haiku 4.5", Regional
# availability, read 2026-11-29): us-east-1, us-east-2, us-west-2.
run "dev_environment_file_llm_and_query_memory" {
  command = plan

  variables {
    llm_enabled                   = var.env.llm_enabled
    synthesis_model_id            = var.env.synthesis_model_id
    synthesis_destination_regions = var.env.synthesis_destination_regions
    task_size                     = var.env.task_size
  }

  assert {
    condition     = var.llm_enabled && var.synthesis_model_id == "us.anthropic.claude-haiku-4-5-20251001-v1:0" && length(aws_iam_role_policy.synthesis) == 1
    error_message = "dev must plan LLM_ENABLED=true with us.anthropic.claude-haiku-4-5-20251001-v1:0 and create the synthesis grant."
  }

  assert {
    condition = (
      toset(data.aws_iam_policy_document.synthesis[0].statement[0].resources) == toset(["arn:aws:bedrock:us-east-2:111122223333:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0"]) &&
      toset(data.aws_iam_policy_document.synthesis[0].statement[1].resources) == toset([
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0",
        "arn:aws:bedrock:us-east-2::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0",
        "arn:aws:bedrock:us-west-2::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0",
      ]) &&
      tolist(data.aws_iam_policy_document.synthesis[0].statement[1].condition)[0].variable == "bedrock:InferenceProfileArn" &&
      toset(tolist(data.aws_iam_policy_document.synthesis[0].statement[1].condition)[0].values) == toset(["arn:aws:bedrock:us-east-2:111122223333:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0"])
    )
    error_message = "The synthesis grant must name the US profile in us-east-2 and the base model in us-east-1, us-east-2 and us-west-2, only through that profile."
  }

  assert {
    condition = (
      var.task_size["query-service"].cpu == 512 && var.task_size["query-service"].memory == 3072 &&
      var.task_size["graph-service"].memory == 1024 && var.task_size["embedding-worker"].memory == 1024
    )
    error_message = "dev must size query-service at 512 CPU / 3072 MiB and leave the other two services at 1024 MiB."
  }
}

run "llm_off_has_no_synthesis_grant" {
  command = plan

  assert {
    condition     = !var.llm_enabled && length(aws_iam_role_policy.synthesis) == 0
    error_message = "With llm_enabled false there must be no synthesis grant."
  }
}

run "invalid_fargate_size_rejected" {
  command = plan

  variables {
    task_size = {
      query-service    = { cpu = 512, memory = 5120 }
      graph-service    = { cpu = 512, memory = 1024 }
      embedding-worker = { cpu = 512, memory = 1024 }
    }
  }

  expect_failures = [var.task_size]
}
