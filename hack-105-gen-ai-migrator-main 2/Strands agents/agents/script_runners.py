import os
import subprocess
import sys

from services import DeploymentRunner, TaskExecutor

PYTHON_CMD = os.getenv("PYTHON_CMD", sys.executable or "python")


class ScriptDeploymentRunner(DeploymentRunner):
    def __init__(self, python_cmd: str = PYTHON_CMD):
        self._python_cmd = python_cmd

    def generate(self) -> int:
        return subprocess.run([self._python_cmd, "generate_terraform_only.py"]).returncode

    def deploy(self) -> int:
        return subprocess.run([self._python_cmd, "terraform_deploy_agent.py"]).returncode

    def update_assessment(self) -> int:
        return subprocess.run([self._python_cmd, "update_assessment_fixed.py"]).returncode


class CMFScriptTaskExecutor(TaskExecutor):
    def __init__(self, execute_fn):
        self._execute_fn = execute_fn

    def execute(self, task_type: str, parameters: dict) -> str:
        return self._execute_fn(task_type, parameters)
