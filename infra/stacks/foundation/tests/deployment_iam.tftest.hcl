# Offline plan test of modules/deployment-iam (Phase 14 step 09, the app apply that
# failed on cognito-idp:DescribeUserPoolDomain and servicediscovery:GetOperation).
# Run: terraform -chdir=infra/stacks/foundation test (scripts/check.sh, terraform gate).
#
# No AWS call: the provider has placeholder static keys and skips every credential,
# account, Region and metadata lookup; the three identity data sources are overridden; a
# plan of new IAM policies reads nothing from AWS. Account 111122223333 is the IAM User
# Guide's documentation placeholder, not a real account.

provider "aws" {
  region                      = "us-east-2"
  access_key                  = "mock_access_key"
  secret_key                  = "mock_secret_key"
  skip_credentials_validation = true
  skip_requesting_account_id  = true
  skip_metadata_api_check     = true
  skip_region_validation      = true
}

variables {
  name                    = "scholarchain-dev"
  environment             = "dev"
  state_bucket_name       = "scholarchain-test-state"
  budget_name             = "scholarchain-dev-project-cap"
  budget_action_role_name = "scholarchain-dev-budget-action"
  budget_deny_policy_name = "scholarchain-dev-budget-deny-billable"
  vpc_id                  = "vpc-0123456789abcdef0"
  workload_role_names = {
    for k in ["runtime-query", "runtime-graph", "runtime-worker", "ecs-execution", "emr-service", "emr-instance", "step-functions", "neptune-loader"] :
    k => "scholarchain-dev-${k}"
  }
}

