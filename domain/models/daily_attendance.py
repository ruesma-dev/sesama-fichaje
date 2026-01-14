# domain/models/daily_attendance.py
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, List, Optional


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        # Acepta ISO 8601; si falla, devolvemos None sin romper
        return datetime.fromisoformat(value)
    except Exception:
        return None


# ─────────────────────────────
# Filas "open", "closed", "no_entries"
# ─────────────────────────────

@dataclass
class DailyOpenEntry:
    employee_id: Optional[str]
    employee_name: Optional[str]
    email: Optional[str]
    last_in_at: Optional[datetime]
    last_in_office_id: Optional[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DailyOpenEntry":
        return cls(
            employee_id=data.get("employee_id"),
            employee_name=data.get("employee_name"),
            email=data.get("email"),
            last_in_at=_parse_dt(data.get("last_in_at")),
            last_in_office_id=data.get("last_in_office_id"),
        )


@dataclass
class DailyClosedEntry:
    employee_id: Optional[str]
    employee_name: Optional[str]
    email: Optional[str]

    in_at: Optional[datetime]
    out_at: Optional[datetime]
    in_office_id: Optional[str]
    out_office_id: Optional[str]

    seconds_worked: int
    seconds_to_work: Optional[int]
    seconds_diff: Optional[int]
    met_schedule: Optional[bool]
    missing_seconds: Optional[int]

    hours_worked: float
    hours_to_work: Optional[float]
    hours_missing: Optional[float]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DailyClosedEntry":
        return cls(
            employee_id=data.get("employee_id"),
            employee_name=data.get("employee_name"),
            email=data.get("email"),

            in_at=_parse_dt(data.get("in_at")),
            out_at=_parse_dt(data.get("out_at")),
            in_office_id=data.get("in_office_id"),
            out_office_id=data.get("out_office_id"),

            seconds_worked=int(data.get("seconds_worked") or 0),
            seconds_to_work=(
                int(data["seconds_to_work"])
                if data.get("seconds_to_work") is not None
                else None
            ),
            seconds_diff=(
                int(data["seconds_diff"])
                if data.get("seconds_diff") is not None
                else None
            ),
            met_schedule=data.get("met_schedule"),
            missing_seconds=(
                int(data["missing_seconds"])
                if data.get("missing_seconds") is not None
                else None
            ),

            hours_worked=float(data.get("hours_worked") or 0.0),
            hours_to_work=(
                float(data["hours_to_work"])
                if data.get("hours_to_work") is not None
                else None
            ),
            hours_missing=(
                float(data["hours_missing"])
                if data.get("hours_missing") is not None
                else None
            ),
        )


@dataclass
class DailyNoEntry:
    employee_id: Optional[str]
    employee_name: Optional[str]
    email: Optional[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DailyNoEntry":
        return cls(
            employee_id=data.get("employee_id"),
            employee_name=data.get("employee_name"),
            email=data.get("email"),
        )


# ─────────────────────────────
# Agregado de estado diario
# ─────────────────────────────

@dataclass
class DailyAttendanceStatus:
    date: str
    open: List[DailyOpenEntry]
    closed: List[DailyClosedEntry]
    no_entries: List[DailyNoEntry]
    closed_met_schedule_count: int
    closed_not_met_schedule_count: int

    @classmethod
    def from_response(cls, *, date_str: str, response: dict[str, Any]) -> "DailyAttendanceStatus":
        """
        Construye el modelo a partir de la respuesta JSON de:
          SesameClient.execute("work_entries.status_today_all_employees", payload)
        """
        data = response.get("data") or {}
        meta = response.get("meta") or {}

        raw_open = data.get("open") or []
        raw_closed = data.get("closed") or []
        raw_no_entries = data.get("no_entries") or []




        open_list = [DailyOpenEntry.from_dict(d) for d in raw_open]
        closed_list = [DailyClosedEntry.from_dict(d) for d in raw_closed]
        no_entries_list = [DailyNoEntry.from_dict(d) for d in raw_no_entries]

        return cls(
            date=date_str,
            open=open_list,
            closed=closed_list,
            no_entries=no_entries_list,
            closed_met_schedule_count=int(meta.get("closed_met_schedule_count") or 0),
            closed_not_met_schedule_count=int(meta.get("closed_not_met_schedule_count") or 0),
        )
