from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from app.database.models import UserRole


def admin_main_menu(is_super: bool = False):
    kb = [
        [InlineKeyboardButton(text="✏ Текст: Обучение",
                              callback_data="edit_training")],
        [InlineKeyboardButton(text="✏ Текст: Связаться",
                              callback_data="edit_contact")],
        [InlineKeyboardButton(text="📖 Настройки Гайда",
                              callback_data="menu_guide")],
        [InlineKeyboardButton(text="🛠 Управление Услугами",
                              callback_data="menu_services")],
        [InlineKeyboardButton(
            text="📢 Рассылка", callback_data="broadcast_menu")]
    ]
    if is_super:
        kb.append([InlineKeyboardButton(
            text="👤 Управление Админами", callback_data="manage_staff")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def role_selection_kb():
    kb = [
        [InlineKeyboardButton(
            text="Администратор", callback_data=f"set_role_{UserRole.ADMIN.value}")],
        [InlineKeyboardButton(
            text="Суперадмин", callback_data=f"set_role_{UserRole.SUPERADMIN.value}")],
        [InlineKeyboardButton(text="Обычный пользователь",
                              callback_data=f"set_role_{UserRole.USER.value}")],
        [InlineKeyboardButton(text="🔙 Отмена", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def guide_edit_menu():
    kb = [
        [InlineKeyboardButton(text="Название", callback_data="edit_g_name"), InlineKeyboardButton(
            text="Описание", callback_data="edit_g_desc")],
        [InlineKeyboardButton(text="Цена", callback_data="edit_g_price"), InlineKeyboardButton(
            text="Скидочная цена", callback_data="edit_g_discount")],
        [InlineKeyboardButton(text="📤 Загрузить новый файл",
                              callback_data="upload_g_file")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def services_menu(services):
    kb = []
    for s in services:
        kb.append([InlineKeyboardButton(
            text=f"🗑 {s.name} ({s.price})", callback_data=f"del_serv_{s.id}")])
    kb.append([InlineKeyboardButton(
        text="➕ Добавить услугу", callback_data="add_service")])
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def cancel_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Отмена")]], resize_keyboard=True)
