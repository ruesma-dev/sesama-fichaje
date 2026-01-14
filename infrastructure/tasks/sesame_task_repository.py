# infrastructure/tasks/sesame_task_repository.py
from __future__ import annotations

import logging
from typing import Optional, List

import requests

from application.interfaces.task_port import TaskPort
from domain.models.task import Task

# Usamos la configuración de la LIBRERÍA sesame_connector
from sesame_connector.config.settings import Settings as SesameSettings


class SesameTaskRepository(TaskPort):
    """
    Implementación REAL de TaskPort que crea tareas en Sesame
    usando la API HTTP de Sesame.

    NOTA IMPORTANTE:
      - La ruta /schedule/v1/tasks ahora MISMO devuelve 404 (route_not_found).
      - Hay que abrir las DevTools del navegador, crear una tarea en Sesame,
        ver qué endpoint POST usa realmente y sustituirlo en TASKS_ENDPOINT.
    """

    # TODO: sustituir cuando sepas la ruta real
    TASKS_ENDPOINT = "/schedule/v1/tasks"

    def __init__(self, settings: Optional[SesameSettings] = None) -> None:
        # Si no nos pasan settings, tiramos de .env usando la Settings de la librería
        self._settings = settings or SesameSettings.from_env()
        self._log = logging.getLogger(self.__class__.__name__)

        # --------- Detectar cómo se llama realmente la URL base en Settings ---------
        if hasattr(self._settings, "base_url"):
            base_url = getattr(self._settings, "base_url")
        elif hasattr(self._settings, "sesame_base_url"):
            base_url = getattr(self._settings, "sesame_base_url")
        elif hasattr(self._settings, "api_base_url"):
            base_url = getattr(self._settings, "api_base_url")
        else:
            raise AttributeError(
                "Settings de sesame_connector no expone ningún atributo de URL conocido "
                "(base_url / sesame_base_url / api_base_url). Revisa sesame_connector.config.settings."
            )

        # --------- Detectar cómo se llama realmente la API key en Settings ---------
        if hasattr(self._settings, "api_key"):
            api_key = getattr(self._settings, "api_key")
        elif hasattr(self._settings, "sesame_api_key"):
            api_key = getattr(self._settings, "sesame_api_key")
        elif hasattr(self._settings, "token"):
            # por si el token viene como 'token'
            api_key = getattr(self._settings, "token")
        else:
            raise AttributeError(
                "Settings de sesame_connector no expone ningún atributo de API key conocido "
                "(api_key / sesame_api_key / token). Revisa sesame_connector.config.settings."
            )

        self._base_url = str(base_url).rstrip("/")
        self._api_key = str(api_key)

        self._log.debug(
            "[SesameTaskRepository] Inicializado con base_url=%s", self._base_url
        )

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def create_task(self, task: Task) -> Task:
        """
        Envía una tarea a Sesame.

        AHORA MISMO:
          - Endpoint configurado en TASKS_ENDPOINT (devuelve 404).
          - No rompemos la ejecución: si es 404, solo lo logueamos.

        Cuando tengas el endpoint real de creación de tareas de Sesame,
        cambia TASKS_ENDPOINT y, si hace falta, el payload.
        """
        import json

        url = f"{self._base_url}{self.TASKS_ENDPOINT}"

        payload = {
            "employeeId": task.employee_id,
            "startsAt": task.start_at.isoformat() if task.start_at else None,
            "description": task.description,
        }

        self._log.info(
            "[SesameTaskRepository] POST %s payload=%s",
            url,
            json.dumps(payload, ensure_ascii=False),
        )

        resp = requests.post(url, headers=self._headers(), json=payload, timeout=10)

        # Si la ruta no existe, lo dejamos en log y NO rompemos el microservicio
        if resp.status_code == 404:
            self._log.error(
                "[SesameTaskRepository] 404 al crear tarea en Sesame. "
                "La ruta %s no existe. Revisa el endpoint real en las DevTools. "
                "Body=%s",
                url,
                resp.text,
            )
            # devolvemos la tarea "como si" se hubiera creado, para no romper el flujo
            return task

        if resp.status_code >= 400:
            self._log.error(
                "[SesameTaskRepository] Error creando tarea en Sesame "
                "(status=%s, body=%s)",
                resp.status_code,
                resp.text,
            )
            resp.raise_for_status()

        # Si la API devolviese datos de la tarea creada, aquí podrías mapearlos a Task.
        return task

    def bulk_create_tasks(self, tasks: List[Task]) -> List[Task]:
        """
        Implementación simple: crea las tareas una a una llamando a create_task.
        """
        created: List[Task] = []
        for t in tasks:
            created.append(self.create_task(t))
        return created
