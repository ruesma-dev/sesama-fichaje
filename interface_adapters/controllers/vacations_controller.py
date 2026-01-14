# interface_adapters/controllers/vacations_controller.py
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from typing import Optional

from application.pipelines.pipeline import Pipeline
from application.pipelines.vacations_pipeline import VacationsPipelineContext
from domain.models.vacations import EmployeeVacationsYear


@dataclass
class VacationsController:
    pipeline: Pipeline[VacationsPipelineContext]
    logger: logging.Logger

    def run(
        self,
        *,
        year: Optional[int] = None,
        employee_ids: Optional[list[str]] = None,
        include_inactive_employees: bool = False,
    ) -> list[EmployeeVacationsYear]:
        if year is None:
            year = date.today().year

        ctx = VacationsPipelineContext(
            year=year,
            employee_ids=employee_ids or [],
            include_inactive_employees=include_inactive_employees,
        )
        ctx = self.pipeline.run(ctx)
        return ctx.result
