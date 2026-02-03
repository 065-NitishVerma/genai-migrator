terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    awscc = {
      source  = "hashicorp/awscc"
      version = ">= 1.0.0"
    }
    opensearch = {
      source  = "opensearch-project/opensearch"
      version = "= 2.2.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.6.0"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.6"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

provider "opensearch" {
  url         = module.opensearch_serverless.opensearch_serverless_collection.collection_endpoint
  aws_region  = var.aws_region
  healthcheck = false
}

# OpenSearch Serverless Module
module "opensearch_serverless" {
  source  = "aws-ia/opensearch-serverless/aws"
  version = "0.0.4"
  
  create_vector_index = true
  collection_tags = [
    {
      key   = "Name"
      value = "${local.name_prefix}-collection"
    },
    {
      key   = "Environment"
      value = var.environment
    },
    {
      key   = "Project"
      value = var.project_name
    }
  ]
  
  vector_index_mappings = jsonencode({
    properties = {
      vector = {
        type = "knn_vector"
        dimension = 1536
        method = {
          name = "hnsw"
          space_type = "cosinesimil"
          engine = "faiss"
          parameters = {
            ef_construction = 512
            m = 16
          }
        }
      }
      text = {
        type = "text"
      }
      "text-metadata" = {
        type = "text"
      }
    }
  })
}

# Additional data access policy for Bedrock Knowledge Base
resource "aws_opensearchserverless_access_policy" "bedrock_kb_policy" {
  name = "${local.name_prefix}-bedrock-policy"
  type = "data"
  
  policy = jsonencode([
    {
      Rules = [
        {
          Resource = ["collection/${module.opensearch_serverless.opensearch_serverless_collection.name}"]
          Permission = [
            "aoss:DescribeCollectionItems",
            "aoss:CreateCollectionItems",
            "aoss:UpdateCollectionItems"
          ]
          ResourceType = "collection"
        },
        {
          Resource = ["index/${module.opensearch_serverless.opensearch_serverless_collection.name}/*"]
          Permission = [
            "aoss:CreateIndex",
            "aoss:DescribeIndex",
            "aoss:ReadDocument",
            "aoss:WriteDocument",
            "aoss:UpdateIndex"
          ]
          ResourceType = "index"
        }
      ]
      Principal = [aws_iam_role.bedrock_kb_role.arn]
    }
  ])

  depends_on = [aws_iam_role.bedrock_kb_role]
}

resource "aws_s3_bucket" "assessment_bucket" {
  bucket = "${local.name_prefix}-assessments"
  
  tags = merge(local.common_tags, {
    Name        = "${local.name_prefix}-assessments"
    Purpose     = "Assessment Files Storage"
    Component   = "Storage"
  })
}

resource "aws_s3_bucket_versioning" "assessment_versioning" {
  bucket = aws_s3_bucket.assessment_bucket.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket" "rag_documents_bucket" {
  bucket = "${local.name_prefix}-rag-documents"
  
  tags = merge(local.common_tags, {
    Name        = "${local.name_prefix}-rag-documents"
    Purpose     = "RAG Documents Storage"
    Component   = "Knowledge Base"
  })
}

resource "aws_s3_bucket_versioning" "rag_versioning" {
  bucket = aws_s3_bucket.rag_documents_bucket.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_iam_role" "lambda_role" {
  name = "${local.name_prefix}-rag-processor-role"
  
  tags = merge(local.common_tags, {
    Name      = "${local.name_prefix}-rag-processor-role"
    Component = "Lambda"
  })

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "${local.name_prefix}-rag-processor-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.assessment_bucket.arn,
          "${aws_s3_bucket.assessment_bucket.arn}/*",
          aws_s3_bucket.rag_documents_bucket.arn,
          "${aws_s3_bucket.rag_documents_bucket.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "bedrock:StartIngestionJob",
          "bedrock:GetIngestionJob",
          "bedrock:ListDataSources",
          "bedrock:GetKnowledgeBase",
          "bedrock:GetDataSource"
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role" "bedrock_kb_role" {
  name = "${local.name_prefix}-bedrock-kb-role"
  
  tags = merge(local.common_tags, {
    Name      = "${local.name_prefix}-bedrock-kb-role"
    Component = "Bedrock"
  })

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "bedrock.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "bedrock_kb_policy" {
  name = "${local.name_prefix}-bedrock-kb-policy"
  role = aws_iam_role.bedrock_kb_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel"
        ]
        Resource = "arn:aws:bedrock:${var.aws_region}::foundation-model/amazon.titan-embed-text-v1"
      },
      {
        Effect = "Allow"
        Action = [
          "aoss:APIAccessAll"
        ]
        Resource = module.opensearch_serverless.opensearch_serverless_collection.arn
      },
      {
        Effect = "Allow"
        Action = [
          "s3:ListBucket"
        ]
        Resource = aws_s3_bucket.rag_documents_bucket.arn
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject"
        ]
        Resource = "${aws_s3_bucket.rag_documents_bucket.arn}/*"
      }
    ]
  })
}

