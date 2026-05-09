import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
from database import Base, engine
from handlers import admin_router, client_router
from middlewares import DatabaseMiddleware

# ─────────────────────────── Logging ──────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


async def on_startup(bot: Bot) -> None:
    logger.info("Running DB migrations / table creation…")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Bot started. Admin IDs: %s", settings.ADMIN_IDS)


async def on_shutdown(bot: Bot) -> None:
    logger.info("Shutting down, disposing DB engine…")
    await engine.dispose()


async def main() -> None:
    bot = Bot(
        token=settings.BOT_TOKEN.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    # Use Redis storage in production: RedisStorage.from_url(...)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # ── Middlewares ──────────────────────────────────────────
    dp.update.outer_middleware(DatabaseMiddleware())

    # ── Routers (admin first — more specific filters) ────────
    dp.include_router(admin_router)
    dp.include_router(client_router)

    # ── Lifecycle hooks ──────────────────────────────────────
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    logger.info("Starting polling…")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
