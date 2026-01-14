# config/settings.py
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class ConsumerSettings:
    """
    Config propia de este microservicio (NO de la librería sesame-api).
    """
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "ConsumerSettings":
        """
        Lee CONSUMER_LOG_LEVEL, por defecto INFO.
        """
        log_level = (os.getenv("CONSUMER_LOG_LEVEL") or "INFO").strip() or "INFO"
        return cls(log_level=log_level)
