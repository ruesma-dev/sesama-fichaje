from __future__ import annotations

import logging
from datetime import date
from typing import Optional

from sesame_connector import SesameClient

from application.use_cases.task_from_attendance_use_cases import TaskFromAttendanceUseCases
from domain.models.daily_attendance import DailyAttendanceStatus, DailyClosedEntry
from domain.models.task import Task


class DailyAttendanceController:
    """
    Controller de alto nivel que replica la lógica de tu main:

      - Pide a Sesame (vía SesameClient.execute) el estado diario de fichajes.
      - Construye un modelo de dominio DailyAttendanceStatus.
      - Loguea el resumen:
          Abiertos/Cerrados/Sin fichajes,
          Cerrados que cumplen / no cumplen horario,
          Detalle de cada empleado.
      - Invoca el caso de uso de tareas para los que han cumplido horario.
    """

    def __init__(
        self,
        sesame_client: SesameClient,
        task_uc: TaskFromAttendanceUseCases,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self._client = sesame_client
        self._task_uc = task_uc
        self._log = logger or logging.getLogger(self.__class__.__name__)

    @staticmethod
    def _format_emp_short_closed(e: DailyClosedEntry) -> str:
        emp_id = e.employee_id or "?"
        name = (e.employee_name or "(sin nombre)").strip()
        email = e.email or ""
        return f"[{emp_id}] {name} <{email}>"

    def run_for_date(
        self,
        *,
        date_str: Optional[str] = None,
        employee_ids: Optional[list[str]] = None,
    ) -> dict:
        """
        Ejecuta el flujo completo para una fecha:

          - Consulta Sesame.
          - Construye DailyAttendanceStatus.
          - Loguea el resumen (igual que tu main).
          - Crea tareas para los que cumplen horario.

        Si `employee_ids` viene informado y no está vacío:
          - Se filtra el cálculo solo a esos empleados.
        Si es None o lista vacía:
          - Se ejecuta para todos los empleados activos.

        Devuelve un dict con:
          {
            "status": DailyAttendanceStatus,
            "created_tasks": List[Task]
          }
        """
        if not date_str:
            date_str = date.today().isoformat()

        self._log.info(
            "Consultando estado de fichajes y cumplimiento horario para %s (employee_ids=%s)...",
            date_str,
            employee_ids,
        )

        payload = {"date": date_str}
        # Sólo añadimos employee_ids si viene una lista no vacía
        if employee_ids:
            payload["employee_ids"] = employee_ids

        # Llamada a la librería sesame-api, igual que hacías en main
        raw_response = self._client.execute("work_entries.status_today_all_employees", payload)

        # Convertimos la respuesta cruda en nuestro modelo de dominio
        status = DailyAttendanceStatus.from_response(date_str=date_str, response=raw_response)

        open_list = status.open
        closed_list = status.closed
        no_entries_list = status.no_entries

        self._log.info("Resumen %s:", date_str)
        self._log.info(" - Abiertos: %d", len(open_list))
        self._log.info(" - Cerrados: %d", len(closed_list))
        self._log.info(" - Sin fichajes: %d", len(no_entries_list))
        self._log.info(" - Cerrados que CUMPLEN horario: %s", status.closed_met_schedule_count)
        self._log.info(" - Cerrados que NO cumplen horario: %s", status.closed_not_met_schedule_count)

        self._log.info("Empleados con fichaje CERRADO que CUMPLEN o SUPERAN su horario:")
        for e in closed_list:
            if e.met_schedule is True:
                self._log.info(
                    "  - %s | worked=%s h  to_work=%s h  diff=%s s",
                    self._format_emp_short_closed(e),
                    e.hours_worked,
                    e.hours_to_work,
                    e.seconds_diff,
                )

        self._log.info("Empleados con fichaje CERRADO que NO han cumplido horario (les faltan horas):")
        for e in closed_list:
            if e.met_schedule is False:
                self._log.info(
                    "  - %s | worked=%s h  to_work=%s h  missing=%s h",
                    self._format_emp_short_closed(e),
                    e.hours_worked,
                    e.hours_to_work,
                    e.hours_missing,
                )

        # Caso de uso: crear tareas para los que cumplen horario
        created_tasks: list[Task] = self._task_uc.create_tasks_from_status(status)

        self._log.info("Tareas creadas para %s: %d", date_str, len(created_tasks))

        return {
            "status": status,
            "created_tasks": created_tasks,
        }
