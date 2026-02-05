#!/usr/bin/env python3

from strands import Agent, tool
from strands.session.file_session_manager import FileSessionManager
import subprocess
import os
import json
import sys
from typing import Dict, Any, List

from script_runners import CMFScriptTaskExecutor

PYTHON_CMD = os.getenv("PYTHON_CMD", sys.executable or "python")

# Task configurations from Lambda
TASK_CONFIGS = {
    'check-prerequisites': {
        'file': '0-CheckMGNPrerequisitesjob.py',
        'required_params': ['wave_id', 'replication_server_ip'],
        'optional_params': [],
        'description': 'Check MGN prerequisites for migration'
    },
    'install-mgn-agents': {
        'file': '1-InstallMGNAgentsjob.py',
        'required_params': ['wave_id'],
        'optional_params': ['app_ids'],
        'description': 'Install MGN agents on source servers'
    },
    'mgn-actions': {
        'file': 'MGNActionsjob.py',
        'required_params': ['wave_id', 'action'],
        'optional_params': ['app_ids'],
        'valid_actions': [
            "Start replication",
            "Stop replication", 
            "Pause replication",
            "Resume replication",
            "Validate Launch Template",
            "Launch Test Instances",
            "Mark as Ready for Cutover",
            "Launch Cutover Instances",
            "Finalize Cutover",
            "Revert to ready for testing",
            "Revert to ready for cutover",
            "Terminate Launched instances",
            "Disconnect from AWS",
            "Mark as archived"
        ],
        'description': 'Perform MGN actions on servers'
    },
    'copy-post-launch': {
        'file': '1-CopyPostLaunchScripts.py',
        'required_params': ['wave_id'],
        'optional_params': ['app_ids', 'linux_source', 'windows_source', 'linux_secret', 'windows_secret'],
        'description': 'Copy post-launch scripts to target servers'
    },
    'verify-replication': {
        'file': '2-VerifyReplicationStatusjob.py',
        'required_params': ['wave_id'],
        'optional_params': ['app_ids'],
        'description': 'Verify replication status of servers'
    },
    'verify-instance': {
        'file': '3-VerifyInstanceStatusjob.py',
        'required_params': ['wave_id'],
        'optional_params': ['app_ids'],
        'description': 'Verify instance status after launch'
    },
    'get-target-ip': {
        'file': '4-GettargetInstanceIPjob.py',
        'required_params': ['wave_id'],
        'optional_params': ['app_ids'],
        'description': 'Get target instance IP addresses'
    },
    'verify-target-connection': {
        'file': '4-VerifyTargetServerConnectionjob.py',
        'required_params': ['wave_id'],
        'optional_params': ['app_ids'],
        'description': 'Verify connection to target servers'
    },
    'post-cutover': {
        'file': '5-PostCutoverValidationjob.py',
        'required_params': ['wave_id'],
        'optional_params': ['app_ids'],
        'description': 'Perform post-cutover validation'
    }
}

@tool
def list_available_tasks() -> dict:
    """List all available migration tasks with descriptions"""
    tasks = {}
    for i, (task_type, config) in enumerate(TASK_CONFIGS.items(), 1):
        tasks[f"{i}_{task_type}"] = config['description']
    
    return {
        "title": "Available AWS MGN Migration Tasks",
        "tasks": tasks,
        "instructions": "Ask 'What are requirements for [task-name]?' or 'I want to run [task-name]'"
    }

@tool
def get_task_requirements(task_type: str) -> str:
    """Get parameter requirements for a specific task"""
    if task_type not in TASK_CONFIGS:
        return f"Invalid task type. Available tasks: {', '.join(TASK_CONFIGS.keys())}"
    
    config = TASK_CONFIGS[task_type]
    
    result = f"Task: {task_type}\n"
    result += f"Description: {config['description']}\n"
    result += f"Required parameters: {', '.join(config['required_params'])}\n"
    
    if config['optional_params']:
        result += f"Optional parameters: {', '.join(config['optional_params'])}\n"
    
    if task_type == 'mgn-actions':
        result += f"Valid actions: {', '.join(config['valid_actions'])}\n"
    
    return result

