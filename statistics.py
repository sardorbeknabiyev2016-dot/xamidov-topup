from __future__ import annotations

from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from app.bot.handlers import buy, orders, profile, start, support
from app.bot.handlers.admin import broadcast, dashboard, orders as admin_orders, products, settings, statistics, users
from app.bot.middlewares.admin import BannedUserMiddleware
from app.bot.middlewares.db import DbSessionMiddleware
from app.bot.middlewares.throttling import ThrottlingMiddleware


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())

    # Order matters: DB session/user must be attached before banned/throttle checks run.
    dp.message.middleware(DbSessionMiddleware())
    dp.callback_query.middleware(DbSessionMiddleware())

    dp.message.middleware(ThrottlingMiddleware())
    dp.callback_query.middleware(ThrottlingMiddleware(rate_limit=0.2))

    dp.message.middleware(BannedUserMiddleware())
    dp.callback_query.middleware(BannedUserMiddleware())

    # User-facing routers
    dp.include_router(start.router)
    dp.include_router(buy.router)
    dp.include_router(profile.router)
    dp.include_router(orders.router)
    dp.include_router(support.router)

    # Admin routers
    dp.include_router(dashboard.router)
    dp.include_router(admin_orders.router)
    dp.include_router(users.router)
    dp.include_router(products.router)
    dp.include_router(statistics.router)
    dp.include_router(broadcast.router)
    dp.include_router(settings.router)

    return dp
