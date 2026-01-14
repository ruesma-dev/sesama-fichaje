# infrastructure/http/sesame_http_client.py
from __future__ import annotations

import logging
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config.settings import SesameApiSettings


class SesameHttpClient:
    def __init__(
        self,
        *,
        settings: SesameApiSettings,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self._log = logger or logging.getLogger(self.__class__.__name__)
        self._base_url = settings.base_url.rstrip("/")
        self._timeout = settings.timeout_seconds
        self._auth_scheme = settings.auth_scheme
        self._api_key = settings.api_key

        self._session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.4,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET", "POST", "PUT", "PATCH", "DELETE"),
        )
        adapter = HTTPAdapter(max_retries=retry)
        self._session.mount("https://", adapter)
        self._session.mount("http://", adapter)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"{self._auth_scheme} {self._api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def get_json(
        self,
        *,
        path: str,
        params: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        resp = self._session.get(
            url,
            headers=self._headers(),
            params=params,
            timeout=self._timeout,
        )

        if resp.status_code >= 400:
            self._log.error("GET %s -> %s body=%s", resp.url, resp.status_code, resp.text)
            resp.raise_for_status()

        try:
            return resp.json()
        except ValueError as exc:
            raise RuntimeError(f"Respuesta no-JSON en GET {resp.url}: {resp.text}") from exc
