# config/env_loader.py
from __future__ import annotations

import logging
from pathlib import Path


def load_project_dotenv(filename: str = ".env") -> None:
    """
    Carga el fichero .env del root del proyecto en variables de entorno.
    Idempotente: si ya estaban definidas, no “rompe” nada.

    Recomendado: llamarlo al inicio del entrypoint (main.py).
    """
    log = logging.getLogger(__name__)

    try:
        from dotenv import load_dotenv
    except ImportError:
        log.warning(
            "python-dotenv no está instalado; no se puede cargar %s automáticamente.",
            filename,
        )
        return

    project_root = Path(__file__).resolve().parents[1]
    env_path = project_root / filename

    if not env_path.exists():
        log.warning("No se encontró %s en %s", filename, project_root)
        return

    load_dotenv(dotenv_path=env_path, override=False)
    log.debug("Cargado %s", env_path)
