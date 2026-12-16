"""In-memory task lifecycle primitives for the local agent runtime."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from threading import RLock
from uuid import uuid4
from typing import Any


class TaskState(str, Enum):
    QUEUED = "queued"
    OBSERVING = "observing"
    PLANNING = "planning"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


_TRANSITIONS = {
    TaskState.QUEUED: {TaskState.OBSERVING, TaskState.CANCELLED, TaskState.FAILED},
    TaskState.OBSERVING: {TaskState.PLANNING, TaskState.CANCELLED, TaskState.FAILED},
    TaskState.PLANNING: {TaskState.AWAITING_APPROVAL, TaskState.CANCELLED, TaskState.FAILED},
    TaskState.AWAITING_APPROVAL: {TaskState.APPROVED, TaskState.CANCELLED},
    TaskState.APPROVED: {TaskState.EXECUTING, TaskState.CANCELLED},
    TaskState.EXECUTING: {TaskState.VERIFYING, TaskState.CANCELLED, TaskState.FAILED},
    TaskState.VERIFYING: {TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.COMPLETED: set(),
    TaskState.CANCELLED: set(),
    TaskState.FAILED: set(),
}


@dataclass
class Task:
    id: str
    prompt: str
    state: TaskState = TaskState.QUEUED
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    plan: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["state"] = self.state.value
        return result


class InvalidTransition(ValueError):
    """Raised when a task attempts an illegal state transition."""


class TaskManager:
    """Thread-safe task registry. Persistence is intentionally not implied."""

    def __init__(self):
        self._tasks: dict[str, Task] = {}
        self._lock = RLock()

    def create(self, prompt: str) -> Task:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Task prompt must be a non-empty string")
        if len(prompt) > 20_000:
            raise ValueError("Task prompt exceeds 20000 characters")
        task = Task(id=str(uuid4()), prompt=prompt.strip())
        with self._lock:
            self._tasks[task.id] = task
        return task

    def get(self, task_id: str) -> Task | None:
        with self._lock:
            return self._tasks.get(task_id)

    def list(self) -> list[Task]:
        with self._lock:
            return sorted(self._tasks.values(), key=lambda task: task.created_at, reverse=True)

    def transition(self, task_id: str, target: TaskState, *,
                   plan: list[dict[str, Any]] | None = None,
                   error: str | None = None) -> Task:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                raise KeyError(task_id)
            if target not in _TRANSITIONS[task.state]:
                raise InvalidTransition(f"Cannot transition task from {task.state.value} to {target.value}")
            task.state = target
            task.updated_at = datetime.now(timezone.utc).isoformat()
            if plan is not None:
                task.plan = plan
            if error is not None:
                task.error = error
            return task
