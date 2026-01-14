# application/pipelines/vacations_pipeline.py
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from application.pipelines.pipeline import Pipeline, PipelineStep
from application.use_cases.get_vacations_by_employee_year_use_case import (
    GetVacationsByEmployeeYearUseCase,
)
from domain.models.vacations import EmployeeVacationsYear


@dataclass
class VacationsPipelineContext:
    year: int
    employee_ids: list[str] = field(default_factory=list)
    include_inactive_employees: bool = False

    result: list[EmployeeVacationsYear] = field(default_factory=list)


class FetchVacationsStep(PipelineStep[VacationsPipelineContext]):
    def __init__(self, uc: GetVacationsByEmployeeYearUseCase) -> None:
        self._uc = uc

    def run(self, ctx: VacationsPipelineContext) -> VacationsPipelineContext:
        ctx.result = self._uc.execute(
            year=ctx.year,
            employee_ids=ctx.employee_ids,
            include_inactive_employees=ctx.include_inactive_employees,
        )
        return ctx


class LogSummaryStep(PipelineStep[VacationsPipelineContext]):
    def __init__(self, logger: logging.Logger) -> None:
        self._log = logger

    def run(self, ctx: VacationsPipelineContext) -> VacationsPipelineContext:
        employees_count = len(ctx.result)
        total_days_off = sum(len(r.days_off) for r in ctx.result)
        self._log.info(
            "Vacaciones %s: empleados=%d, días_off=%d",
            ctx.year,
            employees_count,
            total_days_off,
        )
        return ctx


def build_vacations_pipeline(
    *,
    uc: GetVacationsByEmployeeYearUseCase,
    logger: logging.Logger,
) -> Pipeline[VacationsPipelineContext]:
    return Pipeline(
        steps=[
            FetchVacationsStep(uc),
            LogSummaryStep(logger),
        ]
    )
