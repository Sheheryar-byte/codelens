"""
In-memory task store for tracking long-running parse/index jobs.
Each task has an ID, status, progress (0-100), and optional error message.
"""
import uuid
from typing import Dict, Optional
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class Task:
    def __init__(self, repo_id: str):
        self.task_id: str = str(uuid.uuid4())
        self.repo_id: str = repo_id
        self.status: TaskStatus = TaskStatus.PENDING
        self.progress: int = 0
        self.message: str = "Queued"
        self.error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "repo_id": self.repo_id,
            "status": self.status,
            "progress": self.progress,
            "message": self.message,
            "error": self.error,
        }


class TaskStore:
    def __init__(self):
        self._tasks: Dict[str, Task] = {}

    def create(self, repo_id: str) -> Task:
        task = Task(repo_id)
        self._tasks[task.task_id] = task
        return task

    def get(self, task_id: str) -> Optional[Task]:
        return self._tasks.get(task_id)

    def update(
        self,
        task_id: str,
        *,
        status: Optional[TaskStatus] = None,
        progress: Optional[int] = None,
        message: Optional[str] = None,
        error: Optional[str] = None,
    ) -> Optional[Task]:
        task = self._tasks.get(task_id)
        if not task:
            return None
        if status is not None:
            task.status = status
        if progress is not None:
            task.progress = progress
        if message is not None:
            task.message = message
        if error is not None:
            task.error = error
        return task


# Singleton shared across the app
task_store = TaskStore()
