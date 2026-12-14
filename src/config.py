from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _split_queries(value: str) -> list[str]:
    return [item.strip() for item in value.split("||") if item.strip()]


@dataclass(frozen=True)
class Settings:
    base_dir: Path = BASE_DIR
    db_path: Path = BASE_DIR / "data" / "cazador.db"

    # Telegram Bot alerts
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    # Email SMTP alerts
    smtp_host: str = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "").strip()
    smtp_pass: str = os.getenv("SMTP_PASS", "").strip()
    alert_email_to: str = os.getenv("ALERT_EMAIL_TO", "").strip()

    # SerpApi Free Tier
    serpapi_api_key: str = os.getenv("SERPAPI_API_KEY", "").strip()
    serpapi_monthly_limit: int = int(os.getenv("SERPAPI_MONTHLY_LIMIT", "240"))
    serpapi_queries: list[str] = field(
        default_factory=lambda: _split_queries(
            os.getenv(
                "SERPAPI_QUERIES",
                'site:x.com ("Google AI Ultra" OR "Google AI Pro") (promo OR discount OR free OR student OR offer OR code)||'
                'site:x.com ("Google AI Ultra" OR "Google AI Pro") (launch OR available OR price OR plan)',
            )
        )
    )

    # Free sources
    telegram_public_channels: list[str] = field(
        default_factory=lambda: _split_csv(
            os.getenv(
                "TELEGRAM_PUBLIC_CHANNELS",
                "tech_news_bds,aipost,artificial_intelligence_in,best_ai_tools",
            )
        )
    )
    google_alerts_rss_urls: list[str] = field(
        default_factory=lambda: _split_csv(os.getenv("GOOGLE_ALERTS_RSS_URLS", ""))
    )

    # Schedule
    timezone: str = os.getenv("TIMEZONE", "America/Bogota").strip()
    active_start_hour: str = os.getenv("ACTIVE_START_HOUR", "06:30").strip()
    active_end_hour: str = os.getenv("ACTIVE_END_HOUR", "21:30").strip()
    free_sources_interval_min: int = int(os.getenv("FREE_SOURCES_INTERVAL_MIN", "30"))
    serpapi_interval_min: int = int(os.getenv("SERPAPI_INTERVAL_MIN", "120"))
    topic_cooldown_hours: int = int(os.getenv("TOPIC_COOLDOWN_HOURS", "24"))


def get_settings() -> Settings:
    return Settings()
