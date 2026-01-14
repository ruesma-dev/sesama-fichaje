# print_companies.py
from __future__ import annotations

import json
import logging

from sesame_connector import SesameClient


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    log = logging.getLogger("print-companies")

    log.info("Inicializando SesameClient desde .env...")
    client = SesameClient.from_env()

    log.info("Llamando a token.info ...")
    # No necesitamos payload para esta acción
    info = client.execute("token.info", {})

    print("\n==== RESPUESTA COMPLETA token.info ====\n")
    print(json.dumps(info, indent=2, ensure_ascii=False))

    # Intentamos localizar la info de la compañía en la respuesta
    company = None
    if isinstance(info, dict):
        # según cómo lo tengas implementado en SecurityUseCases.show_token_info()
        company = info.get("company") or info.get("data", {}).get("company")

    if company:
        print("\n==== RESUMEN COMPAÑÍA ====\n")
        print(f"company.id       : {company.get('id')}")
        print(f"company.name     : {company.get('name')}")
        print(f"company.language : {company.get('language')}")
        print(f"notificationEmail: {company.get('notificationEmail')}")
    else:
        print("\n[AVISO] No he encontrado el objeto 'company' en la respuesta de token.info")


if __name__ == "__main__":
    main()
