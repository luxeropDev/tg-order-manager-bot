import logging

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from database.models import User
from keyboards.client import main_menu_kb

logger = logging.getLogger(__name__)
router = Router(name="client_common")


@router.message(CommandStart())
async def cmd_start(message: Message, user: User) -> None:
    await message.answer(
        f"👋 Привет, {user.full_name}!\n\n"
        "Добро пожаловать в наш магазин. Выберите действие:",
        reply_markup=main_menu_kb(),
    )


@router.message(F.text == "ℹ️ О нас")
async def about(message: Message) -> None:
    await message.answer(
        "🏪 *Наш магазин*\n\n"
        "Работаем с любовью и заботой о каждом клиенте.\n"
        "По вопросам: @support",
        parse_mode="Markdown",
    )
