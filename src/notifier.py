from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
import requests

from .config import Settings
from .sources import FoundItem

logger = logging.getLogger(__name__)


def send_telegram_alert(settings: Settings, message: str) -> bool:
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        logger.info("Telegram Bot no configurado; se omite envío por Telegram.")
        return False

    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    payload = {
        "chat_id": settings.telegram_chat_id,
        "text": message,
        "disable_web_page_preview": False,
    }
    try:
        resp = requests.post(url, json=payload, timeout=15)
        resp.raise_for_status()
        return True
    except requests.RequestException as exc:
        logger.error("Error enviando alerta a Telegram: %s", exc)
        return False


def send_email_alert(settings: Settings, subject: str, body: str) -> bool:
    if not settings.smtp_user or not settings.smtp_pass or not settings.alert_email_to:
        logger.info("Correo SMTP no configurado; se omite envío por correo.")
        return False

    msg = EmailMessage()
    msg["From"] = settings.smtp_user
    msg["To"] = settings.alert_email_to
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_pass)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.error("Error enviando alerta por correo: %s", exc)
        return False


def notify_real_item(settings: Settings, item: FoundItem, reason: str) -> None:
    snippet = item.text[:600] + ("..." if len(item.text) > 600 else "")
    text_msg = (
        f"🚨 [REAL] Cazador Google AI\n"
        f"Fuente: {item.source}\n"
        f"Título: {item.title}\n"
        f"Motivo: {reason}\n"
        f"Fecha: {item.published_at or 'N/D'}\n"
        f"Enlace: {item.url}\n\n"
        f"{snippet}"
    )
    subject = f"[Cazador Google AI] REAL - {item.title[:60]}"

    tg_ok = send_telegram_alert(settings, text_msg)
    mail_ok = send_email_alert(settings, subject, text_msg)

    if not tg_ok and not mail_ok:
        logger.warning("Alerta REAL detectada pero ningún canal de salida funcionó/estuvo configurado:\n%s", text_msg)
