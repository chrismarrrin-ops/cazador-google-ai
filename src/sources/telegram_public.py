from __future__ import annotations

import logging
from bs4 import BeautifulSoup
import requests

from . import FoundItem

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


def fetch_telegram_channel(channel: str, timeout: int = 20) -> list[FoundItem]:
    clean_channel = channel.strip().lstrip("@").replace("https://t.me/s/", "").replace("https://t.me/", "").strip("/")
    if not clean_channel:
        return []

    url = f"https://t.me/s/{clean_channel}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Error consultando Telegram público %s: %s", url, exc)
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    messages = soup.select(".tgme_widget_message")
    items: list[FoundItem] = []

    for msg in messages:
        data_post = msg.get("data-post", "").strip()
        if not data_post:
            continue

        text_el = msg.select_one(".tgme_widget_message_text")
        text = text_el.get_text(" ", strip=True) if text_el else ""
        if not text:
            continue

        time_el = msg.select_one("time[datetime]")
        published_at = time_el.get("datetime", "") if time_el else ""

        post_url = f"https://t.me/{data_post}"
        title = f"Telegram @{clean_channel}"
        items.append(
            FoundItem(
                source="telegram_public",
                item_id=data_post,
                title=title,
                text=text,
                url=post_url,
                published_at=published_at,
            )
        )

    return items
