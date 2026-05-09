import logging
from decimal import Decimal, InvalidOperation

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.requests import (
    create_product,
    delete_product,
    get_active_categories,
    get_all_products,
    get_product,
    update_product,
)
from keyboards.admin import (
    admin_product_actions_kb,
    admin_products_kb,
    admin_edit_fields_kb,
)
from keyboards.admin import admin_menu_kb
from middlewares.admin_filter import IsAdmin
from utils.helpers import validate_price
from utils.states import AddProductFSM, EditProductFSM

logger = logging.getLogger(__name__)
router = Router(name="admin_products")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ─────────────── Product List ───────────────
@router.message(F.text == "📦 Товары")
@router.callback_query(F.data == "admin_product_list")
async def admin_product_list(
    event: Message | CallbackQuery, session: AsyncSession
) -> None:
    products = await get_all_products(session)
    text = f"📦 Товаров в базе: {len(products)}"

    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=admin_products_kb(products))
        await event.answer()
    else:
        await event.answer(text, reply_markup=admin_products_kb(products))


@router.callback_query(F.data.startswith("admin_product:"))
async def admin_product_detail(
    callback: CallbackQuery, session: AsyncSession
) -> None:
    product_id = int(callback.data.split(":")[1])
    product = await get_product(session, product_id)
    if product is None:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    status = "✅ Доступен" if product.is_available else "❌ Недоступен"
    text = (
        f"*{product.name}*\n"
        f"Категория: {product.category.name if product.category else '—'}\n"
        f"Цена: {product.price:.2f} ₽\n"
        f"Статус: {status}\n\n"
        f"{product.description or 'Нет описания'}"
    )

    if product.photo_file_id:
        await callback.message.answer_photo(
            photo=product.photo_file_id,
            caption=text,
            parse_mode="Markdown",
            reply_markup=admin_product_actions_kb(product.id),
        )
        await callback.message.delete()
    else:
        await callback.message.edit_text(
            text, parse_mode="Markdown", reply_markup=admin_product_actions_kb(product.id)
        )
    await callback.answer()


