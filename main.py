# main.py
from __future__ import annotations

import json
import logging

from application.pipelines.vacations_pipeline import build_vacations_pipeline
from application.use_cases.get_vacations_by_employee_year_use_case import (
    GetVacationsByEmployeeYearUseCase,
)
from config.env_loader import load_project_dotenv
from config.settings import ConsumerSettings, SesameApiSettings
from infrastructure.employees.sesame_employees_repository import SesameEmployeesRepository
from infrastructure.http.sesame_http_client import SesameHttpClient
from infrastructure.vacations.sesame_vacations_repository import SesameVacationsRepository
from interface_adapters.controllers.vacations_controller import VacationsController


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def build_controller(
    *,
    consumer: ConsumerSettings,
    sesame_api: SesameApiSettings,
) -> VacationsController:
    logger = logging.getLogger("sesame-vacations-consumer")

    http_client = SesameHttpClient(settings=sesame_api, logger=logger)
    employees_repo = SesameEmployeesRepository(
        http_client=http_client,
        page_limit=consumer.page_limit,
        logger=logger,
    )
    vacations_repo = SesameVacationsRepository(
        http_client=http_client,
        page_limit=consumer.page_limit,
        logger=logger,
    )

    uc = GetVacationsByEmployeeYearUseCase(
        employees_port=employees_repo,
        vacations_port=vacations_repo,
    )

    pipeline = build_vacations_pipeline(uc=uc, logger=logger)

    return VacationsController(pipeline=pipeline, logger=logger)


def main() -> None:
    # 1) Cargar .env lo primero
    load_project_dotenv()

    # 2) Ya puedes leer settings
    consumer = ConsumerSettings.from_env()
    _configure_logging(consumer.log_level)

    sesame_api = SesameApiSettings.from_env()
    logging.getLogger("app").info("Sesame base_url=%s", sesame_api.base_url)

    controller = build_controller(consumer=consumer, sesame_api=sesame_api)

    result = controller.run(
        year=consumer.vacations_year,
        employee_ids=consumer.employee_ids,
        include_inactive_employees=consumer.include_inactive_employees,
    )

    # Ejemplo de salida JSON (útil para integrarlo con el siguiente microservicio/ETL)
    payload = [
        {
            "employee_id": r.employee.id,
            "employee_name": r.employee.full_name,
            "year": r.year,
            "days_off": [d.day.isoformat() for d in r.days_off if d.day],
            "total_seconds": r.total_seconds,
            "total_hours": r.total_hours,
        }
        for r in result
    ]

    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
