# Offline plan test of the Neptune Serverless capacity bound (Phase 15 C-neptune: maximum
# 8 NCU, minimum 1; human decision 2026-11-29, was 16) and of the neptune/max-ncu parameter the observability capacity
# alarm reads. Run: terraform -chdir=infra/stacks/data test (scripts/check.sh, terraform
# gate).
#
# mock_provider: no AWS call, no state; data sources get placeholder values. Every SSM
# input gets the same role ARN, a valid value for every attribute it reaches in a plan.
# The stack-level runs keep enable_neptune = false (the default), because with the cluster
# planned the published port is unknown and the parameter cannot plan under a mock; the
# cluster's own scaling is planned through the module directly.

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
}

run "publishes_max_ncu_8" {
  command = plan

  assert {
    condition     = module.neptune.capacity.min == 1 && module.neptune.capacity.max == 8
    error_message = "The data stack must give Neptune 1 to 8 NCU."
  }

  assert {
    condition     = contains(module.published.names, "/scholarchain/dev/data/neptune/max-ncu")
    error_message = "The data stack must publish neptune/max-ncu for the observability alarm."
  }
}

run "stack_above_8_ncu_rejected" {
  command = plan
  variables { neptune_max_ncu = 8.5 }
  expect_failures = [var.neptune_max_ncu]
}

run "stack_off_half_step_rejected" {
  command = plan
  variables { neptune_max_ncu = 3.2 }
  expect_failures = [var.neptune_max_ncu]
}

run "cluster_scales_1_to_8_ncu" {
  command = plan

  module {
    source = "../../modules/neptune-serverless"
  }

  variables {
    name              = "scholarchain-dev"
    enabled           = true
    persistent        = false
    subnet_ids        = ["subnet-0aaaaaaaaaaaaaaa1", "subnet-0aaaaaaaaaaaaaaa2"]
    security_group_id = "sg-0aaaaaaaaaaaaaaa1"
    graph_bucket_arn  = "arn:aws:s3:::scholarchain-dev-graph-test"
    loader_role_arn   = "arn:aws:iam::111122223333:role/scholarchain-dev-neptune-loader"
  }

  assert {
    condition = (
      aws_neptune_cluster.this[0].serverless_v2_scaling_configuration[0].min_capacity == 1 &&
      aws_neptune_cluster.this[0].serverless_v2_scaling_configuration[0].max_capacity == 8
    )
    error_message = "Neptune Serverless must scale from 1 to 8 NCU by default."
  }
}

run "module_above_8_ncu_rejected" {
  command = plan

  module {
    source = "../../modules/neptune-serverless"
  }

  variables {
    name              = "scholarchain-dev"
    enabled           = true
    persistent        = false
    subnet_ids        = ["subnet-0aaaaaaaaaaaaaaa1"]
    security_group_id = "sg-0aaaaaaaaaaaaaaa1"
    graph_bucket_arn  = "arn:aws:s3:::scholarchain-dev-graph-test"
    loader_role_arn   = "arn:aws:iam::111122223333:role/scholarchain-dev-neptune-loader"
    max_ncu           = 16
  }

  expect_failures = [var.max_ncu]
}
