from aiogram.fsm.state import State, StatesGroup


class AdminStates(StatesGroup):
    menu = State()

    # Edit Global Text
    editing_training = State()
    editing_contact = State()

    # Edit Guide
    editing_guide_name = State()
    editing_guide_desc = State()
    editing_guide_price = State()
    editing_guide_discount = State()
    waiting_guide_file = State()

    # Edit Services
    waiting_service_name = State()
    waiting_service_price = State()
    waiting_service_desc = State()

    # Staff Management
    waiting_admin_username = State()
    choosing_admin_role = State()

    # Broadcast
    broadcasting_message = State()
