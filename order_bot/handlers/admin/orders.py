import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import OrderStatus
from database.requests import get_order, get_orders_by_status, update_order_status
from keyboards.admin import admin_menu_kb, admin_orders_filter_kb, admin_order_detail_kb
from middlewares.admin_filter import IsAdmin
from utils.helpers import format_order

logger = logging.getLogger(__name__)
router = Router(name="admin_orders")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == "📋 Заказы")
async def admin_orders_menu(message: Message) -> None:
    await message.answer(
        "📋 Выберите статус заказов:",
        reply_markup=admin_orders_filter_kb(),
    )


@router.callback_query(F.data.startswith("admin_orders:"))
async def list_orders_by_status(
    callback: CallbackQuery, session: AsyncSession
) -> None:
    status_str = callback.data.split(":")[1]
    try:
        status = OrderStatus(status_str)
    except ValueError:
        await callback.answer("Неверный статус.", show_alert=True)
        return

    orders = await get_orders_by_status(session, status)

    if not orders:
        await callback.message.edit_text(
            f"Нет заказов со статусом «{status.value}».",
            reply_markup=admin_orders_filter_kb(),
        )
        await callback.answer()
        return

    text = f"📋 Заказы ({status.value}) — {len(orders)} шт.:\n\n"
    for o in orders:
        text += f"• #{o.id} | {o.phone} | {o.total_price:.2f} ₽ | {o.created_at.strftime('%d.%m %H:%M')}\n"

    # Build inline buttons for each order
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for o in orders:
        builder.button(text=f"Заказ #{o.id}", callback_data=f"admin_order_detail:{o.id}")
    builder.button(text="◀️ Назад", callback_data="admin_orders_back")
    builder.adjust(2)

    await callback.message.edit_text(text, reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data == "admin_orders_back")
async def back_to_orders_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "📋 Выберите статус заказов:", reply_markup=admin_orders_filter_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_order_detail:"))
async def admin_order_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split(":")[1])
    order = await get_order(session, order_id)

    if order is None:
        await callback.answer("Заказ не найден.", show_alert=True)
        return

    await callback.message.edit_text(
        format_order(order),
        parse_mode="Markdown",
        reply_markup=admin_order_detail_kb(order),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("order_status:"))
async def change_order_status(callback: CallbackQuery, session: AsyncSession) -> None:
    # Format: order_status:{order_id}:{new_status}
    parts = callback.data.split(":")
    order_id = int(parts[1])
    new_status_str = parts[2]

    try:
        new_status = OrderStatus(new_status_str)
    except ValueError:
        await callback.answer("Неверный статус.", show_alert=True)
        return

    order = await update_order_status(session, order_id, new_status)
    if order is None:
        await callback.answer("Заказ не найден.", show_alert=True)
        return

    # Notify the client
    try:
        await callback.bot.send_message(
            order.user_id,
            f"🔔 Статус вашего заказа *#{order.id}* изменён на: *{new_status.value}*",
            parse_mode="Markdown",
        )
    except Exception as e:
        logger.warning("Could not notify user %s: %s", order.user_id, e)

    await callback.message.edit_text(
        format_order(order),
        parse_mode="Markdown",
        reply_markup=admin_order_detail_kb(order),
    )
    await callback.answer(f"✅ Статус изменён на «{new_status.value}»")
