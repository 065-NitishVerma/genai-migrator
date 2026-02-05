# Gen AI Migrator: Multi-Agent Orchestration with Strands Agents and MCP Server Integration for Scalable Cloud Migrations Using Cloud Migration Factory

An intelligent cloud migration platform that leverages **Strands Agents** to automate AWS application migration workflows using AWS Application Migration Service (MGN) and Cloud Migration Factory (CMF).

## Overview

This solution provides an end-to-end migration platform powered by **Strands Agents** that:
- Analyzes application assessment data using AI agents
- Generates and deploys AWS infrastructure using Terraform through **Strands Agents**
- Creates CMF intake forms automatically via intelligent orchestration
- Manages multi-wave migration execution with **Strands Agent** coordination
- Provides AI-powered guidance throughout the migration process using **Strands Agents**

## Architecture

<img src="Architecture.png" alt="Architecture.png" width="50%"/>

## Prerequisites

### 1. AWS Account Setup

#### Source Account
- Deploy the GenAI Migrator infrastructure using Terraform from:
  ```
  <path-to-genai-migrator-terraform>
  ```
- This creates necessary IAM roles, S3 buckets, and Bedrock knowledge bases

#### Target Account(s)
- Set up AWS Application Migration Service (MGN)
- Configure replication settings and launch templates
- Ensure proper IAM permissions for cross-account access

### 2. Cloud Migration Factory (CMF) Setup

