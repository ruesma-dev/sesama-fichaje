# domain/models/vacations.py
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional

from domain.models.employee import Employee


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


@dataclass(frozen=True)
class VacationDayOff:
    id: str
    employee_id: str
    day: date
    seconds: int

    calendar_id: Optional[str] = None
    calendar_year: Optional[int] = None

    employee: Optional[Employee] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VacationDayOff":
        emp_data = data.get("employee") or {}
        employee = None
        employee_id = str(emp_data.get("id") or data.get("employeeId") or "")

        if isinstance(emp_data, dict) and emp_data.get("id"):
            employee = Employee.from_dict(emp_data)

        cal = data.get("calendar") or {}
        cal_id = cal.get("id") if isinstance(cal, dict) else None
        cal_year = cal.get("year") if isinstance(cal, dict) else None

        parsed_day = _parse_date(data.get("date"))
        if parsed_day is None:
            # si viniese raro, no queremos romper:
            parsed_day = date.min

        return cls(
            id=str(data.get("id") or ""),
            employee_id=employee_id,
            day=parsed_day,
            seconds=int(data.get("seconds") or 0),
            calendar_id=str(cal_id) if cal_id else None,
            calendar_year=int(cal_year) if cal_year is not None else None,
            employee=employee,
        )


@dataclass
class EmployeeVacationsYear:
    employee: Employee
    year: int
    days_off: list[VacationDayOff] = field(default_factory=list)

    @property
    def total_seconds(self) -> int:
        return sum(d.seconds for d in self.days_off)

    @property
    def total_hours(self) -> float:
        return self.total_seconds / 3600.0
