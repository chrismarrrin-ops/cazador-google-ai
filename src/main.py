from __future__ import annotations

import argparse
import logging
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .classifier import classify_item
from .config import Settings, get_settings
from .notifier import notify_real_item, send_email_alert, send_telegram_alert
from .sources import FoundItem
from .sources.google_alerts import fetch_google_alert_feed
from .sources.serpapi_search import fetch_serpapi_results
from .sources.telegram_public import fetch_telegram_channel
from .storage import Storage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("cazador")


def _get_tz(tz_name: str):
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        # Fallback seguro para America/Bogota (UTC-5 sin horario de verano)
        return timezone(timedelta(hours=-5))


def is_within_active_window(settings: Settings, now: datetime | None = None) -> bool:
    tz = _get_tz(settings.timezone)
    current = now or datetime.now(tz)
    start_h, start_m = map(int, settings.active_start_hour.split(":"))
    end_h, end_m = map(int, settings.active_end_hour.split(":"))

    start_minutes = start_h * 60 + start_m
    end_minutes = end_h * 60 + end_m
    now_minutes = current.hour * 60 + current.minute
    return start_minutes <= now_minutes <= end_minutes


def process_items(items: list[FoundItem], storage: Storage, settings: Settings) -> int:
    real_count = 0
    for item in items:
        if storage.is_seen(item.source, item.item_id):
            continue

        result = classify_item(item.title, item.text, item.url)

        if result.label != "REAL":
            storage.mark_seen(item.source, item.item_id, item.url, result.label)
            logger.debug("Descartado [%s/%s] %s", item.source, result.label, item.url)
            continue

        if not storage.can_alert_topic(result.topic, settings.topic_cooldown_hours):
            logger.info(
                "Enfriamiento de %d h activo para '%s'; se omite %s",
                settings.topic_cooldown_hours,
                result.topic,
                item.url,
            )
            # No marcamos como visto: se reintentará en el próximo ciclo
            # y alertará cuando venza el enfriamiento (no se pierde la señal).
            continue

        storage.mark_seen(item.source, item.item_id, item.url, result.label)
        storage.mark_alert_topic(result.topic)
        real_count += 1
        logger.info(
            "REAL detectado [%s] tema='%s' %s (%s)",
            item.source,
            result.topic,
            item.url,
            result.reason,
        )
        notify_real_item(settings, item, result.reason)

    return real_count


def run_free_sources(settings: Settings, storage: Storage) -> int:
    all_items: list[FoundItem] = []

    for channel in settings.telegram_public_channels:
        logger.info("Revisando Telegram público: @%s", channel)
        all_items.extend(fetch_telegram_channel(channel))

    for feed_url in settings.google_alerts_rss_urls:
        logger.info("Revisando Google Alerts RSS: %s", feed_url)
        all_items.extend(fetch_google_alert_feed(feed_url))

    real_found = process_items(all_items, storage, settings)
    logger.info(
        "Ciclo fuentes gratuitas finalizado: %d ítems revisados, %d alertas REAL.",
        len(all_items),
        real_found,
    )
    return real_found


def _serpapi_interval_elapsed(settings: Settings, storage: Storage) -> bool:
    last_raw = storage.get_metadata("last_serpapi_run_utc")
    if not last_raw:
        return True
    try:
        last_dt = datetime.fromisoformat(last_raw)
    except ValueError:
        return True
    elapsed_min = (datetime.now(timezone.utc) - last_dt).total_seconds() / 60.0
    # Margen de 5 min para tolerar ligeros retrasos del cron de GitHub Actions
    return elapsed_min >= max(0, settings.serpapi_interval_min - 5)


def run_serpapi_check(settings: Settings, storage: Storage, force: bool = False) -> int:
    if not force and not is_within_active_window(settings):
        logger.info(
            "Fuera de horario activo (%s - %s %s); se omite SerpApi.",
            settings.active_start_hour,
            settings.active_end_hour,
            settings.timezone,
        )
        return 0

    if not force and not _serpapi_interval_elapsed(settings, storage):
        logger.info(
            "Aún no han pasado %d min desde la última consulta SerpApi; se omite.",
            settings.serpapi_interval_min,
        )
        return 0

    items = fetch_serpapi_results(
        api_key=settings.serpapi_api_key,
        queries=settings.serpapi_queries,
        storage=storage,
        monthly_limit=settings.serpapi_monthly_limit,
    )
    storage.set_metadata("last_serpapi_run_utc", datetime.now(timezone.utc).isoformat())
    real_found = process_items(items, storage, settings)
    logger.info(
        "Ciclo SerpApi finalizado: %d resultados, %d alertas REAL.",
        len(items),
        real_found,
    )
    return real_found


def test_alerts(settings: Settings) -> None:
    msg = "✅ Prueba de Cazador Google AI: tu canal de alertas funciona correctamente."
    tg_ok = send_telegram_alert(settings, msg)
    mail_ok = send_email_alert(settings, "[Cazador Google AI] Prueba de alertas", msg)
    logger.info("Resultado prueba -> Telegram: %s | Correo: %s", tg_ok, mail_ok)


def run_loop(settings: Settings, storage: Storage) -> None:
    free_interval = settings.free_sources_interval_min * 60
    serpapi_interval = settings.serpapi_interval_min * 60

    last_free_run = 0.0
    last_serpapi_run = 0.0

    logger.info(
        "Iniciando monitor continuo (Telegram/RSS cada %d min | SerpApi cada %d min en %s-%s %s)",
        settings.free_sources_interval_min,
        settings.serpapi_interval_min,
        settings.active_start_hour,
        settings.active_end_hour,
        settings.timezone,
    )

    try:
        while True:
            now_ts = time.monotonic()

            if now_ts - last_free_run >= free_interval:
                run_free_sources(settings, storage)
                last_free_run = time.monotonic()

            if now_ts - last_serpapi_run >= serpapi_interval:
                run_serpapi_check(settings, storage, force=False)
                last_serpapi_run = time.monotonic()

            time.sleep(30)
    except KeyboardInterrupt:
        logger.info("Monitor detenido por el usuario.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Cazador Google AI - Fase 1 Gratuita")
    parser.add_argument("--once", action="store_true", help="Ejecuta un único ciclo y termina")
    parser.add_argument("--include-serpapi", action="store_true", help="Fuerza SerpApi al usar --once")
    parser.add_argument("--test-alerts", action="store_true", help="Envía una alerta de prueba a Telegram y Correo")
    args = parser.parse_args()

    settings = get_settings()
    storage = Storage(settings.db_path)

    if args.test_alerts:
        test_alerts(settings)
        return

    if args.once:
        run_free_sources(settings, storage)
        if args.include_serpapi or is_within_active_window(settings):
            run_serpapi_check(settings, storage, force=args.include_serpapi)
        return

    run_loop(settings, storage)


if __name__ == "__main__":
    main()
