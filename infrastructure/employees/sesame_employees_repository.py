# infrastructure/employees/sesame_employees_repository.py
from __future__ import annotations

import logging
from typing import Optional

from application.interfaces.employees_port import EmployeesPort
from domain.models.employee import Employee
from infrastructure.http.sesame_http_client import SesameHttpClient


class SesameEmployeesRepository(EmployeesPort):
    """
    Lista empleados desde Sesame.

    Endpoint: GET /core/v3/employees
    """
    EMPLOYEES_PATH = "/core/v3/employees"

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

    def list_employees(self, *, include_inactive: bool = False) -> list[Employee]:
        employees: list[Employee] = []
        page = 1

        while True:
            body = self._client.get_json(
                path=self.EMPLOYEES_PATH,
                params={
                    "page": page,
                    "limit": self._page_limit,
                },
            )
            data = body.get("data") or []
            if not isinstance(data, list) or not data:
                break

            for item in data:
                if not isinstance(item, dict):
                    continue
                emp = Employee.from_dict(item)
                if not include_inactive and emp.status and emp.status != "active":
                    continue
                employees.append(emp)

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

        self._log.info("Empleados listados: %d", len(employees))
        return employees
