#!/usr/bin/env python3
"""
Test the Infrastructure Deployment Agent with prompts
"""

from infrastructure_deployment_agent import extract_region_from_az, generate_terraform_for_application, deploy_all_applications
from strands import Agent

# Create a simple agent for testing
agent = Agent(
    model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
    tools=[
        extract_region_from_az,
        generate_terraform_for_application,
        deploy_all_applications
    ],
    system_prompt="""You are a Multi-Region Infrastructure Deployment Agent.

You can:
1. Extract AWS regions from availability zones
2. Generate Terraform configurations for applications
3. Deploy infrastructure across multiple accounts and regions

You always assume the role: genai-migrator-resource-deployment-role in target accounts."""
)

def test_agent_with_prompt():
    """Test the agent with a natural language prompt"""
    
    assessment_file = "/Users/nitverse/Desktop/AI Migrator/new assessment-output and intake form/assessment-output.json"
    
    message = f"""
    Please analyze and process the assessment file: {assessment_file}
    
    I need you to:
    1. Use deploy_all_applications to process the entire assessment
    2. Tell me what applications were found
    3. Show me what accounts and regions will be targeted
    4. Confirm the Terraform configurations were generated successfully
    
    This is a dry run - don't actually deploy anything, just process and analyze.
    """
    
    print("Sending prompt to agent...")
    print("=" * 50)
    
    try:
        response = agent(message)
        print("✅ Agent Response:")
        print(response.message)
        return response
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

if __name__ == "__main__":
    test_agent_with_prompt()
