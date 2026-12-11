from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FoundItem:
    source: str
    item_id: str
    title: str
    text: str
    url: str
    published_at: str = ""
