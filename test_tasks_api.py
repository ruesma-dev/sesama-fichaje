# test_tasks_api.py
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional

import requests

from sesame_connector import SesameClient
from sesame_connector.config.settings import Settings

# ─────────────────────────────────────────────────────────────
# CONFIGURACIÓN
# ─────────────────────────────────────────────────────────────

# Employee al que queremos asignar la tarea
EMPLOYEE_ID: str = "9b58696a-d0d1-4294-b592-2f79a5436c77"

# CompanyId de Ruesma (sacado de print_companies.py)
COMPANY_ID_OVERRIDE: Optional[str] = "602fa91b-f0f4-4619-9181-eeb0cd2906c0"

# Si lo dejas a None, intentará resolver el projectId automáticamente
PROJECT_ID_OVERRIDE: Optional[str] = None

LOG_LEVEL = logging.INFO


# ─────────────────────────────────────────────────────────────
# MODELOS SIMPLES PARA LOG/DEPURACIÓN
# ─────────────────────────────────────────────────────────────

@dataclass
class Project:
    id: str
    name: Optional[str] = None


@dataclass
class PlannedTask:
    id: str
    description: Optional[str] = None
    project_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None


# ─────────────────────────────────────────────────────────────
# HELPERS GENERALES
# ─────────────────────────────────────────────────────────────

def build_settings() -> Settings:
    """
    Cargamos Settings desde la librería sesame_connector.
    """
    logging.info("Cargando Settings desde sesame_connector.config.settings.Settings...")
    return Settings.from_env()

def resolve_base_url(settings: Settings) -> str:
    """
    Intenta obtener el base_url de distintos sitios:

      1) Atributos de Settings: base_url, sesame_base_url, api_base_url
      2) Variables de entorno: SESAME_BASE_URL, API_BASE_URL
      3) Fallback: https://api-eu4.sesametime.com
    """
    # 1) Atributos de Settings
    for attr in ("base_url", "sesame_base_url", "api_base_url"):
        if hasattr(settings, attr):
            val = getattr(settings, attr)
            if val:
                url = str(val).rstrip("/")
                logging.info("Usando base_url desde Settings.%s = %s", attr, url)
                return url

    # 2) Variables de entorno
    for env_name in ("SESAME_BASE_URL", "API_BASE_URL"):
        val = os.getenv(env_name)
        if val:
            url = val.rstrip("/")
            logging.info("Usando base_url desde env %s = %s", env_name, url)
            return url

    # 3) Fallback conocido (tu entorno actual)
    fallback = "https://api-eu4.sesametime.com"
    logging.warning(
        "No se encontró base_url en Settings ni en el entorno. "
        "Usando fallback %s",
        fallback,
    )
    return fallback

def build_headers(settings: Settings) -> Dict[str, str]:
    """
    Construye cabeceras HTTP estándar para la API de Sesame.
    """
    token = getattr(settings, "api_token", None) or getattr(settings, "token", None)
    if not token:
        raise RuntimeError("No encuentro api_token/token en Settings (sesame_connector.config.settings.Settings).")

    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


