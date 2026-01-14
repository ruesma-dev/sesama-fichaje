# infrastructure/tasks/dummy_task_repository.py
from __future__ import annotations

import logging
from typing import Iterable, List

from application.interfaces.task_port import TaskPort
from domain.models.task import Task


class DummyTaskRepository(TaskPort):
    """
    Implementación de TaskPort que sólo escribe en el log.
    Ideal para pruebas mientras defines la integración real (BC, PostgreSQL, etc.).
    """

    def __init__(self) -> None:
        self._log = logging.getLogger(self.__class__.__name__)

    def create_task(self, task: Task) -> Task:
        self._log.info(
            "[DummyTaskRepository] Crear tarea: employee_id=%s start_at=%s desc=%s",
            task.employee_id,
            task.start_at.isoformat(),
            task.description,
        )
        if task.id is None:
            task.id = f"dummy-{task.employee_id}-{int(task.start_at.timestamp())}"
        return task

    def bulk_create_tasks(self, tasks: Iterable[Task]) -> List[Task]:
        created: List[Task] = []
        for t in tasks:
            created.append(self.create_task(t))
        return created
