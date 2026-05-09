import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from keyboards.admin import admin_menu_kb
from middlewares.admin_filter import IsAdmin

logger = logging.getLogger(__name__)
router = Router(name="admin_common")
router.message.filter(IsAdmin())


@router.message(Command("admin"))
@router.message(F.text == "👥 Главное меню")
async def admin_panel(message: Message) -> None:
    await message.answer(
        "🔧 *Панель администратора*\n\nВыберите раздел:",
        parse_mode="Markdown",
        reply_markup=admin_menu_kb(),
    )
