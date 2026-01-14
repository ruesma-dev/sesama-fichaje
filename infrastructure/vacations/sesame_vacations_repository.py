# infrastructure/vacations/sesame_vacations_repository.py
from __future__ import annotations

import logging
from datetime import date
from typing import Iterable, Optional

from application.interfaces.vacations_port import VacationsPort
from domain.models.vacations import VacationDayOff
from infrastructure.http.sesame_http_client import SesameHttpClient


class SesameVacationsRepository(VacationsPort):
    """
    Vacaciones (Vacation Day Off) desde Sesame.

    Endpoint: GET /schedule/v1/vacation-day-off
    """
    VACATION_DAY_OFF_PATH = "/schedule/v1/vacation-day-off"

    def __init__(
        self,
        *,
        http_client: SesameHttpClient,
        page_limit: int = 200,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self._client = http_client
        self._page_limit = page_limit
        self._log = logger or logging.getLogger(self.__class__.__name__)

    @staticmethod
    def _year_range(year: int) -> tuple[str, str]:
        start = date(year, 1, 1).isoformat()
        end = date(year, 12, 31).isoformat()
        return start, end

    @staticmethod
    def _encode_employee_ids(employee_ids: Iterable[str]) -> str:
        # OpenAPI indica explode=false => CSV
        cleaned = [e.strip() for e in employee_ids if e and e.strip()]
        return ",".join(cleaned)

    def list_vacation_day_off(
        self,
        *,
        year: int,
        employee_ids: Optional[Iterable[str]] = None,
    ) -> list[VacationDayOff]:
        from_date, to_date = self._year_range(year)

        vacations: list[VacationDayOff] = []
        page = 1

        while True:
            params = {
                "from": from_date,
                "to": to_date,
                "page": page,
                "limit": self._page_limit,
            }
            if employee_ids:
                params["employeeIds"] = self._encode_employee_ids(employee_ids)

            body = self._client.get_json(
                path=self.VACATION_DAY_OFF_PATH,
                params=params,
            )

            data = body.get("data") or []
            if not isinstance(data, list) or not data:
                break

            for item in data:
                if isinstance(item, dict):
                    vacations.append(VacationDayOff.from_dict(item))

            meta = body.get("meta") or {}
            current_page = meta.get("currentPage")
            last_page = meta.get("lastPage")

            if isinstance(current_page, int) and isinstance(last_page, int):
                if current_page >= last_page:
                    break
            else:
                if len(data) < self._page_limit:
                    break

            page += 1

        self._log.info(
            "Vacation day off listados: %d (año=%s, filtro_ids=%s)",
            len(vacations),
            year,
            "sí" if employee_ids else "no",
        )
        return vacations
