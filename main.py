# main.py
from __future__ import annotations

import logging
from datetime import date

from sesame_connector import SesameClient  # Cliente de la librería sesame-api

from config.settings import ConsumerSettings
from application.use_cases.task_from_attendance_use_cases import TaskFromAttendanceUseCases
from infrastructure.tasks.sesame_task_repository import SesameTaskRepository
from interface_adapters.controllers.daily_attendance_controller import DailyAttendanceController


# 👇 Lista de empleados a los que aplicar el proceso
#    Si la lista está vacía, se aplicaría a todos los empleados activos.
EMPLOYEE_IDS = [
    "9b58696a-d0d1-4294-b592-2f79a5436c77",
]


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def build_controller() -> DailyAttendanceController:
    # Cliente Sesame (viene de la librería sesame-api / sesame_connector)
    sesame_client = SesameClient.from_env()

    # Repositorio de tareas REAL contra Sesame
    tasks_repo = SesameTaskRepository()

    # Caso de uso para crear tareas en base al resumen de asistencia
    task_uc = TaskFromAttendanceUseCases(task_port=tasks_repo)

    controller = DailyAttendanceController(
        sesame_client=sesame_client,
        task_uc=task_uc,
        logger=logging.getLogger("sesame-consumer"),
    )
    return controller


def main() -> None:
    settings = ConsumerSettings.from_env()
    _configure_logging(settings.log_level)

    log = logging.getLogger("sesame-consumer")
    log.info("Arrancando microservicio sesame-consumer...")

    controller = build_controller()
    today_str = date.today().isoformat()

    result = controller.run_for_date(
        date_str=today_str,
        employee_ids=EMPLOYEE_IDS,
    )

    created_tasks = result.get("created_tasks") or []
    log.info(
        "Total tareas creadas hoy (%s) para employee_ids=%s: %d",
        today_str,
        EMPLOYEE_IDS,
        len(created_tasks),
    )

    log.info("Ejecución finalizada.")


if __name__ == "__main__":
    main()
