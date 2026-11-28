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