# ─────────────── Add Product FSM ────────────
@router.callback_query(F.data == "admin_add_product")
async def start_add_product(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    categories = await get_active_categories(session)
    if not categories:
        await callback.answer("Сначала создайте категорию!", show_alert=True)
        return

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat.name, callback_data=f"ap_cat:{cat.id}")
    builder.adjust(2)

    await state.set_state(AddProductFSM.waiting_category)
    await callback.message.answer(
        "Выберите категорию для нового товара:", reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(AddProductFSM.waiting_category, F.data.startswith("ap_cat:"))
async def add_product_name(callback: CallbackQuery, state: FSMContext) -> None:
    cat_id = int(callback.data.split(":")[1])
    await state.update_data(category_id=cat_id)
    await state.set_state(AddProductFSM.waiting_name)
    await callback.message.answer("Введите название товара:")
    await callback.answer()


@router.message(AddProductFSM.waiting_name)
async def add_product_desc(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(AddProductFSM.waiting_description)
    await message.answer("Введите описание товара (или «-» для пропуска):")


@router.message(AddProductFSM.waiting_description)
async def add_product_price(message: Message, state: FSMContext) -> None:
    desc = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(description=desc)
    await state.set_state(AddProductFSM.waiting_price)
    await message.answer("Введите цену товара (например: 150.00):")


@router.message(AddProductFSM.waiting_price)
async def add_product_photo(message: Message, state: FSMContext) -> None:
    price = validate_price(message.text)
    if price is None:
        await message.answer("❌ Некорректная цена. Введите число (например: 150.00):")
        return
    await state.update_data(price=Decimal(str(price)))
    await state.set_state(AddProductFSM.waiting_photo)
    await message.answer("Отправьте фото товара (или «-» для пропуска):")


@router.message(AddProductFSM.waiting_photo)
async def finish_add_product(
    message: Message, session: AsyncSession, state: FSMContext
) -> None:
    data = await state.get_data()
    photo_file_id = None

    if message.photo:
        photo_file_id = message.photo[-1].file_id
    elif message.text and message.text.strip() != "-":
        await message.answer("Пришлите фото или «-» для пропуска.")
        return

    try:
        product = await create_product(
            session,
            category_id=data["category_id"],
            name=data["name"],
            description=data.get("description"),
            price=data["price"],
            photo_file_id=photo_file_id,
        )
        await state.clear()
        await message.answer(
            f"✅ Товар *{product.name}* успешно создан (ID: {product.id})",
            parse_mode="Markdown",
            reply_markup=admin_menu_kb(),
        )
    except Exception as e:
        logger.exception("Error creating product: %s", e)
        await state.clear()
        await message.answer("❌ Ошибка при создании товара. Попробуйте снова.")


# ─────────────── Edit Product FSM ───────────
@router.callback_query(F.data.startswith("admin_edit_product:"))
async def start_edit_product(callback: CallbackQuery, state: FSMContext) -> None:
    product_id = int(callback.data.split(":")[1])
    await callback.message.edit_reply_markup(
        reply_markup=admin_edit_fields_kb(product_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_edit_field:"))
async def edit_product_field(callback: CallbackQuery, state: FSMContext) -> None:
    # Format: admin_edit_field:{product_id}:{field}
    _, product_id_str, field = callback.data.split(":")
    await state.set_state(EditProductFSM.waiting_value)
    await state.update_data(product_id=int(product_id_str), field=field)

    prompts = {
        "name": "Введите новое название:",
        "description": "Введите новое описание:",
        "price": "Введите новую цену:",
        "photo": "Отправьте новое фото:",
    }
    await callback.message.answer(prompts.get(field, "Введите значение:"))
    await callback.answer()


@router.message(EditProductFSM.waiting_value)
async def save_product_field(
    message: Message, session: AsyncSession, state: FSMContext
) -> None:
    data = await state.get_data()
    product_id = data["product_id"]
    field = data["field"]

    updates: dict = {}

    if field == "photo":
        if not message.photo:
            await message.answer("Пришлите фото.")
            return
        updates["photo_file_id"] = message.photo[-1].file_id
    elif field == "price":
        price = validate_price(message.text or "")
        if price is None:
            await message.answer("❌ Некорректная цена.")
            return
        updates["price"] = Decimal(str(price))
    else:
        updates[field] = message.text.strip()

    product = await update_product(session, product_id, **updates)
    await state.clear()

    if product:
        await message.answer(f"✅ Поле «{field}» обновлено.", reply_markup=admin_menu_kb())
    else:
        await message.answer("❌ Товар не найден.")


# ─────────────── Toggle / Delete ────────────
@router.callback_query(F.data.startswith("admin_toggle_product:"))
async def toggle_product(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split(":")[1])
    product = await get_product(session, product_id)
    if product is None:
        await callback.answer("Товар не найден.", show_alert=True)
        return
    await update_product(session, product_id, is_available=not product.is_available)
    status = "доступен" if not product.is_available else "недоступен"
    await callback.answer(f"Товар теперь {status}.")
    # Refresh detail view
    await admin_product_detail(callback, session)


@router.callback_query(F.data.startswith("admin_delete_product:"))
async def confirm_delete_product(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[1])
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, удалить", callback_data=f"admin_confirm_delete:{product_id}")
    builder.button(text="❌ Отмена", callback_data=f"admin_product:{product_id}")
    builder.adjust(2)
    await callback.message.edit_reply_markup(reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data.startswith("admin_confirm_delete:"))
async def do_delete_product(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split(":")[1])
    deleted = await delete_product(session, product_id)
    if deleted:
        await callback.message.edit_text("🗑 Товар удалён.")
    else:
        await callback.message.edit_text("❌ Товар не найден.")
    await callback.answer()
