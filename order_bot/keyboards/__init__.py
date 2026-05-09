from keyboards.client import (
    main_menu_kb,
    categories_kb,
    products_kb,
    product_detail_kb,
    cart_kb,
    confirm_order_kb,
    request_phone_kb,
    orders_list_kb,
    remove_kb,
)
from keyboards.admin import (
    admin_menu_kb,
    admin_orders_filter_kb,
    admin_order_detail_kb,
    admin_products_kb,
    admin_product_actions_kb,
    admin_edit_fields_kb,
)

__all__ = [
    "main_menu_kb", "categories_kb", "products_kb", "product_detail_kb",
    "cart_kb", "confirm_order_kb", "request_phone_kb", "orders_list_kb", "remove_kb",
    "admin_menu_kb", "admin_orders_filter_kb", "admin_order_detail_kb",
    "admin_products_kb", "admin_product_actions_kb", "admin_edit_fields_kb",
]
