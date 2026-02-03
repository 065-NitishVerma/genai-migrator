#!/usr/bin/env python3
"""
Migration Workflow Orchestrator Agent
Executes the complete migration workflow using existing agents as tools
"""

from strands import Agent, tool
from strands_tools import file_read
import subprocess
import json
import os
import boto3
from dotenv import load_dotenv

# Import migration task agent functions
from migration_task_agent import list_available_tasks, get_task_requirements, execute_migration_task

# Load environment variables
load_dotenv()

@tool
def get_assessment_file(file_path: str = "assessment-output.json") -> str:
    """Load and validate assessment file
    
    Args:
        file_path: Path to assessment JSON file
    """
    try:
        if not os.path.exists(file_path):
            return f"❌ Assessment file not found: {file_path}"
        
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        apps = data.get('applications', [])
        return f"✅ Assessment loaded: {len(apps)} applications found"
    except Exception as e:
        return f"❌ Error loading assessment: {str(e)}"

@tool
def deploy_infrastructure_and_update() -> str:
    """Deploy infrastructure, update assessment, and upload to S3"""
    try:
        # Step 1: Generate Terraform configurations
        print("🚀 Generating Terraform configurations...")
        tf_result = subprocess.run([
            'python3', 'generate_terraform_only.py'
        ], cwd=os.getcwd())
        
        if tf_result.returncode != 0:
            return f"❌ Terraform generation failed"
        
        # Step 2: Deploy infrastructure
        print("🏗️ Deploying infrastructure...")
        deploy_result = subprocess.run([
            'python3', 'terraform_deploy_agent.py'
        ], cwd=os.getcwd())
        
        if deploy_result.returncode != 0:
            return f"❌ Infrastructure deployment failed"
        
        # Step 3: Update assessment with outputs
        print("📝 Updating assessment with deployment outputs...")
        update_result = subprocess.run([
            'python3', 'update_assessment_fixed.py'
        ], cwd=os.getcwd())
        
        if update_result.returncode != 0:
            return f"❌ Assessment update failed"
        
        return "✅ Infrastructure deployed, assessment updated, and uploaded to S3"
        
    except Exception as e:
        return f"❌ Deployment workflow error: {str(e)}"

def create_servers_data(assessment_data):
    """Create servers sheet data from assessment"""
    servers_data = []
    
    for app in assessment_data['applications']:
        for server in app['servers']:
            os_family = server['os'].lower()
            secret_name = 'linux' if 'linux' in os_family else 'windows' if 'windows' in os_family else 'linux'
            
            row = {
                'server_name': server['serverName'],
                'server_os_family': server['os'],
                'app_name': app['applicationName'],
                'secret_name': secret_name,
                'server_environment': server.get('env', 'prod'),
                'instanceType': server.get('instance_type', 't3.medium'),
                'aws_region': 'us-east-1',
                'r_type': 'Rehost'
            }
            
            if server.get('target_accounts') and len(server['target_accounts']) > 0:
                target_account = server['target_accounts'][0]
                row['aws_accountid'] = target_account.get('accountId', '')
            
            servers_data.append(row)
    
    return servers_data

def create_waves_data(assessment_data):
    """Create waves sheet data from assessment"""
    waves = set()
    for app in assessment_data['applications']:
        for server in app['servers']:
            waves.add(server['waveId'])
    
    return [{'wave_name': wave} for wave in sorted(waves)]

@tool
def create_cmf_intake_form() -> str:
    """Create CMF (Cloud Migration Factory) intake form Excel file from assessment data"""
    try:
        import pandas as pd
        
        with open('assessment-output-updated.json', 'r') as f:
            assessment_data = json.load(f)
        
        servers_data = create_servers_data(assessment_data)
        waves_data = create_waves_data(assessment_data)
        
        output_file = "cmf-intake-form.xlsx"
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            if servers_data:
                pd.DataFrame(servers_data).to_excel(writer, sheet_name='servers', index=False)
            if waves_data:
                pd.DataFrame(waves_data).to_excel(writer, sheet_name='waves', index=False)
            pd.DataFrame(columns=['database_name', 'database_type']).to_excel(writer, sheet_name='databases', index=False)
        
        return f"✅ CMF intake form created: {len(servers_data)} servers, {len(waves_data)} waves"
        
    except Exception as e:
        return f"❌ CMF intake form creation error: {str(e)}"

