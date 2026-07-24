from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import click_webhook, health, payme_webhook
from app.logger import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("Starting Free Fire Top-Up payment API...")
    yield
    logger.info("Shutting down payment API...")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Free Fire Top-Up Payment API",
        description="Handles Click and Payme payment webhooks for the Free Fire diamond top-up bot.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.include_router(health.router)
    app.include_router(click_webhook.router)
    app.include_router(payme_webhook.router)

    return app


app = create_app()
