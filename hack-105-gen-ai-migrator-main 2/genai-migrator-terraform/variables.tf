variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "genai-migrator"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "assessment_bucket_name" {
  description = "S3 bucket name for assessment files"
  type        = string
  default     = "genai-migrator-assessments"
}

variable "rag_documents_bucket_name" {
  description = "S3 bucket name for RAG documents (Knowledge Base)"
  type        = string
  default     = "genai-migrator-rag-documents"
}

variable "target_account_ids" {
  description = "List of target AWS account IDs for cross-account deployment"
  type        = list(string)
  default     = ["640168436161"]
}

locals {
  common_tags = {
    Project     = "Gen AI-Migrator"
    Environment = var.environment
    ManagedBy   = "Terraform"
    Owner       = "Migration Team"
  }
  
  # Naming convention: genai-migrator-{environment}-{resource-type}
  name_prefix = "${var.project_name}-${var.environment}"
}