#### Source Account CMF Setup
1. Deploy CMF solution from AWS Solutions Library: [Cloud Migration Factory on AWS](https://aws.amazon.com/solutions/implementations/cloud-migration-factory-on-aws/)
2. Follow the deployment guide: [CMF Implementation Guide](https://docs.aws.amazon.com/solutions/latest/cloud-migration-factory-on-aws/welcome.html)
3. Configure CMF with proper IAM roles
4. Set up CMF database and API endpoints
5. Configure authentication and authorization

#### Target Account CMF Setup
1. Deploy CMF in each target account using the same solution: [Cloud Migration Factory on AWS](https://aws.amazon.com/solutions/implementations/cloud-migration-factory-on-aws/)
2. Configure cross-account trust relationships
3. Set up MGN integration with CMF
4. Configure network connectivity between accounts

#### Required Cross-Account Role
Create an IAM role in the target account with the following specifications:
- **Role Name:** `genai-migrator-prod-cross-account-role`
- **Trust Policy:** Allow assume role from the identity/user running this solution
- **Permissions:**
  - `EC2FullAccess` (or more restrictive EC2 permissions as needed)
  - `VPCFullAccess` (or more restrictive VPC permissions as needed)

**Example Trust Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::SOURCE-ACCOUNT-ID:user/YOUR-USER-NAME"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

### 3. System Requirements
- Python 3.8+
- Node.js 16+ (optional, for Node.js server)
- AWS CLI configured with appropriate credentials
- Terraform 1.0+

### 4. Python Dependencies
```bash
pip install -r requirements.txt
```

Required packages:
- strands-agents>=1.0.0
- strands-agents-tools>=0.2.0
- boto3
- python-dotenv
- pandas
- openpyxl
- flask
- flask-cors

## Installation & Setup

### 1. Clone Repository
```bash
git clone <repository-url>
cd genai-migrator-terraform
```

### 2. Environment Configuration
Create `.env` file in the root directory:
```bash
AWS_ACCOUNT_ID=your-account-id
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-s3-bucket
KNOWLEDGE_BASE_ID=your-kb-id
MIN_SCORE=0.4
BEDROCK_AGENT_ID=your-agent-id
BEDROCK_AGENT_ALIAS_ID=your-agent-alias-id
BEDROCK_AGENT_ID_DEFAULT=your-default-agent-id
BEDROCK_AGENT_ALIAS_DEFAULT=your-default-agent-alias-id
BEDROCK_AGENT_ID_WAVE=your-wave-agent-id
BEDROCK_AGENT_ALIAS_WAVE=your-wave-agent-alias-id
PYTHON_CMD=python
```

### 3. Deploy Infrastructure Prerequisites
```bash
# Deploy GenAI Migrator infrastructure
cd /path/to/genai-migrator-terraform
terraform init
terraform plan
terraform apply
```

### 4. Install Dependencies
```bash
# Python dependencies
pip install -r requirements.txt

# Optional: Node.js dependencies (if using Node.js server)
cd "hack-105-gen-ai-migrator-main 2/Strands agents/agents/Application-Strands"
npm install
```

### 5. Start the Application
```bash
# Using Python Flask server (recommended)
cd "hack-105-gen-ai-migrator-main 2/Strands agents/agents/Application-Strands"
python server.py

# Alternative: Using Node.js server
# node server.js
```

### 6. Access the Application
Open your browser and navigate to:
```
http://localhost:3000
```

## Usage Workflow

### 1. Upload Assessment File
- Upload your `assessment-output.json` file containing application inventory
- System parses applications, servers, and wave assignments

### 2. Create Resources
- Click "Create Resources" to deploy AWS infrastructure
- Terraform generates and deploys VPCs, subnets, security groups
- Assessment file is updated with deployment outputs

### 3. Generate CMF Intake Form
- Click "Create CMF Intake Form"
- System generates Excel file with servers, waves, and database information
- Download form for CMF portal upload

### 4. Execute Migration Waves
- Navigate to wave management tabs (Wave 1, 2, 3)
- Execute migration tasks:
  - Check prerequisites
  - Install MGN agents
  - Verify replication
  - Perform cutover operations
  - Post-migration validation

### 5. AI-Powered Assistance
- Use chat interfaces for migration guidance
- Query knowledge base for troubleshooting
- Get real-time task execution feedback

## AI Agents

### Migration Workflow Orchestrator
- Coordinates end-to-end migration workflow
- Manages infrastructure deployment
- Creates CMF intake forms
- Handles assessment file updates

### Migration Task Agent
- Executes specific MGN migration tasks
- Validates task parameters
- Provides task status and results
- Supports all MGN lifecycle operations

### Knowledge Base Retrieval Agent
- Provides migration guidance and best practices
- Answers troubleshooting questions
- Retrieves relevant documentation
- Supports natural language queries

## File Structure

```
??? README.md
??? requirements.txt
??? .env
??? assessment-output.json          # Input assessment file
??? assessment-output-updated.json  # Updated with infrastructure
??? cmf-intake-form.xlsx           # Generated CMF form
??? migration_workflow_orchestrator.py
??? migration_task_agent.py
??? knowledge_base_retrieval_agent.py
??? terraform_deploy_agent.py
??? Application-Strands/
?   ??? server.py                  # Flask server (recommended)
?   ??? server.js                  # Node.js server (alternative)
?   ??? public/
?       ??? index.html
?       ??? script.js
?       ??? styles.css
??? terraform-deployments/         # Generated Terraform configs (gitignored)
```

## API Endpoints

### Core Endpoints
- `POST /api/upload` - Upload assessment file
- `POST /api/create-resources` - Deploy infrastructure
- `POST /api/create-cmf-form` - Generate CMF intake form
- `GET /api/download-cmf-form` - Download CMF form

### Migration Task Endpoints
- `GET /api/migration-tasks` - List available tasks
- `POST /api/migration-tasks/execute` - Execute migration task

### Knowledge Base Endpoints
- `POST /api/bedrock/query` - Query knowledge base

## Troubleshooting

### Common Issues

1. **Import Errors**
   - Ensure Python path includes agent modules
   - Check virtual environment activation

2. **AWS Permissions**
   - Verify IAM roles have necessary permissions
   - Check cross-account trust relationships

3. **Terraform Deployment Failures**
   - Validate AWS credentials
   - Check resource quotas and limits

4. **CMF Integration Issues**
   - Verify CMF deployment in source/target accounts
   - Check API endpoints and authentication
   - Provide a valid `FactoryEndpoints.json` in `Strands agents/CMF_Scripts/` (see `FactoryEndpoints.json.example`)

### Logs and Debugging
- Server logs: Check console output
- Agent logs: Enable debug mode in Strands configuration
- AWS logs: Check CloudTrail and service-specific logs

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes and test thoroughly
4. Submit pull request with detailed description

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
1. Check troubleshooting section
2. Review AWS documentation for MGN and CMF
3. Submit GitHub issues with detailed error information
4. Contact the development team

## Version History

- v1.0.0 - Initial release with core migration functionality
- v1.1.0 - Added AI agent integration
- v1.2.0 - Enhanced CMF integration and multi-wave support
