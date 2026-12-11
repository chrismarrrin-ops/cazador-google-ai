from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ClassificationResult:
    label: str  # "REAL" | "RUMOR" | "NOISE"
    reason: str


TARGET_PATTERNS = [
    r"\bgoogle\s+ai\s+(ultra|pro|plus)\b",
    r"\bgemini\s+(ultra|pro|advanced)\b",
    r"\bgoogle\s+one\s+ai\b",
]

ACTIONABLE_PATTERNS = [
    r"\b(promo|promotion|discount|offer|deal|coupon|code|free|trial|student|rebate)\b",
    r"\b(gratis|descuento|oferta|promoci[oó]n|cup[oó]n|prueba|estudiante)\b",
    r"\b(launch|launched|launching|available|rollout|rolling\s+out|announced|official|pricing|price|subscription|plan|tier)\b",
    r"\b(lanzamiento|disponible|anunci[oó]|oficial|precio|suscripci[oó]n)\b",
    r"(blog\.google|one\.google\.com|gemini\.google\.com|support\.google\.com|store\.google\.com)",
]

SPAM_PATTERNS = [
    r"\b(airdrop|crypto|token|giveaway|dm\s+me|whatsapp|telegram\s+me|click\s+link\s+in\s+bio|1000x|pump|forex|casino|betting)\b",
    r"\b(account\s+for\s+sale|selling\s+accounts|vendo\s+cuentas|hacked|cracked|crack|nulled)\b",
]

RUMOR_PATTERNS = [
    r"\b(rumor|rumour|unconfirmed|allegedly|supposedly|maybe|might\s+be|wishlist|i\s+wish|concept|fan\s+made)\b",
]


def classify_item(title: str, text: str, url: str = "") -> ClassificationResult:
    combined = f"{title}\n{text}\n{url}".lower()

    if not any(re.search(pat, combined) for pat in TARGET_PATTERNS):
        return ClassificationResult(label="NOISE", reason="No menciona Google AI Ultra/Pro/Plus")

    if any(re.search(pat, combined) for pat in SPAM_PATTERNS):
        return ClassificationResult(label="NOISE", reason="Patrón de spam, estafa o venta no oficial")

    if any(re.search(pat, combined) for pat in RUMOR_PATTERNS):
        return ClassificationResult(label="RUMOR", reason="Lenguaje especulativo o rumor sin confirmar")

    if any(re.search(pat, combined) for pat in ACTIONABLE_PATTERNS):
        return ClassificationResult(label="REAL", reason="Menciona Google AI Ultra/Pro con señal oficial, precio o promoción")

    return ClassificationResult(label="NOISE", reason="Mención sin señal clara de lanzamiento, precio ni promoción")