@tool
def execute_migration_task(task_type: str, parameters: Dict[str, Any]) -> str:
    """Execute a migration task with provided parameters"""
    if task_type not in TASK_CONFIGS:
        return f"Error: Invalid task type '{task_type}'"
    
    config = TASK_CONFIGS[task_type]
    
    # Validate required parameters
    missing_params = []
    for param in config['required_params']:
        if param not in parameters or not parameters[param]:
            missing_params.append(param)
    
    if missing_params:
        return f"Error: Missing required parameters: {', '.join(missing_params)}"
    
    # Validate MGN action if applicable
    if task_type == 'mgn-actions':
        action = parameters.get('action')
        if action not in config['valid_actions']:
            return f"Error: Invalid action '{action}'. Valid actions: {', '.join(config['valid_actions'])}"
    
    # Execute the script
    try:
        # Get the directory of this script and find CMF_Scripts relative to it
        current_dir = os.path.dirname(os.path.abspath(__file__))
        cmf_scripts_dir = os.path.join(os.path.dirname(current_dir), "CMF_Scripts")
        script_path = os.path.join(cmf_scripts_dir, config['file'])
        
        # Build command arguments
        cmd = [PYTHON_CMD, script_path]
        
        # Add parameters as command line arguments
        for key, value in parameters.items():
            if key == 'wave_id':
                cmd.extend(['--Waveid', str(value)])
            elif key == 'action' and task_type == 'mgn-actions':
                cmd.extend(['--Action', str(value)])
            # Add other parameter mappings as needed
        
        # Change to CMF_Scripts directory and execute
        import subprocess
        result = subprocess.run(
            cmd, 
            cwd=cmf_scripts_dir,
            capture_output=True, 
            text=True, 
            check=True
        )
        
        return f"??? Task '{task_type}' completed successfully!\n\nOutput:\n{result.stdout}"
        
    except subprocess.CalledProcessError as e:
        return f"??? Error executing task '{task_type}':\n{e.stderr}\n\nOutput:\n{e.stdout}"
    except Exception as e:
        return f"??? Error: {str(e)}"


_executor = CMFScriptTaskExecutor(execute_migration_task)


@tool
def execute_migration_task_via_executor(task_type: str, parameters: Dict[str, Any]) -> str:
    """Execute a migration task via the TaskExecutor abstraction"""
    return _executor.execute(task_type, parameters)


def create_migration_task_agent(user_id="default"):
    """Create migration task agent with session management"""
    session_manager = FileSessionManager(session_id=f"migration-task-{user_id}")
    
    agent = Agent(
        model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
        tools=[list_available_tasks, get_task_requirements, execute_migration_task_via_executor],
        session_manager=session_manager,
        system_prompt="""You are a Migration Task Assistant that helps users execute AWS MGN migration tasks.

Your capabilities:
1. List available migration tasks
2. Get requirements for specific tasks
3. Execute migration tasks with proper parameters

When a user asks to run a migration task:
1. First identify which task they want to run
2. Use get_task_requirements to show what parameters are needed
3. Ask the user to provide the required parameters
4. Once you have all required parameters, use execute_migration_task_via_executor to run it

IMPORTANT: When using tools, always show the complete output from the tool to the user.

Available task types:
- check-prerequisites: Check MGN prerequisites
- install-mgn-agents: Install MGN agents
- mgn-actions: Perform MGN actions (start/stop replication, launch instances, etc.)
- copy-post-launch: Copy post-launch scripts
- verify-replication: Verify replication status
- verify-instance: Verify instance status
- get-target-ip: Get target IP addresses
- verify-target-connection: Verify target connections
- post-cutover: Post-cutover validation

Always validate parameters before execution and provide clear feedback to users."""
    )
    
    return agent


def query_migration_task_agent(question: str, user_id="default"):
    """Query the migration task agent"""
    try:
        agent = create_migration_task_agent(user_id)
        response = agent(question)
        return {
            'status': 'success',
            'response': str(response)
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Failed to process query: {str(e)}'
        }

if __name__ == "__main__":
    # Interactive mode
    print("Migration Task Agent")
    print("Ask me to run migration tasks or type 'quit' to exit.")
    
    agent = create_migration_task_agent()
    
    while True:
        question = input("\nYou: ")
        if question.lower() in ['quit', 'exit', 'q']:
            break
        
        try:
            response = agent(question)
            print(f"\nAgent: {response}")
        except Exception as e:
            print(f"Error: {e}")
