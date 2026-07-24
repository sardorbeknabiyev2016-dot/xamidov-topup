from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _get(name: str, default: str | None = None, required: bool = False) -> str:
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value or ""


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


def _get_list_int(name: str) -> list[int]:
    raw = os.getenv(name, "")
    result: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit() or (part.startswith("-") and part[1:].isdigit()):
            result.append(int(part))
    return result


@dataclass(frozen=True)
class BotConfig:
    token: str = field(default_factory=lambda: _get("BOT_TOKEN", required=True))
    admin_ids: list[int] = field(default_factory=lambda: _get_list_int("ADMIN_IDS"))
    admin_group_id: int = field(default_factory=lambda: _get_int("ADMIN_GROUP_ID", 0))
    support_username: str = field(default_factory=lambda: _get("SUPPORT_USERNAME", "support"))


@dataclass(frozen=True)
class DbConfig:
    url: str = field(default_factory=lambda: _get("DATABASE_URL", required=True))
    echo: bool = field(default_factory=lambda: _get("DB_ECHO", "false").lower() == "true")


@dataclass(frozen=True)
class ClickConfig:
    service_id: str = field(default_factory=lambda: _get("CLICK_SERVICE_ID", ""))
    merchant_id: str = field(default_factory=lambda: _get("CLICK_MERCHANT_ID", ""))
    merchant_user_id: str = field(default_factory=lambda: _get("CLICK_MERCHANT_USER_ID", ""))
    secret_key: str = field(default_factory=lambda: _get("CLICK_SECRET_KEY", ""))
    pay_base_url: str = field(
        default_factory=lambda: _get("CLICK_PAY_BASE_URL", "https://my.click.uz/services/pay")
    )


@dataclass(frozen=True)
class PaymeConfig:
    merchant_id: str = field(default_factory=lambda: _get("PAYME_MERCHANT_ID", ""))
    key: str = field(default_factory=lambda: _get("PAYME_KEY", ""))
    is_test: bool = field(default_factory=lambda: _get("PAYME_TEST_MODE", "true").lower() == "true")
    checkout_base_url: str = field(
        default_factory=lambda: _get("PAYME_CHECKOUT_BASE_URL", "https://checkout.paycom.uz")
    )


@dataclass(frozen=True)
class ApiConfig:
    host: str = field(default_factory=lambda: _get("API_HOST", "0.0.0.0"))
    port: int = field(default_factory=lambda: _get_int("API_PORT", 8000))
    webhook_base_url: str = field(default_factory=lambda: _get("WEBHOOK_BASE_URL", "http://localhost:8000"))


@dataclass(frozen=True)
class Settings:
    bot: BotConfig = field(default_factory=BotConfig)
    db: DbConfig = field(default_factory=DbConfig)
    click: ClickConfig = field(default_factory=ClickConfig)
    payme: PaymeConfig = field(default_factory=PaymeConfig)
    api: ApiConfig = field(default_factory=ApiConfig)
    log_level: str = field(default_factory=lambda: _get("LOG_LEVEL", "INFO"))
    currency: str = field(default_factory=lambda: _get("CURRENCY", "UZS"))


settings = Settings()
