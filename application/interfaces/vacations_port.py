# application/interfaces/vacations_port.py
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable, Optional

from domain.models.vacations import VacationDayOff


class VacationsPort(ABC):
    @abstractmethod
    def list_vacation_day_off(
        self,
        *,
        year: int,
        employee_ids: Optional[Iterable[str]] = None,
    ) -> list[VacationDayOff]:
        raise NotImplementedError
