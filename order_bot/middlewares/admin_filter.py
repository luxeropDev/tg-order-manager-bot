from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery

from config import settings
from database.models import User, UserRole


class IsAdmin(BaseFilter):
    """Passes only if the caller is an admin (by config or DB role)."""

    async def __call__(
        self,
        event: Message | CallbackQuery,
        user: User | None = None,
    ) -> bool:
        tg_user = event.from_user
        if tg_user is None:
            return False

        # Primary check: hardcoded admin list from config
        if tg_user.id in settings.ADMIN_IDS:
            return True

        # Secondary check: DB role (in case admin was granted via DB)
        if user is not None and user.role == UserRole.ADMIN:
            return True

        return False