run "deployment_policies" {
  command = plan

  module {
    source = "../../modules/deployment-iam"
  }

  override_data {
    target = data.aws_caller_identity.current
    values = { account_id = "111122223333" }
  }

  override_data {
    target = data.aws_partition.current
    values = { partition = "aws" }
  }

  override_data {
    target = data.aws_region.current
    values = { region = "us-east-2" }
  }

  # IAM quota: a customer managed policy is at most 6,144 characters, whitespace not
  # counted (IAM User Guide, "IAM and AWS STS quotas").
  assert {
    condition     = alltrue([for k, p in aws_iam_policy.deployment : length(jsonencode(jsondecode(p.policy))) <= 6144])
    error_message = "A deployment managed policy is over the 6,144-character IAM limit."
  }

  # DescribeUserPoolDomain has no resource type (Service Authorization Reference,
  # list_cognito-idp.html): it must be allowed on "*", never only on userpool/*.
  assert {
    condition = anytrue([
      for s in jsondecode(data.aws_iam_policy_document.edge.json).Statement :
      s.Effect == "Allow" && contains(flatten([try(s.Action, [])]), "cognito-idp:DescribeUserPoolDomain") && contains(flatten([try(s.Resource, [])]), "*")
    ])
    error_message = "deploy-edge must allow cognito-idp:DescribeUserPoolDomain on \"*\"."
  }

  # The namespace create waiter polls GetOperation before the namespace carries its tags:
  # GetOperation and GetNamespace on this account's namespaces with no condition.
  assert {
    condition = anytrue([
      for s in jsondecode(data.aws_iam_policy_document.edge.json).Statement :
      s.Effect == "Allow" && try(s.Condition, null) == null &&
      contains(flatten([try(s.Action, [])]), "servicediscovery:GetOperation") &&
      contains(flatten([try(s.Action, [])]), "servicediscovery:GetNamespace") &&
      contains(flatten([try(s.Resource, [])]), "arn:aws:servicediscovery:us-east-2:111122223333:namespace/*")
    ])
    error_message = "deploy-edge must allow servicediscovery:GetOperation and GetNamespace on namespace/* without a tag condition."
  }

  # Neither waiter action may sit in a statement whose resource-tag condition it can never meet.
  assert {
    condition = alltrue([
      for s in jsondecode(data.aws_iam_policy_document.edge.json).Statement :
      !(strcontains(jsonencode(try(s.Condition, {})), "aws:ResourceTag") &&
      length(setintersection(toset(flatten([try(s.Action, [])])), toset(["servicediscovery:GetOperation", "servicediscovery:GetNamespace", "cognito-idp:DescribeUserPoolDomain"]))) > 0)
    ])
    error_message = "GetOperation, GetNamespace or DescribeUserPoolDomain is still in an aws:ResourceTag-conditioned statement."
  }

  # The replace of the tainted domain deletes it: DeleteUserPoolDomain is userpool-scoped
  # (tag-conditioned); force_destroy on the Cloud Map services deregisters instances.
  assert {
    condition = anytrue([
      for s in jsondecode(data.aws_iam_policy_document.edge.json).Statement :
      s.Effect == "Allow" &&
      contains(flatten([try(s.Action, [])]), "cognito-idp:DeleteUserPoolDomain") &&
      contains(flatten([try(s.Action, [])]), "servicediscovery:DeregisterInstance") &&
      contains(flatten([try(s.Resource, [])]), "arn:aws:servicediscovery:us-east-2:111122223333:service/*")
    ])
    error_message = "deploy-edge must allow DeleteUserPoolDomain and servicediscovery:DeregisterInstance on the project pools and services."
  }

  # Target-tracking scaling policies create and delete their alarms with the caller's rights.
  assert {
    condition = anytrue([
      for s in jsondecode(data.aws_iam_policy_document.runtime.json).Statement :
      s.Effect == "Allow" &&
      length(setsubtract(toset(["cloudwatch:PutMetricAlarm", "cloudwatch:DescribeAlarms", "cloudwatch:DeleteAlarms"]), toset(flatten([try(s.Action, [])])))) == 0 &&
      contains(flatten([try(s.Resource, [])]), "arn:aws:cloudwatch:us-east-2:111122223333:alarm:TargetTracking-service/scholarchain-dev/*")
    ])
    error_message = "deploy-runtime must allow the target-tracking alarm actions on alarm:TargetTracking-service/<cluster>/*."
  }

  # Repair round 5 (deploy-app-4.txt): Cloud Map's CreateHostedZone request did not meet a
  # Null route53:VPCs = false check. The create keeps only the ForAllValues VPC check.
  assert {
    condition = anytrue([
      for s in jsondecode(data.aws_iam_policy_document.edge.json).Statement :
      s.Effect == "Allow" && contains(flatten([try(s.Action, [])]), "route53:CreateHostedZone") &&
      contains(flatten([try(s.Resource, [])]), "*") &&
      try(s.Condition.Null, null) == null &&
      try(s.Condition["ForAllValues:StringEquals"]["route53:VPCs"], null) == "VPCId=vpc-0123456789abcdef0,VPCRegion=us-east-2"
    ])
    error_message = "deploy-edge must allow route53:CreateHostedZone with only the ForAllValues project-VPC condition (no Null check)."
  }

  # Cloud Map DeregisterInstance and UpdateService read, update and delete health checks;
  # CreateHealthCheck (billable, no resource type) is never granted.
  assert {
    condition = anytrue([
      for s in jsondecode(data.aws_iam_policy_document.edge.json).Statement :
      s.Effect == "Allow" &&
      length(setsubtract(toset(["route53:GetHealthCheck", "route53:UpdateHealthCheck", "route53:DeleteHealthCheck"]), toset(flatten([try(s.Action, [])])))) == 0 &&
      flatten([try(s.Resource, [])]) == ["arn:aws:route53:::healthcheck/*"]
      ]) && !strcontains(data.aws_iam_policy_document.edge.json, "route53:CreateHealthCheck") && anytrue([
      for s in jsondecode(data.aws_iam_policy_document.edge.json).Statement :
      contains(flatten([try(s.Action, [])]), "servicediscovery:UpdatePrivateDnsNamespace")
    ])
    error_message = "deploy-edge must allow the Cloud Map health check reads and deletes on healthcheck/*, UpdatePrivateDnsNamespace, and never CreateHealthCheck."
  }

  # The guards are unchanged by the repair: still six policies, and secret values denied.
  assert {
    condition     = length(aws_iam_policy.deployment) == 6 && strcontains(data.aws_iam_policy_document.guards.json, "secretsmanager:GetSecretValue")
    error_message = "The deployment role must keep six managed policies and the secret-value Deny."
  }
}
