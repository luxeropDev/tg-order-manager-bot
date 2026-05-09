import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database.engine import async_session_factory
from database.requests import get_or_create_user

logger = logging.getLogger(__name__)


class DatabaseMiddleware(BaseMiddleware):
    """
    Injects an AsyncSession into handler data.
    Also ensures the User record exists in the DB on every update.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with async_session_factory() as session:
            data["session"] = session
            try:
                # Register/fetch user if we have a real user context
                if isinstance(event, Update) and event.event.from_user:
                    tg_user = event.event.from_user
                    user = await get_or_create_user(
                        session,
                        user_id=tg_user.id,
                        username=tg_user.username,
                        full_name=tg_user.full_name,
                        admin_ids=settings.ADMIN_IDS,
                    )
                    await session.commit()
                    data["user"] = user

                result = await handler(event, data)
                await session.commit()
                return result
            except Exception as exc:
                await session.rollback()
                logger.exception("DB middleware caught exception: %s", exc)
                raise
