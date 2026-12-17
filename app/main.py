from __future__ import annotations

import asyncio
import logging
import os
import sys

from aiohttp import web
from sqlalchemy import text

from app.bot import create_bot, create_dispatcher
from app.config import get_settings
from app.database.engine import create_engine
from app.database.session import create_session_factory


def configure_logging(level: str) -> None:
    """Configure structured application logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        stream=sys.stdout,
    )
    # Reduce noisy third-party loggers
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)


async def start_health_server(port: int) -> web.AppRunner:
    """Start a lightweight HTTP healthcheck server for PaaS platforms like Render."""

    async def handle_health(_request: web.Request) -> web.Response:
        return web.json_response({"status": "ok"})

    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)
    await site.start()
    return runner


async def run() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    logger = logging.getLogger(__name__)

    engine = create_engine(settings)
    session_factory = create_session_factory(engine)
    bot = create_bot(settings)
    dp = create_dispatcher(settings, session_factory)

    health_runner: web.AppRunner | None = None
    port_env = os.environ.get("PORT", "").strip()
    if port_env.isdigit():
        port = int(port_env)
        health_runner = await start_health_server(port)
        logger.info("Healthcheck HTTP server listening on 0.0.0.0:%s", port)

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connection verified successfully.")

        me = await bot.get_me()
        logger.info("Starting polling for bot @%s (id=%s)", me.username, me.id)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        logger.info("Shutting down bot and database engine...")
        if health_runner is not None:
            await health_runner.cleanup()
        await dp.storage.close()
        await bot.session.close()
        await engine.dispose()
        logger.info("Shutdown complete.")


def main() -> None:
    try:
        asyncio.run(run())
    except (KeyboardInterrupt, SystemExit):
        pass


if __name__ == "__main__":
    main()
