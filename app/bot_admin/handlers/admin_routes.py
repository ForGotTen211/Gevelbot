from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from app.config import config
from app.database.core import (
    get_setting, update_setting, get_services, add_service, delete_service,
    get_user_role, set_user_role_by_username, get_all_users
)
from app.database.models import UserRole
from app.bot_admin.states import AdminStates
from app.keyboards.admin_kb import (
    admin_main_menu, guide_edit_menu, services_menu, cancel_kb, role_selection_kb
)

router = Router()


async def check_admin(user_id: int) -> UserRole:
    return await get_user_role(user_id)


@router.message(CommandStart())
async def cmd_start(message: Message):
    role = await check_admin(message.from_user.id)
    if role not in [UserRole.ADMIN, UserRole.SUPERADMIN]:
        return  # Ignore non-admins
    is_super = role == UserRole.SUPERADMIN
    await message.answer("Админ-панель:", reply_markup=admin_main_menu(is_super))


@router.message(Command("myid"))
async def cmd_myid(message: Message):
    await message.answer(
        f"Ваш Telegram ID: `{message.from_user.id}`", parse_mode="MarkdownV2"
    )


@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    role = await check_admin(callback.from_user.id)
    await callback.message.edit_text(
        "Админ-панель:",
        reply_markup=admin_main_menu(role == UserRole.SUPERADMIN)
    )


# --- Broadcast Logic ---

