# Offline test of the per-account budget values (Phase 15 Part 1, T1: account sc2).
# Run: terraform -chdir=infra/stacks/foundation test (scripts/check.sh, terraform gate).
#
# No AWS call: mock_provider answers every data source and create with generated values.
# The first run reads the committed infra/environments/dev/foundation.json and checks that
# the budget it plans is the sc2 one: limit $18, deny action at $14 ACTUAL, every
# threshold an ABSOLUTE_VALUE in USD (not a percentage of the limit). The other runs check
# that the foundation stack refuses an action threshold at or above the limit and a
# limit above the 25 USD project cap.

# Policy documents need a JSON object for the IAM resources' plan-time validation; the
# account is the IAM User Guide's documentation placeholder, not a real account.
mock_provider "aws" {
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
  mock_data "aws_region" {
    defaults = {
      name   = "us-east-2"
      region = "us-east-2"
    }
  }
  mock_data "aws_availability_zones" {
    defaults = {
      names = ["us-east-2a", "us-east-2b", "us-east-2c"]
    }
  }
}

# The stack-level runs below give every budget value but the one under test a valid sc2
# value, so exactly one validation fails.
variables {
  environment                   = "dev"
  course                        = "cs441"
  owner                         = "test-owner"
  expiration                    = "2026-12-31"
  revision                      = "0000000000000000000000000000000000000000"
  budget_alert_email            = "alerts@example.com"
  state_bucket_name             = "scholarchain-test-state"
  budget_actual_thresholds_usd  = [3.5, 7, 10, 14]
  budget_forecast_threshold_usd = 14

  # The committed environment file, read by the first run.
  env = jsondecode(file("../../environments/dev/foundation.json"))
}

run "sc2_budget_from_environment_file" {
  command = plan

  module {
    source = "../../modules/budget-guard"
  }

  variables {
    name                   = "scholarchain-dev"
    budget_name            = "scholarchain-dev-project-cap"
    limit_usd              = var.env.budget_limit_usd
    actual_thresholds_usd  = var.env.budget_actual_thresholds_usd
    forecast_threshold_usd = var.env.budget_forecast_threshold_usd
    action_threshold_usd   = var.env.budget_action_threshold_usd
    alert_email            = "alerts@example.com"
    deployment_role_name   = "scholarchain-dev-deployment"
    deny_policy_name       = "scholarchain-dev-budget-deny-billable"
    action_role_name       = "scholarchain-dev-budget-action"
  }

  assert {
    condition     = aws_budgets_budget.project.limit_amount == "18.00"
    error_message = "The sc2 budget limit must be 18 USD."
  }

  assert {
    condition     = one(aws_budgets_budget_action.deny_at_threshold.action_threshold).action_threshold_type == "ABSOLUTE_VALUE"
    error_message = "The deny action threshold must be an absolute USD value, not a percentage."
  }

  assert {
    condition     = one(aws_budgets_budget_action.deny_at_threshold.action_threshold).action_threshold_value == 14
    error_message = "The deny action must fire at 14 USD actual spend."
  }

  assert {
    condition     = aws_budgets_budget_action.deny_at_threshold.notification_type == "ACTUAL"
    error_message = "The deny action must fire on ACTUAL spend."
  }

  assert {
    condition     = alltrue([for n in aws_budgets_budget.project.notification : n.threshold_type == "ABSOLUTE_VALUE"])
    error_message = "Every budget notification must be an absolute USD value."
  }

  assert {
    condition = (
      sort([for n in aws_budgets_budget.project.notification : format("%s:%.2f", n.notification_type, n.threshold)]) ==
      sort(["ACTUAL:3.50", "ACTUAL:7.00", "ACTUAL:10.00", "ACTUAL:14.00", "FORECASTED:14.00"])
    )
    error_message = "The sc2 alerts must be ACTUAL at 3.5, 7, 10 and 14 USD and FORECASTED at 14 USD."
  }
}

# The whole foundation stack accepts the committed environment file's budget values
# (every stack-level validation passes) and hands them to the module unchanged.
run "stack_accepts_environment_file" {
  command = plan

  variables {
    budget_limit_usd              = var.env.budget_limit_usd
    budget_actual_thresholds_usd  = var.env.budget_actual_thresholds_usd
    budget_forecast_threshold_usd = var.env.budget_forecast_threshold_usd
    budget_action_threshold_usd   = var.env.budget_action_threshold_usd
  }

  assert {
    condition     = module.budget_guard.budget_name == "scholarchain-dev-project-cap" && var.budget_action_threshold_usd == 14 && var.budget_limit_usd == 18
    error_message = "The foundation stack must plan the sc2 budget from the environment file."
  }
}

run "action_at_limit_is_refused" {
  command = plan

  variables {
    budget_limit_usd            = 18
    budget_action_threshold_usd = 18
  }

  expect_failures = [var.budget_action_threshold_usd]
}

run "limit_above_project_cap_is_refused" {
  command = plan

  variables {
    budget_limit_usd            = 26
    budget_action_threshold_usd = 14
  }

  expect_failures = [var.budget_limit_usd]
}
