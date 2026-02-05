#!/usr/bin/env python3

from strands import Agent
from strands_tools import file_read
from mcp import stdio_client, StdioServerParameters
from strands.tools.mcp import MCPClient
import subprocess
import boto3
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSESSMENT_UPDATED_FILE = os.getenv("ASSESSMENT_UPDATED_FILE", os.path.join(BASE_DIR, "assessment-output-updated.json"))
TERRAFORM_DEPLOYMENTS_DIR = os.getenv("TERRAFORM_DEPLOYMENTS_DIR", os.path.join(BASE_DIR, "terraform-deployments"))
PYTHON_CMD = os.getenv("PYTHON_CMD", "python")


def upload_assessment_to_s3():
    """Upload updated assessment file to S3 bucket"""
    try:
        bucket_name = os.getenv('S3_BUCKET_NAME')
        region = os.getenv('AWS_REGION', 'us-east-1')

        if not bucket_name:
            print("[WARN] S3_BUCKET_NAME not set in .env file")
            return False

        if not os.path.exists(ASSESSMENT_UPDATED_FILE):
            print(f"[ERROR] Assessment file not found: {ASSESSMENT_UPDATED_FILE}")
            return False

        s3_client = boto3.client('s3', region_name=region)
        s3_key = os.path.basename(ASSESSMENT_UPDATED_FILE)

        s3_client.upload_file(ASSESSMENT_UPDATED_FILE, bucket_name, s3_key)
        print(f"[OK] Assessment file uploaded to s3://{bucket_name}/{s3_key}")
        return True

    except Exception as e:
        print(f"[WARN] Failed to upload to S3: {e}")
        return False


def update_assessment_with_terraform_outputs():
    """Update assessment file with Terraform deployment outputs"""
    try:
        subprocess.run([PYTHON_CMD, 'update_assessment_fixed.py'], cwd=BASE_DIR, check=True)
        print("\n[OK] Assessment file updated with deployment outputs!")
        return True
    except Exception as e:
        print(f"\n[WARN] Failed to update assessment file: {e}")
        return False


def create_terraform_deploy_agent():
    """Create agent that uses Terraform MCP to deploy configurations"""

    terraform_mcp_client = MCPClient(lambda: stdio_client(
        StdioServerParameters(
            command="uvx",
            args=["awslabs.terraform-mcp-server@latest"]
        )
    ))

    with terraform_mcp_client:
        mcp_tools = terraform_mcp_client.list_tools_sync()

        agent = Agent(
            model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
            tools=[file_read] + mcp_tools,
            system_prompt=f"""You are a Terraform deployment agent. When users request to deploy resources:

1. First list available Terraform configurations in {TERRAFORM_DEPLOYMENTS_DIR}
2. Use ExecuteTerraformCommand MCP tool to deploy the requested configuration
3. Always run: terraform init, then terraform plan, then terraform apply
4. Use working_directory parameter pointing to the specific terraform directory
5. Set aws_region to "us-east-1"
6. Report deployment status and outputs

Base path: {TERRAFORM_DEPLOYMENTS_DIR}"""
        )
        result = agent("List available terraform deployments and deploy all")
        return result


if __name__ == "__main__":
    result = create_terraform_deploy_agent()

    if update_assessment_with_terraform_outputs():
        upload_assessment_to_s3()