def resolve_company_id(settings: Settings) -> str:
    """
    Determina el companyId siguiendo este orden:

      1) Constante COMPANY_ID_OVERRIDE (si está rellena).
      2) Atributos en Settings: company_id / sesame_company_id / companyId.
      3) Llamada a SesameClient.execute('token.info') y lectura de:
           - parsed_company.id
           - raw_response.data.company.id

      Si no lo encuentra en ningún sitio → lanza RuntimeError.
    """
    # 1) Override explícito
    if COMPANY_ID_OVERRIDE:
        logging.info("Usando COMPANY_ID_OVERRIDE=%s", COMPANY_ID_OVERRIDE)
        return COMPANY_ID_OVERRIDE

    # 2) Campos en Settings
    candidate_fields = ("company_id", "sesame_company_id", "companyId")
    for field_name in candidate_fields:
        if hasattr(settings, field_name):
            value = getattr(settings, field_name)
            if value:
                logging.info("Usando companyId desde Settings.%s=%s", field_name, value)
                return value

    # 3) Fallback: token.info de la propia librería SesameClient
    logging.info("No encuentro companyId en Settings; probando a obtenerlo vía token.info...")
    client = SesameClient.from_env()
    info = client.execute("token.info", {})

    # Estructura según la salida de print_companies.py
    # {
    #   "base_url": "...",
    #   "auth_scheme": "...",
    #   "token_masked": "...",
    #   "parsed_company": { "id": "...", "name": "...", ... },
    #   "raw_response": {
    #       "data": { "company": { "id": "...", ... } },
    #       "meta": { ... }
    #   }
    # }

    if isinstance(info, dict):
        parsed_company = info.get("parsed_company")
        if isinstance(parsed_company, dict):
            cid = parsed_company.get("id")
            if cid:
                logging.info("Usando companyId desde token.info.parsed_company.id=%s", cid)
                return cid

        raw = info.get("raw_response") or {}
        if isinstance(raw, dict):
            data = raw.get("data") or {}
            if isinstance(data, dict):
                company = data.get("company") or {}
                if isinstance(company, dict):
                    cid = company.get("id")
                    if cid:
                        logging.info("Usando companyId desde token.info.raw_response.data.company.id=%s", cid)
                        return cid

    raise RuntimeError(
        "No encuentro companyId ni en Settings ni en token.info. "
        "Rellena COMPANY_ID_OVERRIDE en test_tasks_api.py."
    )


def resolve_project_id(base_url: str, headers: Dict[str, str], company_id: str) -> str:
    """
    Devuelve un projectId. Si PROJECT_ID_OVERRIDE está relleno, usa ese.
    Si no, hace un GET /project/v1/projects?id={company_id}&limit=1
    y coge el primer proyecto que devuelva.
    """
    if PROJECT_ID_OVERRIDE:
        logging.info("Usando PROJECT_ID_OVERRIDE=%s", PROJECT_ID_OVERRIDE)
        return PROJECT_ID_OVERRIDE

    logging.info("Buscando primer proyecto de la compañía companyId=%s ...", company_id)

    url = f"{base_url}/project/v1/projects"
    params = {
        "id": company_id,
        "limit": 1,
        "page": 1,
    }

    resp = requests.get(url, headers=headers, params=params, timeout=30)
    logging.info("GET %s -> %s", resp.url, resp.status_code)

    resp.raise_for_status()
    body = resp.json()

    data = body.get("data") or []
    if not data:
        raise RuntimeError(f"No se han encontrado proyectos para companyId={company_id}")

    first = data[0]
    project_id = first.get("id")
    name = first.get("name")

    if not project_id:
        raise RuntimeError("El primer proyecto devuelto no tiene 'id'.")

    logging.info("Usando projectId=%s (name=%r)", project_id, name)
    return project_id


def list_planned_tasks_for_project(
    base_url: str,
    headers: Dict[str, str],
    project_id: str,
) -> List[PlannedTask]:
    """
    Lista las planned-tasks de un proyecto (sin filtros de fecha para simplificar).
    """
    url = f"{base_url}/project/v1/planned-tasks"
    params = {
        "projectIds[]": project_id,  # muchas APIs de Sesame aceptan projectIds[]=...
        "limit": 50,
        "page": 1,
    }

    resp = requests.get(url, headers=headers, params=params, timeout=30)
    logging.info("GET %s -> %s", resp.url, resp.status_code)
    resp.raise_for_status()

    body = resp.json()
    data = body.get("data") or []

    tasks: List[PlannedTask] = []
    for item in data:
        tasks.append(
            PlannedTask(
                id=item.get("id"),
                description=item.get("description"),
                project_id=item.get("projectId"),
                start_date=item.get("startDate"),
                end_date=item.get("endDate"),
                start_time=item.get("startTime"),
                end_time=item.get("endTime"),
            )
        )
    return tasks