# Bedrock Knowledge Base
resource "aws_bedrockagent_knowledge_base" "migration_kb" {
  name     = "${local.name_prefix}-knowledge-base"
  role_arn = aws_iam_role.bedrock_kb_role.arn

  tags = merge(local.common_tags, {
    Name      = "${local.name_prefix}-knowledge-base"
    Component = "Bedrock"
  })

  knowledge_base_configuration {
    vector_knowledge_base_configuration {
      embedding_model_arn = "arn:aws:bedrock:${var.aws_region}::foundation-model/amazon.titan-embed-text-v1"
    }
    type = "VECTOR"
  }

  storage_configuration {
    opensearch_serverless_configuration {
      collection_arn    = module.opensearch_serverless.opensearch_serverless_collection.arn
      vector_index_name = module.opensearch_serverless.vector_index.name
      field_mapping {
        vector_field   = "vector"
        text_field     = "text"
        metadata_field = "text-metadata"
      }
    }
    type = "OPENSEARCH_SERVERLESS"
  }

  depends_on = [
    module.opensearch_serverless,
    aws_opensearchserverless_access_policy.bedrock_kb_policy
  ]
}

resource "aws_bedrockagent_data_source" "migration_data_source" {
  knowledge_base_id = aws_bedrockagent_knowledge_base.migration_kb.id
  name              = "${local.name_prefix}-data-source"

  data_source_configuration {
    type = "S3"
    s3_configuration {
      bucket_arn = aws_s3_bucket.rag_documents_bucket.arn
    }
  }
}

resource "aws_lambda_function" "rag_processor" {
  filename         = "rag_processor.zip"
  function_name    = "${local.name_prefix}-rag-processor"
  role            = aws_iam_role.lambda_role.arn
  handler         = "lambda_function.lambda_handler"
  runtime         = "python3.9"
  timeout         = 300

  tags = merge(local.common_tags, {
    Name      = "${local.name_prefix}-rag-processor"
    Component = "Lambda"
  })

  environment {
    variables = {
      RAG_BUCKET = aws_s3_bucket.rag_documents_bucket.bucket
      KB_ID      = aws_bedrockagent_knowledge_base.migration_kb.id
      DS_ID      = aws_bedrockagent_data_source.migration_data_source.data_source_id
      PROJECT    = "Gen AI-Migrator"
    }
  }

  depends_on = [data.archive_file.lambda_zip]
}

resource "aws_s3_bucket_notification" "assessment_notification" {
  bucket = aws_s3_bucket.assessment_bucket.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.rag_processor.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "updated-assessments/"
    filter_suffix       = ".json"
  }

  depends_on = [aws_lambda_permission.s3_invoke]
}

resource "aws_lambda_permission" "s3_invoke" {
  statement_id  = "AllowExecutionFromS3Bucket"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.rag_processor.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.assessment_bucket.arn
}

data "aws_caller_identity" "current" {}

data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "${path.module}/lambda_function.py"
  output_path = "${path.module}/rag_processor.zip"
}
