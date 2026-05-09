import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User
from database.requests import add_to_cart, clear_cart, get_cart, get_product, remove_from_cart
from keyboards.client import cart_kb
from utils.helpers import format_cart

logger = logging.getLogger(__name__)
router = Router(name="client_cart")


@router.message(F.text == "🛒 Корзина")
async def show_cart(message: Message, session: AsyncSession, user: User) -> None:
    items = await get_cart(session, user.id)
    text = format_cart(items)
    kb = cart_kb(items) if items else None
    await message.answer(text, parse_mode="Markdown", reply_markup=kb)


@router.callback_query(F.data.startswith("add_cart:"))
async def add_product_to_cart(
    callback: CallbackQuery, session: AsyncSession, user: User
) -> None:
    product_id = int(callback.data.split(":")[1])
    product = await get_product(session, product_id)

    if product is None or not product.is_available:
        await callback.answer("❌ Товар недоступен.", show_alert=True)
        return

    await add_to_cart(session, user.id, product_id)
    await callback.answer(f"✅ «{product.name}» добавлен в корзину!")


@router.callback_query(F.data.startswith("remove_cart:"))
async def remove_from_cart_handler(
    callback: CallbackQuery, session: AsyncSession, user: User
) -> None:
    product_id = int(callback.data.split(":")[1])
    await remove_from_cart(session, user.id, product_id)

    items = await get_cart(session, user.id)
    text = format_cart(items)
    kb = cart_kb(items) if items else None
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)
    await callback.answer("Товар удалён из корзины.")


@router.callback_query(F.data == "clear_cart")
async def clear_cart_handler(
    callback: CallbackQuery, session: AsyncSession, user: User
) -> None:
    await clear_cart(session, user.id)
    await callback.message.edit_text("🛒 Корзина очищена.")
    await callback.answer()