def create_planned_task_for_project(
    base_url: str,
    headers: Dict[str, str],
    project_id: str,
    description: str,
    start_date: str,
    end_date: str,
    start_time: str,
    end_time: str,
) -> PlannedTask:
    """
    Crea una planned task sencilla para un proyecto.
    """
    url = f"{base_url}/project/v1/planned-tasks"
    payload = {
        "description": description,
        "projectId": project_id,
        "startDate": start_date,
        "endDate": end_date,
        "startTime": start_time,
        "endTime": end_time,
        # No ponemos tagIds ni nada más para simplificar el ejemplo.
    }

    logging.info("POST %s payload=%s", url, json.dumps(payload, ensure_ascii=False))
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    logging.info("POST %s -> %s", url, resp.status_code)
    resp.raise_for_status()

    body = resp.json()
    # Según doc: { "id": "..." } ó { "data": { "id": "..." } }
    task_id = body.get("id")
    if not task_id and isinstance(body.get("data"), dict):
        task_id = body["data"].get("id")

    if not task_id:
        raise RuntimeError(f"No se pudo extraer el id de la planned task de la respuesta: {body!r}")

    logging.info("PlannedTask creada id=%s", task_id)
    return PlannedTask(
        id=task_id,
        description=description,
        project_id=project_id,
        start_date=start_date,
        end_date=end_date,
        start_time=start_time,
        end_time=end_time,
    )


def assign_employee_to_planned_task(
    base_url: str,
    headers: Dict[str, str],
    planned_task_id: str,
    employee_id: str,
) -> str:
    """
    Crea una assignation employee→plannedTask.
    """
    url = f"{base_url}/project/v1/planned-tasks-assignations"
    payload = {
        "plannedTaskId": planned_task_id,
        "entityReference": {
            "id": employee_id,
            "type": "employee",
        },
    }

    logging.info("POST %s payload=%s", url, json.dumps(payload, ensure_ascii=False))
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    logging.info("POST %s -> %s", url, resp.status_code)
    resp.raise_for_status()

    body = resp.json()
    assign_id = body.get("id") or body.get("data", {}).get("id")
    if not assign_id:
        raise RuntimeError(f"No se pudo extraer el id de la assignation de la respuesta: {body!r}")

    logging.info("Assignation creada id=%s", assign_id)
    return assign_id


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────

def main() -> None:
    logging.basicConfig(
        level=LOG_LEVEL,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    log = logging.getLogger("test-tasks-api")

    # 1) Settings (base_url, token)
    settings = build_settings()
    base_url = str(getattr(settings, "base_url")).rstrip("/")
    headers = build_headers(settings)

    # 2) companyId
    company_id = resolve_company_id(settings)
    log.info("companyId resuelto: %s", company_id)

    # 3) projectId
    project_id = resolve_project_id(base_url, headers, company_id)
    log.info("projectId resuelto: %s", project_id)

    today_str = date.today().isoformat()
    log.info("Hoy es %s", today_str)

    # 4) Creamos una planned task de prueba (p.ej. de 16:00 a 17:00)
    description = f"Tarea auto generada de prueba para empleado {EMPLOYEE_ID} el {today_str}"
    planned_task = create_planned_task_for_project(
        base_url=base_url,
        headers=headers,
        project_id=project_id,
        description=description,
        start_date=today_str,
        end_date=today_str,
        start_time="16:00",
        end_time="17:00",
    )

    # 5) Asignamos el empleado a esa planned task
    assign_id = assign_employee_to_planned_task(
        base_url=base_url,
        headers=headers,
        planned_task_id=planned_task.id,
        employee_id=EMPLOYEE_ID,
    )

    log.info("PlannedTask creada y asignada correctamente.")
    log.info("  plannedTask.id = %s", planned_task.id)
    log.info("  assignation.id = %s", assign_id)


if __name__ == "__main__":
    main()
