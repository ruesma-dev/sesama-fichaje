# application/use_cases/get_vacations_by_employee_year_use_case.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from application.interfaces.employees_port import EmployeesPort
from application.interfaces.vacations_port import VacationsPort
from domain.models.employee import Employee
from domain.models.vacations import EmployeeVacationsYear, VacationDayOff


@dataclass
class GetVacationsByEmployeeYearUseCase:
    """
    Devuelve vacaciones por empleado para un año.
    Si employee_ids está vacío/None => devuelve todos los empleados (con lista vacía si no hay vacaciones).
    """
    employees_port: EmployeesPort
    vacations_port: VacationsPort

    @staticmethod
    def _normalize_ids(employee_ids: Optional[Iterable[str]]) -> list[str]:
        if not employee_ids:
            return []
        normalized = [e.strip() for e in employee_ids if e and e.strip()]
        # Mantener orden estable sin duplicados
        seen: set[str] = set()
        out: list[str] = []
        for emp_id in normalized:
            if emp_id not in seen:
                seen.add(emp_id)
                out.append(emp_id)
        return out

    def execute(
        self,
        *,
        year: int,
        employee_ids: Optional[Iterable[str]] = None,
        include_inactive_employees: bool = False,
    ) -> list[EmployeeVacationsYear]:
        requested_ids = self._normalize_ids(employee_ids)

        # 1) Resolver universo de empleados
        if requested_ids:
            employees = [Employee(id=eid) for eid in requested_ids]
            vacations_filter_ids = requested_ids  # filtramos en API
        else:
            employees = self.employees_port.list_employees(
                include_inactive=include_inactive_employees
            )
            # OJO: para "todos" NO filtramos por employeeIds en API (evita URLs enormes)
            vacations_filter_ids = []

        employees_by_id: dict[str, Employee] = {e.id: e for e in employees}

        # 2) Traer vacaciones del año
        vacations: list[VacationDayOff] = self.vacations_port.list_vacation_day_off(
            year=year,
            employee_ids=vacations_filter_ids or None,
        )

        # 3) Agrupar por empleado
        grouped: dict[str, list[VacationDayOff]] = {e.id: [] for e in employees}

        for v in vacations:
            if not v.employee_id:
                continue

            # Si pediste un subset, descarta lo que no esté
            if requested_ids and v.employee_id not in employees_by_id:
                continue

            # Si el employee venía vacío (porque no listamos empleados), lo añadimos
            if v.employee_id not in grouped:
                employees_by_id[v.employee_id] = v.employee or Employee(id=v.employee_id)
                grouped[v.employee_id] = []

            # Enriquecer datos del empleado si vienen en el payload
            if v.employee:
                current = employees_by_id.get(v.employee_id, Employee(id=v.employee_id))
                employees_by_id[v.employee_id] = Employee(
                    id=current.id,
                    first_name=current.first_name or v.employee.first_name,
                    last_name=current.last_name or v.employee.last_name,
                    email=current.email or v.employee.email,
                    status=current.status or v.employee.status,
                )

            grouped[v.employee_id].append(v)

        # 4) Construir salida
        results: list[EmployeeVacationsYear] = []
        for emp_id, emp in employees_by_id.items():
            days = grouped.get(emp_id, [])
            days.sort(key=lambda d: d.day)
            results.append(
                EmployeeVacationsYear(
                    employee=emp,
                    year=year,
                    days_off=days,
                )
            )

        # Orden estable: por nombre si existe, si no por id
        results.sort(key=lambda r: (r.employee.full_name.lower(), r.employee.id))
        return results
