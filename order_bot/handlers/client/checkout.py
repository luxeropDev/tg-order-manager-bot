import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Contact, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User
from database.requests import create_order_from_cart, get_cart, get_cart_total
from keyboards.client import (
    confirm_order_kb,
    main_menu_kb,
    remove_kb,
    request_phone_kb,
)
from utils.helpers import format_cart, validate_phone
from utils.states import CheckoutFSM

logger = logging.getLogger(__name__)
router = Router(name="client_checkout")


@router.callback_query(F.data == "checkout")
async def start_checkout(
    callback: CallbackQuery, session: AsyncSession, user: User, state: FSMContext
) -> None:
    items = await get_cart(session, user.id)
    if not items:
        await callback.answer("Корзина пуста!", show_alert=True)
        return

    await state.set_state(CheckoutFSM.waiting_phone)
    await callback.message.answer(
        "📱 Укажите номер телефона для связи:",
        reply_markup=request_phone_kb(),
    )
    await callback.answer()


@router.message(CheckoutFSM.waiting_phone, F.contact)
async def got_phone_contact(message: Message, state: FSMContext) -> None:
    phone = message.contact.phone_number
    await state.update_data(phone=phone)
    await state.set_state(CheckoutFSM.waiting_address)
    await message.answer(
        "📍 Укажите адрес доставки или время самовывоза:",
        reply_markup=remove_kb(),
    )


@router.message(CheckoutFSM.waiting_phone, F.text)
async def got_phone_text(message: Message, state: FSMContext) -> None:
    phone = validate_phone(message.text)
    if phone is None:
        await message.answer("❌ Некорректный номер. Попробуйте ещё раз:")
        return
    await state.update_data(phone=phone)
    await state.set_state(CheckoutFSM.waiting_address)
    await message.answer(
        "📍 Укажите адрес доставки или время самовывоза:",
        reply_markup=remove_kb(),
    )


@router.message(CheckoutFSM.waiting_address)
async def got_address(message: Message, state: FSMContext) -> None:
    await state.update_data(address=message.text)
    await state.set_state(CheckoutFSM.waiting_comment)
    await message.answer(
        "💬 Добавьте комментарий к заказу (или отправьте «-» для пропуска):"
    )


@router.message(CheckoutFSM.waiting_comment)
async def got_comment(
    message: Message, session: AsyncSession, user: User, state: FSMContext
) -> None:
    comment = None if message.text == "-" else message.text
    await state.update_data(comment=comment)
    await state.set_state(CheckoutFSM.confirming)

    items = await get_cart(session, user.id)
    cart_text = format_cart(items)
    data = await state.get_data()

    summary = (
        f"{cart_text}\n\n"
        f"📱 Телефон: {data['phone']}\n"
        f"📍 Адрес: {data['address']}\n"
    )
    if comment:
        summary += f"💬 Комментарий: {comment}\n"

    await message.answer(
        f"*Подтвердите заказ:*\n\n{summary}",
        parse_mode="Markdown",
        reply_markup=confirm_order_kb(),
    )


@router.callback_query(CheckoutFSM.confirming, F.data == "confirm_order")
async def confirm_order(
    callback: CallbackQuery, session: AsyncSession, user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    try:
        order = await create_order_from_cart(
            session,
            user_id=user.id,
            phone=data["phone"],
            address=data.get("address"),
            comment=data.get("comment"),
        )
        await state.clear()
        await callback.message.answer(
            f"✅ *Заказ #{order.id} оформлен!*\n\n"
            f"Мы свяжемся с вами по номеру {order.phone}.\n"
            "Спасибо за покупку! 🎉",
            parse_mode="Markdown",
            reply_markup=main_menu_kb(),
        )
    except ValueError as e:
        logger.warning("Order creation failed: %s", e)
        await callback.answer(str(e), show_alert=True)
    await callback.answer()


@router.callback_query(CheckoutFSM.confirming, F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.answer(
        "❌ Оформление заказа отменено.", reply_markup=main_menu_kb()
    )
    await callback.answer()


@router.message(F.text == "📋 Мои заказы")
async def my_orders(message: Message, session: AsyncSession, user: User) -> None:
    from database.requests import get_user_orders
    from keyboards.client import orders_list_kb

    orders = await get_user_orders(session, user.id)
    if not orders:
        await message.answer("У вас пока нет заказов.")
        return
    await message.answer(
        "📋 Ваши последние заказы:", reply_markup=orders_list_kb(orders)
    )


@router.callback_query(F.data.startswith("my_order:"))
async def view_my_order(callback: CallbackQuery, session: AsyncSession) -> None:
    from database.requests import get_order
    from utils.helpers import format_order

    order_id = int(callback.data.split(":")[1])
    order = await get_order(session, order_id)
    if order is None:
        await callback.answer("Заказ не найден.", show_alert=True)
        return
    await callback.message.answer(
        format_order(order), parse_mode="Markdown"
    )
    await callback.answer()
