from abc import ABC, abstractmethod


class DeploymentRunner(ABC):
    @abstractmethod
    def generate(self) -> int:
        ...

    @abstractmethod
    def deploy(self) -> int:
        ...

    @abstractmethod
    def update_assessment(self) -> int:
        ...


class TaskExecutor(ABC):
    @abstractmethod
    def execute(self, task_type: str, parameters: dict) -> str:
        ...
