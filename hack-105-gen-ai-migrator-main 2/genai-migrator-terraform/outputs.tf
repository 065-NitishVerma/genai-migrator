output "assessment_bucket_name" {
  description = "Name of the S3 bucket for assessment files"
  value       = aws_s3_bucket.assessment_bucket.bucket
}

output "rag_documents_bucket_name" {
  description = "Name of the S3 bucket for RAG documents"
  value       = aws_s3_bucket.rag_documents_bucket.bucket
}

output "lambda_function_name" {
  description = "Lambda function name for RAG processing"
  value       = aws_lambda_function.rag_processor.function_name
}

output "opensearch_serverless_collection" {
  description = "OpenSearch Serverless collection details"
  value = {
    id       = module.opensearch_serverless.opensearch_serverless_collection.collection_id
    name     = module.opensearch_serverless.opensearch_serverless_collection.name
    endpoint = module.opensearch_serverless.opensearch_serverless_collection.collection_endpoint
    arn      = module.opensearch_serverless.opensearch_serverless_collection.arn
  }
}

output "vector_index" {
  description = "OpenSearch vector index details"
  value = {
    name = module.opensearch_serverless.vector_index.name
    id   = module.opensearch_serverless.vector_index.id
  }
}

output "bedrock_knowledge_base" {
  description = "Bedrock Knowledge Base details"
  value = {
    id   = aws_bedrockagent_knowledge_base.migration_kb.id
    arn  = aws_bedrockagent_knowledge_base.migration_kb.arn
    name = aws_bedrockagent_knowledge_base.migration_kb.name
  }
}

output "bedrock_data_source" {
  description = "Bedrock Data Source details"
  value = {
    id                = aws_bedrockagent_data_source.migration_data_source.data_source_id
    name              = aws_bedrockagent_data_source.migration_data_source.name
    knowledge_base_id = aws_bedrockagent_data_source.migration_data_source.knowledge_base_id
  }
}

output "deployment_account_id" {
  description = "Current AWS account ID (for cross-account role setup)"
  value       = data.aws_caller_identity.current.account_id
}

output "cross_account_role_instructions" {
  description = "Instructions for creating cross-account roles in target accounts"
  value = <<-EOT
    Create this role in each target account (${join(", ", var.target_account_ids)}):
    
    Role Name: genai-migrator-resource-deployment-role
    
    aws iam create-role --role-name genai-migrator-resource-deployment-role \
      --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Principal": {"AWS": "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root"},
          "Action": "sts:AssumeRole"
        }]
      }'
    
    aws iam put-role-policy --role-name genai-migrator-resource-deployment-role \
      --policy-name genai-migrator-deployment-policy \
      --policy-document '{
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "ec2:CreateSecurityGroup",
            "ec2:AuthorizeSecurityGroupIngress",
            "ec2:AuthorizeSecurityGroupEgress",
            "ec2:RevokeSecurityGroupIngress",
            "ec2:RevokeSecurityGroupEgress",
            "ec2:DescribeSecurityGroups",
            "ec2:DescribeVpcs",
            "ec2:DescribeSubnets",
            "ec2:CreateTags",
            "ec2:DeleteSecurityGroup",
            "ec2:DescribeVpcAttribute",
            "ec2:DescribeNetworkInterfaces",
            "elasticloadbalancing:CreateLoadBalancer",
            "elasticloadbalancing:CreateTargetGroup",
            "elasticloadbalancing:CreateListener",
            "elasticloadbalancing:DescribeLoadBalancers",
            "elasticloadbalancing:DescribeTargetGroups",
            "elasticloadbalancing:DescribeListeners",
            "elasticloadbalancing:DescribeTargetGroupAttributes",
            "elasticloadbalancing:DescribeLoadBalancerAttributes",
            "elasticloadbalancing:DescribeListenerAttributes",
            "elasticloadbalancing:AddTags",
            "elasticloadbalancing:DeleteLoadBalancer",
            "elasticloadbalancing:DeleteTargetGroup",
            "elasticloadbalancing:DeleteListener",
            "elasticloadbalancing:ModifyTargetGroupAttributes",
            "elasticloadbalancing:ModifyLoadBalancerAttributes",
            "elasticloadbalancing:DescribeTags",
            "elasticloadbalancing:RemoveTags"
          ],
          "Resource": "*"
        }]
      }'
  EOT
}
