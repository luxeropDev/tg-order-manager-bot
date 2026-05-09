from aiogram.fsm.state import State, StatesGroup


class CheckoutFSM(StatesGroup):
    """States for the client order checkout flow."""
    waiting_phone = State()
    waiting_address = State()
    waiting_comment = State()
    confirming = State()


class AddProductFSM(StatesGroup):
    """States for admin adding a new product."""
    waiting_category = State()
    waiting_name = State()
    waiting_description = State()
    waiting_price = State()
    waiting_photo = State()


class EditProductFSM(StatesGroup):
    """States for admin editing a product field."""
    waiting_value = State()
    # data: product_id, field stored in FSM data
