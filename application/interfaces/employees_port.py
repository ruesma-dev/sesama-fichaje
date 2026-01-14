# application/interfaces/employees_port.py
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from domain.models.employee import Employee


class EmployeesPort(ABC):
    @abstractmethod
    def list_employees(
        self,
        *,
        include_inactive: bool = False,
    ) -> list[Employee]:
        raise NotImplementedError
