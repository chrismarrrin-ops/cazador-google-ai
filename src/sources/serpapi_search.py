from __future__ import annotations

import hashlib
import logging
import requests

from . import FoundItem
from ..storage import Storage

logger = logging.getLogger(__name__)

SERPAPI_ENDPOINT = "https://serpapi.com/search.json"


def fetch_serpapi_results(
    api_key: str,
    queries: list[str],
    storage: Storage,
    monthly_limit: int = 240,
    timeout: int = 25,
) -> list[FoundItem]:
    if not api_key:
        logger.info("SERPAPI_API_KEY no configurada; se omite SerpApi.")
        return []

    items: list[FoundItem] = []

    for query in queries:
        used = storage.get_serpapi_monthly_usage()
        if used >= monthly_limit:
            logger.warning(
                "Límite mensual local de SerpApi alcanzado (%d/%d). Se detienen consultas hasta el próximo mes.",
                used,
                monthly_limit,
            )
            break

        params = {
            "engine": "google",
            "q": query,
            "tbs": "qdr:d",  # Últimas 24 horas
            "num": 10,
            "api_key": api_key,
        }

        try:
            resp = requests.get(SERPAPI_ENDPOINT, params=params, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            logger.warning("Error consultando SerpApi: %s", exc)
            continue

        new_used = storage.increment_serpapi_usage(1)
        logger.info("Consulta SerpApi ejecutada (%d/%d este mes).", new_used, monthly_limit)

        for res in data.get("organic_results", []):
            link = res.get("link", "").strip()
            if not link:
                continue
            title = res.get("title", "").strip()
            snippet = res.get("snippet", "").strip()
            published_at = res.get("date", "").strip()
            item_id = hashlib.sha256(link.encode("utf-8")).hexdigest()[:24]

            items.append(
                FoundItem(
                    source="serpapi_google",
                    item_id=item_id,
                    title=title,
                    text=snippet,
                    url=link,
                    published_at=published_at,
                )
            )

    return items
