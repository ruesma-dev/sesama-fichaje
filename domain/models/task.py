# domain/models/task.py
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel


class Task(BaseModel):
    """
    Tarea de negocio que se lanza cuando un empleado ha cumplido su horario diario.
    Independiente de Sesame / BC; un adaptador luego la traducirá donde toque.
    """
    id: Optional[str] = None

    employee_id: str
    start_at: datetime
    description: str

    source: str = "sesame_daily_attendance"
    metadata: Optional[Dict[str, Any]] = None

    model_config = {"extra": "allow"}
