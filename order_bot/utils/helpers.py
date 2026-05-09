from database.models import CartItem, Order


def format_cart(items: list[CartItem]) -> str:
    if not items:
        return "🛒 Корзина пуста."
    lines = ["🛒 *Ваша корзина:*\n"]
    total = 0
    for item in items:
        if item.product is None:
            continue
        subtotal = item.product.price * item.quantity
        total += subtotal
        lines.append(
            f"• {item.product.name} × {item.quantity} = *{subtotal:.2f} ₽*"
        )
    lines.append(f"\n💰 *Итого: {total:.2f} ₽*")
    return "\n".join(lines)


def format_order(order: Order) -> str:
    status_emoji = {
        "new": "🆕",
        "accepted": "✅",
        "ready": "🍳",
        "cancelled": "❌",
    }
    emoji = status_emoji.get(order.status.value, "❓")
    lines = [
        f"📦 *Заказ #{order.id}*",
        f"Статус: {emoji} {order.status.value.capitalize()}",
        f"Дата: {order.created_at.strftime('%d.%m.%Y %H:%M')}",
        f"Телефон: {order.phone}",
    ]
    if order.address:
        lines.append(f"Адрес: {order.address}")
    if order.comment:
        lines.append(f"Комментарий: {order.comment}")
    lines.append("\n*Состав:*")
    for item in order.items:
        lines.append(
            f"• {item.product_name} × {item.quantity} = {item.subtotal:.2f} ₽"
        )
    lines.append(f"\n💰 *Итого: {order.total_price:.2f} ₽*")
    return "\n".join(lines)


def validate_price(text: str) -> float | None:
    """Returns float price or None if invalid."""
    try:
        price = float(text.replace(",", ".").strip())
        if price <= 0:
            return None
        return round(price, 2)
    except ValueError:
        return None


def validate_phone(text: str) -> str | None:
    """Simple phone normalization. Returns cleaned string or None."""
    digits = "".join(filter(str.isdigit, text))
    if len(digits) < 10 or len(digits) > 15:
        return None
    return f"+{digits}" if not digits.startswith("+") else digits
