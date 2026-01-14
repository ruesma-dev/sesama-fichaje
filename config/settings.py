# config/settings.py
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


def _parse_csv(raw: Optional[str]) -> list[str]:
    if not raw:
        return []
    parts = [p.strip() for p in raw.split(",")]
    return [p for p in parts if p]


def _parse_int(raw: Optional[str], default: int) -> int:
    if raw is None:
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        return default


def _parse_bool(raw: Optional[str], default: bool = False) -> bool:
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class ConsumerSettings:
    """
    Config del microservicio (no de Sesame).

    - employee_ids: si está vacío => "todos los empleados"
    - vacations_year: año objetivo
    """
    log_level: str = "INFO"
    employee_ids: list[str] = field(default_factory=list)
    vacations_year: int = date.today().year

    include_inactive_employees: bool = False
    page_limit: int = 200

    @classmethod
    def from_env(cls) -> "ConsumerSettings":
        log_level = (os.getenv("CONSUMER_LOG_LEVEL") or "INFO").strip() or "INFO"
        employee_ids = _parse_csv(os.getenv("CONSUMER_EMPLOYEE_IDS"))
        vacations_year = _parse_int(os.getenv("VACATIONS_YEAR"), date.today().year)

        include_inactive = _parse_bool(
            os.getenv("VACATIONS_INCLUDE_INACTIVE_EMPLOYEES"),
            default=False,
        )
        page_limit = _parse_int(os.getenv("SESAME_PAGE_LIMIT"), 200)

        return cls(
            log_level=log_level,
            employee_ids=employee_ids,
            vacations_year=vacations_year,
            include_inactive_employees=include_inactive,
            page_limit=page_limit,
        )


@dataclass(frozen=True)
class SesameApiSettings:
    """
    Settings de conexión a Sesame (desde .env).
    """
    base_url: str
    api_key: str
    auth_scheme: str = "Bearer"
    timeout_seconds: int = 30

    @classmethod
    def from_env(cls) -> "SesameApiSettings":
        base_url = (os.getenv("SESAME_BASE_URL") or "").strip().rstrip("/")
        if not base_url:
            base_url = "https://api-eu4.sesametime.com"

        api_key = (os.getenv("SESAME_API_KEY") or "").strip()
        if not api_key:
            raise RuntimeError("Falta SESAME_API_KEY en el entorno (.env).")

        auth_scheme = (os.getenv("SESAME_AUTH_SCHEME") or "Bearer").strip() or "Bearer"
        timeout_seconds = _parse_int(os.getenv("REQUEST_TIMEOUT_SECONDS"), 30)

        return cls(
            base_url=base_url,
            api_key=api_key,
            auth_scheme=auth_scheme,
            timeout_seconds=timeout_seconds,
        )
