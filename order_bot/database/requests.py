"""
Database access layer.
All queries are async and typed. Raise explicit exceptions on unexpected states.
"""
from __future__ import annotations

import logging
from decimal import Decimal

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database.models import (
    CartItem,
    Category,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    User,
    UserRole,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════ Users ════════════════════════════
async def get_or_create_user(
    session: AsyncSession,
    user_id: int,
    username: str | None,
    full_name: str,
    admin_ids: list[int],
) -> User:
    user = await session.get(User, user_id)
    if user is None:
        role = UserRole.ADMIN if user_id in admin_ids else UserRole.CLIENT
        user = User(
            id=user_id, username=username, full_name=full_name, role=role
        )
        session.add(user)
        await session.flush()
        logger.info("Created new user id=%s role=%s", user_id, role)
    return user


async def get_user(session: AsyncSession, user_id: int) -> User | None:
    return await session.get(User, user_id)


async def set_user_phone(session: AsyncSession, user_id: int, phone: str) -> None:
    await session.execute(
        update(User).where(User.id == user_id).values(phone=phone)
    )


# ═══════════════════════════ Categories ═══════════════════════
async def get_active_categories(session: AsyncSession) -> list[Category]:
    result = await session.execute(
        select(Category)
        .where(Category.is_active == True)  # noqa: E712
        .order_by(Category.sort_order, Category.id)
    )
    return list(result.scalars())


async def get_all_categories(session: AsyncSession) -> list[Category]:
    result = await session.execute(select(Category).order_by(Category.sort_order))
    return list(result.scalars())


async def create_category(
    session: AsyncSession, name: str, description: str | None = None
) -> Category:
    cat = Category(name=name, description=description)
    session.add(cat)
    await session.flush()
    return cat


async def get_category(session: AsyncSession, cat_id: int) -> Category | None:
    return await session.get(Category, cat_id)


# ═══════════════════════════ Products ═════════════════════════
async def get_products_by_category(
    session: AsyncSession, category_id: int
) -> list[Product]:
    result = await session.execute(
        select(Product)
        .where(Product.category_id == category_id, Product.is_available == True)  # noqa: E712
        .order_by(Product.name)
    )
    return list(result.scalars())


async def get_all_products(session: AsyncSession) -> list[Product]:
    result = await session.execute(
        select(Product).options(selectinload(Product.category)).order_by(Product.id)
    )
    return list(result.scalars())


async def get_product(session: AsyncSession, product_id: int) -> Product | None:
    return await session.get(Product, product_id)


async def create_product(
    session: AsyncSession,
    *,
    category_id: int,
    name: str,
    description: str | None,
    price: Decimal,
    photo_file_id: str | None,
) -> Product:
    product = Product(
        category_id=category_id,
        name=name,
        description=description,
        price=price,
        photo_file_id=photo_file_id,
    )
    session.add(product)
    await session.flush()
    logger.info("Product created: %s price=%s", name, price)
    return product


async def update_product(
    session: AsyncSession, product_id: int, **kwargs
) -> Product | None:
    product = await session.get(Product, product_id)
    if product is None:
        return None
    for key, value in kwargs.items():
        setattr(product, key, value)
    await session.flush()
    return product


async def delete_product(session: AsyncSession, product_id: int) -> bool:
    result = await session.execute(
        delete(Product).where(Product.id == product_id)
    )
    return result.rowcount > 0


# ═══════════════════════════ Cart ═════════════════════════════
async def get_cart(session: AsyncSession, user_id: int) -> list[CartItem]:
    result = await session.execute(
        select(CartItem)
        .where(CartItem.user_id == user_id)
        .options(selectinload(CartItem.product))
        .order_by(CartItem.added_at)
    )
    return list(result.scalars())


async def add_to_cart(
    session: AsyncSession, user_id: int, product_id: int
) -> CartItem:
    # If already in cart — increment quantity
    result = await session.execute(
        select(CartItem).where(
            CartItem.user_id == user_id, CartItem.product_id == product_id
        )
    )
    item = result.scalar_one_or_none()
    if item:
        item.quantity += 1
    else:
        item = CartItem(user_id=user_id, product_id=product_id, quantity=1)
        session.add(item)
    await session.flush()
    return item


async def remove_from_cart(
    session: AsyncSession, user_id: int, product_id: int
) -> None:
    await session.execute(
        delete(CartItem).where(
            CartItem.user_id == user_id, CartItem.product_id == product_id
        )
    )


async def clear_cart(session: AsyncSession, user_id: int) -> None:
    await session.execute(
        delete(CartItem).where(CartItem.user_id == user_id)
    )


async def get_cart_total(session: AsyncSession, user_id: int) -> Decimal:
    items = await get_cart(session, user_id)
    return sum(
        (item.product.price * item.quantity for item in items if item.product),
        Decimal("0.00"),
    )


# ═══════════════════════════ Orders ═══════════════════════════
async def create_order_from_cart(
    session: AsyncSession,
    user_id: int,
    phone: str,
    address: str | None,
    comment: str | None,
) -> Order:
    cart = await get_cart(session, user_id)
    if not cart:
        raise ValueError("Cart is empty — cannot create order")

    total = sum(
        item.product.price * item.quantity for item in cart if item.product
    )

    order = Order(
        user_id=user_id,
        phone=phone,
        address=address,
        comment=comment,
        total_price=total,
    )
    session.add(order)
    await session.flush()  # get order.id

    for cart_item in cart:
        if cart_item.product is None:
            continue
        order_item = OrderItem(
            order_id=order.id,
            product_id=cart_item.product_id,
            product_name=cart_item.product.name,
            product_price=cart_item.product.price,
            quantity=cart_item.quantity,
        )
        session.add(order_item)

    await clear_cart(session, user_id)
    await session.flush()
    logger.info("Order #%s created for user=%s total=%s", order.id, user_id, total)
    return order


async def get_orders_by_status(
    session: AsyncSession, status: OrderStatus
) -> list[Order]:
    result = await session.execute(
        select(Order)
        .where(Order.status == status)
        .options(selectinload(Order.items), selectinload(Order.user))
        .order_by(Order.created_at)
    )
    return list(result.scalars())


async def get_order(session: AsyncSession, order_id: int) -> Order | None:
    result = await session.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items), selectinload(Order.user))
    )
    return result.scalar_one_or_none()


async def update_order_status(
    session: AsyncSession, order_id: int, status: OrderStatus
) -> Order | None:
    order = await get_order(session, order_id)
    if order is None:
        return None
    order.status = status
    await session.flush()
    logger.info("Order #%s status → %s", order_id, status)
    return order


async def get_user_orders(session: AsyncSession, user_id: int) -> list[Order]:
    result = await session.execute(
        select(Order)
        .where(Order.user_id == user_id)
        .options(selectinload(Order.items))
        .order_by(Order.created_at.desc())
        .limit(10)
    )
    return list(result.scalars())
