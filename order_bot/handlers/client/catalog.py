import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import get_active_categories, get_products_by_category, get_product
from keyboards.client import categories_kb, products_kb, product_detail_kb

logger = logging.getLogger(__name__)
router = Router(name="client_catalog")


@router.message(F.text == "🛍 Каталог")
@router.callback_query(F.data == "catalog")
async def show_catalog(event: Message | CallbackQuery, session: AsyncSession) -> None:
    categories = await get_active_categories(session)
    text = "📂 Выберите категорию:"

    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=categories_kb(categories))
        await event.answer()
    else:
        await event.answer(text, reply_markup=categories_kb(categories))


@router.callback_query(F.data.startswith("cat:"))
async def show_category(callback: CallbackQuery, session: AsyncSession) -> None:
    cat_id = int(callback.data.split(":")[1])
    products = await get_products_by_category(session, cat_id)

    if not products:
        await callback.answer("В этой категории пока нет товаров.", show_alert=True)
        return

    await callback.message.edit_text(
        f"📦 Товаров: {len(products)}\nВыберите товар:",
        reply_markup=products_kb(products, cat_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("product:"))
async def show_product(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split(":")[1])
    product = await get_product(session, product_id)

    if product is None:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    text = (
        f"*{product.name}*\n\n"
        f"{product.description or 'Описание отсутствует.'}\n\n"
        f"💰 Цена: *{product.price:.2f} ₽*"
    )

    kb = product_detail_kb(product.id, product.category_id)

    if product.photo_file_id:
        await callback.message.answer_photo(
            photo=product.photo_file_id,
            caption=text,
            parse_mode="Markdown",
            reply_markup=kb,
        )
        # Delete the previous message to avoid clutter
        await callback.message.delete()
    else:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)

    await callback.answer()
