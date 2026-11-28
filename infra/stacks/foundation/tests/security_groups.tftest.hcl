# Offline test of modules/security-groups (Phase 14 step 19a, repair round 4: the Neptune
# bulk loader's S3 reads timed out because the Neptune group had no egress rule).
# Run: terraform -chdir=infra/stacks/foundation test (scripts/check.sh, terraform gate).
#
# No AWS call: mock_provider answers every create with generated IDs, so each group gets
# its own ID and a rule's security_group_id tells which group the rule belongs to. The
# VPC and prefix list IDs below are placeholders, not live IDs.

mock_provider "aws" {}

variables {
  name                    = "scholarchain-dev"
  vpc_id                  = "vpc-0123456789abcdef0"
  s3_prefix_list_id       = "pl-00000000000000003"
  dynamodb_prefix_list_id = "pl-00000000000000004"
}

run "neptune_egress" {
  command = apply

  module {
    source = "../../modules/security-groups"
  }

  # The new rule: from the neptune group, tcp 443, to the S3 prefix list only.
  assert {
    condition     = aws_vpc_security_group_egress_rule.neptune_to_s3.security_group_id == aws_security_group.this["neptune"].id
    error_message = "neptune_to_s3 must belong to the neptune security group."
  }

  assert {
    condition = (
      aws_vpc_security_group_egress_rule.neptune_to_s3.ip_protocol == "tcp" &&
      aws_vpc_security_group_egress_rule.neptune_to_s3.from_port == 443 &&
      aws_vpc_security_group_egress_rule.neptune_to_s3.to_port == 443
    )
    error_message = "neptune_to_s3 must allow tcp 443 only."
  }

  assert {
    condition = (
      aws_vpc_security_group_egress_rule.neptune_to_s3.prefix_list_id == var.s3_prefix_list_id &&
      aws_vpc_security_group_egress_rule.neptune_to_s3.cidr_ipv4 == null &&
      aws_vpc_security_group_egress_rule.neptune_to_s3.cidr_ipv6 == null &&
      aws_vpc_security_group_egress_rule.neptune_to_s3.referenced_security_group_id == null
    )
    error_message = "neptune_to_s3 must target the S3 prefix list variable and nothing else (no CIDR, no group)."
  }

  # The neptune group gains no other egress: across every egress rule resource of the
  # module, exactly one rule belongs to it, and no neptune egress names a CIDR, all
  # traffic, another group or a prefix list other than S3's.
  assert {
    condition = length([
      for r in concat(
        values(aws_vpc_security_group_egress_rule.vpc_link_to_service),
        values(aws_vpc_security_group_egress_rule.client_to_neptune),
        values(aws_vpc_security_group_egress_rule.service_https),
        values(aws_vpc_security_group_egress_rule.emr_intra_cluster),
        values(aws_vpc_security_group_egress_rule.emr_to_s3),
        values(aws_vpc_security_group_egress_rule.emr_to_dynamodb),
        values(aws_vpc_security_group_egress_rule.emr_to_endpoints),
        [aws_vpc_security_group_egress_rule.neptune_to_s3],
      ) : r if r.security_group_id == aws_security_group.this["neptune"].id
    ]) == 1
    error_message = "The neptune security group must have exactly one egress rule (HTTPS to the S3 prefix list)."
  }

  assert {
    condition = alltrue([
      for r in concat(
        values(aws_vpc_security_group_egress_rule.vpc_link_to_service),
        values(aws_vpc_security_group_egress_rule.client_to_neptune),
        values(aws_vpc_security_group_egress_rule.service_https),
        values(aws_vpc_security_group_egress_rule.emr_intra_cluster),
        values(aws_vpc_security_group_egress_rule.emr_to_s3),
        values(aws_vpc_security_group_egress_rule.emr_to_dynamodb),
        values(aws_vpc_security_group_egress_rule.emr_to_endpoints),
        [aws_vpc_security_group_egress_rule.neptune_to_s3],
      ) :
      r.ip_protocol != "-1" && r.cidr_ipv4 == null && r.cidr_ipv6 == null && r.referenced_security_group_id == null && r.prefix_list_id == var.s3_prefix_list_id
      if r.security_group_id == aws_security_group.this["neptune"].id
    ])
    error_message = "A neptune egress rule names all traffic, a CIDR, a group or a non-S3 prefix list."
  }

  # Neptune's inbound side is unchanged: tcp 8182 from the four client groups only.
  assert {
    condition = (
      length(aws_vpc_security_group_ingress_rule.neptune_from_client) == 4 &&
      alltrue([for r in values(aws_vpc_security_group_ingress_rule.neptune_from_client) : r.from_port == 8182 && r.to_port == 8182 && r.cidr_ipv4 == null])
    )
    error_message = "Neptune ingress must stay tcp 8182 from the four client groups, with no CIDR."
  }
}