@router.callback_query(F.data == "broadcast_menu")
async def start_broadcast(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.broadcasting_message)
    await callback.message.answer(
        "Введите текст сообщения для рассылки всем пользователям:",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(AdminStates.broadcasting_message)
async def process_broadcast(message: Message, state: FSMContext, bot: Bot):
    if message.text == "Отмена":
        await state.clear()
        role = await check_admin(message.from_user.id)
        await message.answer("Отменено.", reply_markup=ReplyKeyboardRemove())
        await message.answer(
            "Админ-панель:",
            reply_markup=admin_main_menu(role == UserRole.SUPERADMIN)
        )
        return

    users = await get_all_users()
    count_success = 0
    count_fail = 0

    status_msg = await message.answer(f"Начинаю рассылку на {len(users)} пользователей (от лица User Bot)...")

    # Create a temporary instance of the User Bot to send messages
    user_bot = Bot(token=config.user_bot_token)

    try:
        for user_id in users:
            try:
                # Send via User Bot
                await user_bot.send_message(user_id, message.text)
                count_success += 1
            except Exception:
                count_fail += 1
    finally:
        # Close the session of the temporary bot
        await user_bot.session.close()

    await status_msg.edit_text(
        f"✅ Рассылка завершена!\n\n"
        f"Успешно: {count_success}\n"
        f"Ошибок (блок/удален): {count_fail}"
    )
    await state.clear()

    # Return to menu
    role = await check_admin(message.from_user.id)
    await message.answer(
        "Админ-панель:",
        reply_markup=admin_main_menu(role == UserRole.SUPERADMIN)
    )

# --- Staff Management (Superadmin Only) ---


@router.callback_query(F.data == "manage_staff")
async def manage_staff(callback: CallbackQuery, state: FSMContext):
    role = await check_admin(callback.from_user.id)
    if role != UserRole.SUPERADMIN:
        await callback.answer("Доступ только для Суперадминов", show_alert=True)
        return

    await state.set_state(AdminStates.waiting_admin_username)
    await callback.message.answer(
        "Введите @nickname пользователя, которого хотите назначить админом:",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(AdminStates.waiting_admin_username)
async def process_admin_username(message: Message, state: FSMContext):
    if message.text == "Отмена":
        await state.clear()
        role = await check_admin(message.from_user.id)
        await message.answer("Отменено", reply_markup=ReplyKeyboardRemove())
        await message.answer(
            "Админ-панель:",
            reply_markup=admin_main_menu(role == UserRole.SUPERADMIN)
        )
        return

    if not message.text.startswith("@"):
        await message.answer("Никнейм должен начинаться с @. Попробуйте еще раз.")
        return

    await state.update_data(target_username=message.text)
    await state.set_state(AdminStates.choosing_admin_role)
    await message.answer(
        f"Выберите роль для {message.text}:", reply_markup=role_selection_kb()
    )


@router.callback_query(AdminStates.choosing_admin_role,
                       F.data.startswith("set_role_"))
async def process_role_selection(callback: CallbackQuery, state: FSMContext):
    role_val = callback.data.replace("set_role_", "")
    target_role = UserRole(role_val)

    data = await state.get_data()
    username = data['target_username']

    success = await set_user_role_by_username(username, target_role)

    if success:
        await callback.message.answer(
            f"Пользователь {username} теперь имеет роль: {target_role.value}",
            reply_markup=ReplyKeyboardRemove()
        )
    else:
        await callback.message.answer(
            f"Ошибка: Пользователь {username} не найден в базе. "
            "Он должен хотя бы один раз написать боту!",
            reply_markup=ReplyKeyboardRemove()
        )

    await state.clear()
    role = await check_admin(callback.from_user.id)
    await callback.message.answer(
        "Админ-панель:",
        reply_markup=admin_main_menu(role == UserRole.SUPERADMIN)
    )
    await callback.answer()


# --- Simple Text Edits ---

@router.callback_query(F.data.in_({"edit_training", "edit_contact"}))
async def start_edit_text(callback: CallbackQuery, state: FSMContext):
    key_map = {"edit_training": "training_text",
               "edit_contact": "contact_text"}
    key = key_map[callback.data]

    current = await get_setting(key)
    await state.update_data(target_key=key)

    if callback.data == "edit_training":
        await state.set_state(AdminStates.editing_training)
        msg = f"Текущий текст обучения:\n\n{current}\n\nВведите новый текст:"
    else:
        await state.set_state(AdminStates.editing_contact)
        msg = f"Текущий текст контактов:\n\n{current}\n\nВведите новый текст:"

    await callback.message.answer(msg, reply_markup=cancel_kb())
    await callback.answer()


@router.message(AdminStates.editing_training)
@router.message(AdminStates.editing_contact)
async def save_simple_text(message: Message, state: FSMContext):
    if message.text == "Отмена":
        await state.clear()
        role = await check_admin(message.from_user.id)
        await message.answer("Отменено.", reply_markup=ReplyKeyboardRemove())
        await message.answer(
            "Админ-панель:",
            reply_markup=admin_main_menu(role == UserRole.SUPERADMIN)
        )
        return

    data = await state.get_data()
    key = data.get("target_key")
    if key:
        await update_setting(key, message.text)
        await message.answer("Сохранено!", reply_markup=ReplyKeyboardRemove())

    await state.clear()
    role = await check_admin(message.from_user.id)
    await message.answer(
        "Админ-панель:",
        reply_markup=admin_main_menu(role == UserRole.SUPERADMIN)
    )


# --- Guide Settings ---

@router.callback_query(F.data == "menu_guide")
async def menu_guide(callback: CallbackQuery):
    await callback.message.edit_text(
        "Настройки Гайда:", reply_markup=guide_edit_menu()
    )


@router.callback_query(F.data.startswith("edit_g_")
                       | (F.data == "upload_g_file"))
async def start_edit_guide(callback: CallbackQuery, state: FSMContext):
    action = callback.data

    # Defaults
    target_key = ""
    target_state = None
    prompt = ""

    if action == "edit_g_name":
        target_key = "guide_name"
        target_state = AdminStates.editing_guide_name
        prompt = "Введите новое название гайда:"
    elif action == "edit_g_desc":
        target_key = "guide_description"
        target_state = AdminStates.editing_guide_desc
        prompt = "Введите новое описание:"
    elif action == "edit_g_price":
        target_key = "guide_price"
        target_state = AdminStates.editing_guide_price
        prompt = "Введите новую цену (Telegram Stars ⭐️):"
    elif action == "edit_g_discount":
        target_key = "guide_discount_price"
        target_state = AdminStates.editing_guide_discount
        prompt = (
            "Введите цену со скидкой (Telegram Stars ⭐️). "
            "Введите 0, чтобы убрать скидку:"
        )
    elif action == "upload_g_file":
        await state.set_state(AdminStates.waiting_guide_file)
        await callback.message.answer(
            "Отправьте мне новый PDF файл гайда:", reply_markup=cancel_kb()
        )
        await callback.answer()
        return

    # For text/price edits
    current_val = await get_setting(target_key)
    await state.update_data(target_key=target_key)
    await state.set_state(target_state)

    await callback.message.answer(
        f"Текущее значение: {current_val}\n{prompt}", reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(
    AdminStates.editing_guide_name,
    AdminStates.editing_guide_desc,
    AdminStates.editing_guide_price,
    AdminStates.editing_guide_discount
)
async def save_guide_text_settings(message: Message, state: FSMContext):
    # 1. Handle Cancel
    if message.text == "Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=ReplyKeyboardRemove())
        await message.answer("Настройки Гайда:", reply_markup=guide_edit_menu())
        return

    # 2. Get Context
    data = await state.get_data()
    key = data.get("target_key")

    # 3. Validation for Numbers
    if key in ["guide_price", "guide_discount_price"]:
        if not message.text.isdigit():
            await message.answer(
                "Ошибка: Цена должна быть целым числом. "
                "Попробуйте еще раз или нажмите Отмена."
            )
            return

    # 4. Save
    await update_setting(key, message.text)
    await message.answer("✅ Сохранено!", reply_markup=ReplyKeyboardRemove())

    # 5. Return to menu
    await state.clear()
    await message.answer("Настройки Гайда:", reply_markup=guide_edit_menu())


@router.message(AdminStates.waiting_guide_file, F.document)
async def receive_guide_file(message: Message, state: FSMContext, bot: Bot):
    destination = "data/guide.pdf"

    try:
        file_id = message.document.file_id
        file = await bot.get_file(file_id)
        await bot.download_file(file.file_path, destination)

        await message.answer(
            "✅ Файл успешно загружен и обновлен!",
            reply_markup=ReplyKeyboardRemove()
        )
    except Exception as e:
        await message.answer(
            f"Ошибка при загрузке файла: {e}",
            reply_markup=ReplyKeyboardRemove()
        )

    await state.clear()
    await message.answer("Настройки Гайда:", reply_markup=guide_edit_menu())


@router.message(AdminStates.waiting_guide_file)
async def guide_file_error(message: Message, state: FSMContext):
    if message.text == "Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=ReplyKeyboardRemove())
        await message.answer("Настройки Гайда:", reply_markup=guide_edit_menu())
        return
    await message.answer("Пожалуйста, отправьте файл (Document) или нажмите Отмена.")


# --- Services CRUD ---

@router.callback_query(F.data == "menu_services")
async def show_services_menu(callback: CallbackQuery):
    services = await get_services()
    await callback.message.edit_text(
        "Управление услугами (нажмите, чтобы удалить):",
        reply_markup=services_menu(services)
    )


@router.callback_query(F.data.startswith("del_serv_"))
async def delete_serv(callback: CallbackQuery):
    srv_id = int(callback.data.split("_")[-1])
    await delete_service(srv_id)
    await callback.answer("Услуга удалена")
    # Refresh
    services = await get_services()
    await callback.message.edit_text(
        "Управление услугами:", reply_markup=services_menu(services)
    )


@router.callback_query(F.data == "add_service")
async def start_add_service(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_service_name)
    await callback.message.answer(
        "Введите название услуги:", reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(AdminStates.waiting_service_name)
async def srv_name(message: Message, state: FSMContext):
    if message.text == "Отмена":
        await state.clear()
        await message.answer("Отменено", reply_markup=ReplyKeyboardRemove())
        return

    await state.update_data(srv_name=message.text)
    await state.set_state(AdminStates.waiting_service_price)
    await message.answer("Введите цену услуги (текст или число):")


@router.message(AdminStates.waiting_service_price)
async def srv_price(message: Message, state: FSMContext):
    if message.text == "Отмена":
        await state.clear()
        await message.answer("Отменено", reply_markup=ReplyKeyboardRemove())
        return

    await state.update_data(srv_price=message.text)
    await state.set_state(AdminStates.waiting_service_desc)
    await message.answer("Введите описание услуги:")


@router.message(AdminStates.waiting_service_desc)
async def srv_desc(message: Message, state: FSMContext):
    if message.text == "Отмена":
        await state.clear()
        await message.answer("Отменено", reply_markup=ReplyKeyboardRemove())
        return

    data = await state.get_data()
    await add_service(data['srv_name'], data['srv_price'], message.text)

    await message.answer("Услуга добавлена!", reply_markup=ReplyKeyboardRemove())
    await state.clear()

    # Send menu again
    services = await get_services()
    await message.answer("Управление услугами:", reply_markup=services_menu(services))
