# Offline plan test of the Neptune capacity alarm (Phase 15 C-neptune): its threshold is
# the data stack's published maximum (neptune/max-ncu, 8), never a local copy that can
# drift. Run: terraform -chdir=infra/stacks/observability test (scripts/check.sh,
# terraform gate).
#
# mock_provider: no AWS call, no state; every SSM input gets an ARN-shaped placeholder,
# and the two Neptune inputs are overridden with the values the data stack publishes.

mock_provider "aws" {
  mock_data "aws_ssm_parameter" {
    defaults = {
      insecure_value = "arn:aws:states:us-east-2:111122223333:stateMachine:scholarchain-dev-test"
    }
  }

  mock_data "aws_caller_identity" {
    defaults = {
      account_id = "111122223333"
    }
  }
}

override_data {
  target = data.aws_ssm_parameter.in["/scholarchain/dev/data/neptune/enabled"]
  values = { insecure_value = "true" }
}

override_data {
  target = data.aws_ssm_parameter.in["/scholarchain/dev/data/neptune/max-ncu"]
  values = { insecure_value = "8" }
}

variables {
  environment = "dev"
  course      = "cs441"
  owner       = "test owner"
  expiration  = "2026-12-31"
  revision    = "0123456789abcdef0123456789abcdef01234567"
}

run "capacity_alarm_at_published_max" {
  command = plan

  assert {
    condition     = aws_cloudwatch_metric_alarm.simple["neptune-at-max-capacity"].threshold == 8
    error_message = "The Neptune capacity alarm must fire at the published maximum, 8 NCU."
  }

  assert {
    condition     = aws_cloudwatch_metric_alarm.simple["neptune-at-max-capacity"].metric_name == "ServerlessDatabaseCapacity"
    error_message = "The Neptune capacity alarm must watch ServerlessDatabaseCapacity."
  }
}
