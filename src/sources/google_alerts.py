from __future__ import annotations

import hashlib
import logging
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse
from bs4 import BeautifulSoup
import requests

from . import FoundItem

logger = logging.getLogger(__name__)


def _clean_html(raw: str) -> str:
    if not raw:
        return ""
    return BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)


def _unwrap_google_url(url: str) -> str:
    if "google.com/url" in url:
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        if "url" in qs and qs["url"]:
            return qs["url"][0]
    return url


def fetch_google_alert_feed(feed_url: str, timeout: int = 20) -> list[FoundItem]:
    if not feed_url.strip():
        return []

    try:
        resp = requests.get(feed_url.strip(), timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Error consultando Google Alerts RSS %s: %s", feed_url, exc)
        return []

    try:
        root = ET.fromstring(resp.text)
    except ET.ParseError as exc:
        logger.warning("Error parseando XML de Google Alerts %s: %s", feed_url, exc)
        return []

    items: list[FoundItem] = []

    # Atom (<feed><entry>...) - formato estándar de Google Alerts
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = root.findall("atom:entry", ns)
    for entry in entries:
        title_el = entry.find("atom:title", ns)
        content_el = entry.find("atom:content", ns)
        link_el = entry.find("atom:link", ns)
        id_el = entry.find("atom:id", ns)
        pub_el = entry.find("atom:published", ns)

        raw_link = link_el.get("href", "") if link_el is not None else ""
        clean_link = _unwrap_google_url(raw_link)
        title = _clean_html(title_el.text if title_el is not None and title_el.text else "")
        text = _clean_html(content_el.text if content_el is not None and content_el.text else "")
        item_id = (
            id_el.text.strip()
            if id_el is not None and id_el.text
            else hashlib.sha256(clean_link.encode("utf-8")).hexdigest()[:24]
        )
        published_at = pub_el.text.strip() if pub_el is not None and pub_el.text else ""

        items.append(
            FoundItem(
                source="google_alerts",
                item_id=item_id,
                title=title or "Google Alert",
                text=text,
                url=clean_link,
                published_at=published_at,
            )
        )

    # Fallback RSS 2.0 (<channel><item>...)
    if not entries:
        for item in root.findall("./channel/item"):
            title_el = item.find("title")
            desc_el = item.find("description")
            link_el = item.find("link")
            guid_el = item.find("guid")
            pub_el = item.find("pubDate")

            raw_link = link_el.text.strip() if link_el is not None and link_el.text else ""
            clean_link = _unwrap_google_url(raw_link)
            title = _clean_html(title_el.text if title_el is not None and title_el.text else "")
            text = _clean_html(desc_el.text if desc_el is not None and desc_el.text else "")
            item_id = (
                guid_el.text.strip()
                if guid_el is not None and guid_el.text
                else hashlib.sha256(clean_link.encode("utf-8")).hexdigest()[:24]
            )
            published_at = pub_el.text.strip() if pub_el is not None and pub_el.text else ""

            items.append(
                FoundItem(
                    source="google_alerts",
                    item_id=item_id,
                    title=title or "Google Alert",
                    text=text,
                    url=clean_link,
                    published_at=published_at,
                )
            )

    return items
