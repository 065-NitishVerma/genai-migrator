#!/bin/bash

# Deployment script for migration infrastructure

echo "🚀 Deploying Migration Infrastructure..."

# Check if terraform.tfvars exists
if [ ! -f "terraform.tfvars" ]; then
    echo "❌ terraform.tfvars not found!"
    echo "📝 Copy terraform.tfvars.example to terraform.tfvars and update with your values"
    exit 1
fi

# Check if AWS credentials are configured
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "❌ AWS credentials not configured!"
    echo "📝 Run 'aws configure' to set up your credentials"
    exit 1
fi

# Initialize Terraform
echo "🔧 Initializing Terraform..."
terraform init

# Plan deployment
echo "📋 Planning deployment..."
terraform plan

# Ask for confirmation
read -p "🤔 Do you want to proceed with deployment? (y/N): " confirm
if [[ $confirm != [yY] ]]; then
    echo "❌ Deployment cancelled"
    exit 0
fi

# Apply deployment
echo "🚀 Deploying infrastructure..."
terraform apply -auto-approve

# Display outputs
echo ""
echo "✅ Deployment completed!"
echo ""
echo "📊 Infrastructure Details:"
terraform output

echo ""
echo "📋 Next Steps:"
echo "1. Update your agents with the output values:"
echo "   - assessment_bucket_name"
echo "   - knowledge_base_id"
echo "2. The automation is now active - uploading to assessment bucket will trigger RAG creation"
echo "3. Test the deployment agent with your assessment file"