@tool
def query_migration_knowledge(query: str) -> str:
    """Query knowledge base for migration-related information
    
    Args:
        query: Migration question or topic to search
    """
    try:
        # Use the knowledge base retrieval agent
        from knowledge_base_retrieval_agent import create_knowledge_base_agent
        
        kb_agent = create_knowledge_base_agent()
        response = kb_agent(f"Migration query: {query}")
        
        return f"📚 Knowledge Base Response:\n{response.message}"
        
    except Exception as e:
        return f"❌ Knowledge base query error: {str(e)}"

@tool
def run_complete_workflow() -> str:
    """Execute the complete migration workflow"""
    results = []
    
    # Step 1: Get assessment file
    results.append("🔍 Step 1: Loading assessment file...")
    assessment_result = get_assessment_file()
    results.append(assessment_result)
    
    if "❌" in assessment_result:
        return "\n".join(results)
    
    # Step 2: Deploy infrastructure and update
    results.append("\n🚀 Step 2: Deploying infrastructure and updating assessment...")
    deploy_result = deploy_infrastructure_and_update()
    results.append(deploy_result)
    
    if "❌" in deploy_result:
        return "\n".join(results)
    
    # Step 3: Create CMF intake form
    results.append("\n📋 Step 3: Creating CMF intake form...")
    cmf_result = create_cmf_intake_form()
    results.append(cmf_result)
    
    results.append("\n🎉 Complete workflow finished successfully!")
    return "\n".join(results)

@tool
def get_workflow_status() -> str:
    """Check current workflow status"""
    status = {
        "assessment_file": os.path.exists("assessment-output.json"),
        "terraform_deployments": os.path.exists("terraform-deployments"),
        "cmf_intake_form": os.path.exists("cmf-intake-form.xlsx"),
        "updated_assessment": os.path.exists("assessment-output-updated.json")
    }
    
    return f"📊 Workflow Status:\n{json.dumps(status, indent=2)}"

# Create the migration workflow orchestrator agent
migration_orchestrator = Agent(
    model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
    tools=[
        get_assessment_file,
        deploy_infrastructure_and_update,
        create_cmf_intake_form,
        query_migration_knowledge,
        run_complete_workflow,
        get_workflow_status,
        list_available_tasks,
        get_task_requirements,
        execute_migration_task
    ],
    system_prompt="""You are a Migration Workflow Orchestrator Agent that manages AWS migration workflows.

Your workflow process:
1. Get assessment file - Load and validate migration assessment data
2. Deploy infrastructure + update assessment + upload to S3 - Complete infrastructure deployment
3. Create CMF intake form - Generate Cloud Migration Factory intake documentation
4. Execute migration tasks - Run CMF migration tasks like verify-replication, install-agents, etc.
5. Handle migration queries - Use knowledge base for migration questions

Available migration tasks:
- check-prerequisites: Check MGN prerequisites
- install-mgn-agents: Install MGN agents on source servers
- mgn-actions: Perform MGN actions on servers
- verify-replication: Verify replication status
- verify-instance: Verify instance status after launch
- get-target-ip: Get target instance IP addresses
- verify-target-connection: Verify connection to target servers
- post-cutover: Perform post-cutover validation

Commands you understand:
- "run workflow" or "start migration" - Execute complete workflow
- "check status" - Show current workflow status
- "list tasks" - Show available migration tasks
- "run [task-name] for wave [X]" - Execute specific migration task
- Migration questions - Query knowledge base automatically
- Individual steps can be run separately

Always provide clear status updates and next steps."""
)

def main():
    """Interactive migration workflow orchestrator"""
    print("🌟 AWS Migration Workflow Orchestrator")
    print("=" * 50)
    print("Workflow: Assessment → Deploy → CMF Form → Knowledge Queries")
    print("Commands: 'run workflow', 'check status', or ask migration questions")
    print("Type 'quit' to exit\n")
    
    while True:
        try:
            user_input = input("🤖 Enter command: ").strip()
            
            if user_input.lower() in ['quit', 'exit']:
                print("👋 Migration workflow complete!")
                break
            
            if user_input:
                response = migration_orchestrator(user_input)
                print(f"\n{response.message}\n")
                
        except KeyboardInterrupt:
            print("\n👋 Workflow interrupted!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
