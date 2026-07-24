from __future__ import annotations

import asyncio
from decimal import Decimal

from app.db.session import session_scope
from app.infrastructure.repositories.product_repo import ProductRepository
from app.infrastructure.repositories.settings_repo import SettingsRepository
from app.logger import get_logger, setup_logging

logger = get_logger(__name__)

DEFAULT_PACKAGES = [
    ("100 Diamonds", 100, Decimal("15000")),
    ("310 Diamonds", 310, Decimal("45000")),
    ("520 Diamonds", 520, Decimal("75000")),
    ("1060 Diamonds", 1060, Decimal("145000")),
    ("2180 Diamonds", 2180, Decimal("290000")),
    ("5600 Diamonds", 5600, Decimal("720000")),
]


async def seed() -> None:
    setup_logging()
    async with session_scope() as session:
        products = ProductRepository(session)
        existing = await products.list_all()
        if not existing:
            for i, (name, diamonds, price) in enumerate(DEFAULT_PACKAGES):
                await products.create(name=name, diamonds=diamonds, price=price, sort_order=i)
            logger.info("Seeded %s default diamond packages", len(DEFAULT_PACKAGES))
        else:
            logger.info("Products already exist, skipping package seed")

        settings_repo = SettingsRepository(session)
        for key, value in {
            "support_username": "support",
            "welcome_message": (
                "👋 Welcome to <b>Free Fire Diamond Top-Up</b>!\n\n"
                "Buy diamonds instantly and safely. Choose an option below to get started."
            ),
        }.items():
            current = await settings_repo.get(key, default=None)
            if current is None:
                await settings_repo.set(key, value)

    logger.info("Seeding complete")


if __name__ == "__main__":
    asyncio.run(seed())
