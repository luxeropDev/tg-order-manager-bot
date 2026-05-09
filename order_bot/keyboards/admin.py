from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models import Order, OrderStatus, Product


def admin_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📦 Товары"), KeyboardButton(text="📋 Заказы")],
            [KeyboardButton(text="📂 Категории"), KeyboardButton(text="👥 Главное меню")],
        ],
        resize_keyboard=True,
    )


def admin_orders_filter_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🆕 Новые", callback_data="admin_orders:new")
    builder.button(text="✅ Принятые", callback_data="admin_orders:accepted")
    builder.button(text="🍳 Готовые", callback_data="admin_orders:ready")
    builder.adjust(3)
    return builder.as_markup()


def admin_order_detail_kb(order: Order) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    status_transitions = {
        OrderStatus.NEW: [
            ("✅ Принять", f"order_status:{order.id}:accepted"),
            ("❌ Отменить", f"order_status:{order.id}:cancelled"),
        ],
        OrderStatus.ACCEPTED: [
            ("🍳 Готов", f"order_status:{order.id}:ready"),
            ("❌ Отменить", f"order_status:{order.id}:cancelled"),
        ],
        OrderStatus.READY: [],
        OrderStatus.CANCELLED: [],
    }

    for label, cb in status_transitions.get(order.status, []):
        builder.button(text=label, callback_data=cb)

    builder.button(text="◀️ К заказам", callback_data=f"admin_orders:{order.status.value}")
    builder.adjust(2)
    return builder.as_markup()


def admin_products_kb(products: list[Product]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for p in products:
        status = "✅" if p.is_available else "❌"
        builder.button(
            text=f"{status} {p.name} ({p.price} ₽)",
            callback_data=f"admin_product:{p.id}",
        )
    builder.button(text="➕ Добавить товар", callback_data="admin_add_product")
    builder.adjust(1)
    return builder.as_markup()


def admin_product_actions_kb(product_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Редактировать", callback_data=f"admin_edit_product:{product_id}")
    builder.button(text="🗑 Удалить", callback_data=f"admin_delete_product:{product_id}")
    builder.button(text="◀️ К списку", callback_data="admin_product_list")
    builder.adjust(2)
    return builder.as_markup()


def admin_edit_fields_kb(product_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    fields = [
        ("📝 Название", f"admin_edit_field:{product_id}:name"),
        ("📄 Описание", f"admin_edit_field:{product_id}:description"),
        ("💰 Цена", f"admin_edit_field:{product_id}:price"),
        ("🖼 Фото", f"admin_edit_field:{product_id}:photo"),
        ("🔄 Доступность", f"admin_toggle_product:{product_id}"),
    ]
    for label, cb in fields:
        builder.button(text=label, callback_data=cb)
    builder.button(text="◀️ Назад", callback_data=f"admin_product:{product_id}")
    builder.adjust(2)
    return builder.as_markup()
