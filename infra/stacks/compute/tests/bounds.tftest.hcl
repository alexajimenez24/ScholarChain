# Offline test of the pipeline's time bounds (Phase 15 C-neptune): the Neptune loader
# wait, the neptune-load state timeout, the other step timeouts and the execution timeout
# stay consistent and bounded, and the variable validations reject inconsistent values.
# Run: terraform -chdir=infra/stacks/compute test (scripts/check.sh, terraform gate).
#
# mock_provider: no AWS call, no state; data sources and computed attributes get
# placeholder values (command = apply runs only against the mock). The helper side of the
# chain (spark-submit 6900, CLI wait + 900, load-dynamo 5400) is checked by
# scripts/emr/test-scholarchain-step.sh, check 10.

mock_provider "aws" {
  mock_data "aws_ssm_parameter" {
    defaults = {
      insecure_value = "scholarchain-dev-test"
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

  # The state machine's logging destination is validated as an ARN.
  mock_resource "aws_cloudwatch_log_group" {
    defaults = {
      arn = "arn:aws:logs:us-east-2:111122223333:log-group:/scholarchain/dev/pipeline/states"
    }
  }
}

override_data {
  target = data.aws_ssm_parameter.in["/scholarchain/dev/data/roles/step-functions-arn"]
  values = { insecure_value = "arn:aws:iam::111122223333:role/scholarchain-dev-step-functions" }
}

override_data {
  target = data.aws_ssm_parameter.in["/scholarchain/dev/data/roles/emr-service-arn"]
  values = { insecure_value = "arn:aws:iam::111122223333:role/scholarchain-dev-emr-service" }
}

override_data {
  target = data.aws_ssm_parameter.in["/scholarchain/dev/data/neptune/loader-role-arn"]
  values = { insecure_value = "arn:aws:iam::111122223333:role/scholarchain-dev-neptune-loader" }
}

variables {
  environment = "dev"
  course      = "cs441"
  owner       = "test owner"
  expiration  = "2026-12-31"
  revision    = "0123456789abcdef0123456789abcdef01234567"
}

run "default_bounds_are_consistent" {
  command = apply

  assert {
    condition     = jsondecode(aws_sfn_state_machine.pipeline.definition).TimeoutSeconds == 14400
    error_message = "The execution timeout must be 14400 s (4 h)."
  }

  assert {
    condition     = jsondecode(aws_sfn_state_machine.pipeline.definition).States.NeptuneBulkLoad.TimeoutSeconds == 9000
    error_message = "The neptune-load state timeout must be the loader wait (7200) plus 1800."
  }

  assert {
    condition     = strcontains(jsondecode(aws_sfn_state_machine.pipeline.definition).States.NeptuneBulkLoad.Parameters.Step.HadoopJarStep["Args.$"], "'7200'")
    error_message = "The neptune-load step must pass the loader wait 7200 to the helper."
  }

  assert {
    condition = alltrue([
      for s in ["HadoopIngest", "EntityResolution", "SparkAnalytics", "LoadDynamo", "EnqueueEmbeddings"] :
      jsondecode(aws_sfn_state_machine.pipeline.definition).States[s].TimeoutSeconds == 7200
    ])
    error_message = "Every non-Neptune step state must time out at step_timeout_seconds (7200)."
  }

  assert {
    condition     = jsondecode(aws_sfn_state_machine.pipeline.definition).States.CreateCluster.Parameters.AutoTerminationPolicy.IdleTimeout == 1800
    error_message = "The idle timeout stays 1800 s (the step helper's heartbeat covers long CLI steps)."
  }

  # The execution (the hard outer bound) outlasts CreateCluster plus any ONE stage.
  assert {
    condition = (
      jsondecode(aws_sfn_state_machine.pipeline.definition).TimeoutSeconds >=
      jsondecode(aws_sfn_state_machine.pipeline.definition).States.CreateCluster.TimeoutSeconds +
      max(
        jsondecode(aws_sfn_state_machine.pipeline.definition).States.SparkAnalytics.TimeoutSeconds,
        jsondecode(aws_sfn_state_machine.pipeline.definition).States.NeptuneBulkLoad.TimeoutSeconds
      )
    )
    error_message = "The execution timeout must cover CreateCluster plus the longest single stage."
  }
}

run "wait_above_cost_bound_rejected" {
  command = plan
  variables { neptune_wait_seconds = 7800 }
  expect_failures = [var.neptune_wait_seconds]
}

run "step_below_helper_bounds_rejected" {
  command = plan
  variables { step_timeout_seconds = 5400 }
  expect_failures = [var.step_timeout_seconds]
}

run "execution_shorter_than_its_stages_rejected" {
  command = plan
  variables { pipeline_timeout_seconds = 11000 }
  expect_failures = [var.pipeline_timeout_seconds]
}

run "execution_above_cost_bound_rejected" {
  command = plan
  variables { pipeline_timeout_seconds = 15000 }
  expect_failures = [var.pipeline_timeout_seconds]
}
