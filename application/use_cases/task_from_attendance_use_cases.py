# application/use_cases/task_from_attendance_use_cases.py
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Iterable, Set

from application.interfaces.task_port import TaskPort
from domain.models.daily_attendance import DailyAttendanceStatus, DailyClosedEntry
from domain.models.task import Task


@dataclass
class TaskFromAttendanceUseCases:
    """
    Caso de uso: a partir de un DailyAttendanceStatus,
    crear tareas para los empleados que HAN CUMPLIDO su horario.
    """

    task_port: TaskPort

    @staticmethod
    def _build_task_from_closed_entry(entry: DailyClosedEntry) -> Optional[Task]:
        """
        Construye una Task a partir de un fichaje cerrado que cumple horario.
        """
        if not entry.employee_id:
            return None
        if not entry.out_at:
            return None

        # start_at = hora de salida del último fichaje de trabajo
        start_at: datetime = entry.out_at

        desc = (
            f"Tarea auto-generada tras cumplir su horario el {entry.date} "
            f"(trabajadas={entry.hours_worked}h, objetivo={entry.hours_to_work}h)"
        )

        return Task(
            employee_id=entry.employee_id,
            start_at=start_at,
            description=desc,
        )

    @staticmethod
    def _normalize_ids(employee_ids: Optional[Iterable[str]]) -> Optional[Set[str]]:
        if not employee_ids:
            return None
        return {e.strip() for e in employee_ids if e and e.strip()}

    def create_tasks_from_status(
        self,
        status: DailyAttendanceStatus,
        employee_ids: Optional[Iterable[str]] = None,
    ) -> List[Task]:
        """
        Crea tareas SOLO para:
          - empleados cuyo fichaje está cerrado,
          - han cumplido o superado horario,
          - y (si se pasa employee_ids) su id está en esa lista.
        """
        allowed_ids = self._normalize_ids(employee_ids)

        tasks_to_create: List[Task] = []

        for entry in status.closed:
            # 1) Cumplir horario
            if entry.met_schedule is not True:
                continue

            # 2) Filtrar por lista de IDs si viene
            if allowed_ids is not None and entry.employee_id not in allowed_ids:
                continue

            task = self._build_task_from_closed_entry(entry)
            if task:
                tasks_to_create.append(task)

        if not tasks_to_create:
            return []

        # Mandamos todas a la implementación real (SesameTaskRepository)
        return self._task_port.bulk_create_tasks(tasks_to_create)
