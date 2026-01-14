# application/interfaces/task_port.py
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable, List

from domain.models.task import Task


class TaskPort(ABC):
    """
    Puerto de aplicación para trabajar con tareas.

    Una implementación concreta podrá:
      - crear tareas en Business Central
      - guardar en PostgreSQL
      - publicar a una cola, etc.
    """

    @abstractmethod
    def create_task(self, task: Task) -> Task:
        raise NotImplementedError

    @abstractmethod
    def bulk_create_tasks(self, tasks: Iterable[Task]) -> List[Task]:
        raise NotImplementedError
