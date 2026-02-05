from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def main_menu():
    kb = [
        [KeyboardButton(text="🎓 Обучение"), KeyboardButton(text="📖 Гайд")],
        [KeyboardButton(text="🛠 Услуги"), KeyboardButton(text="📞 Связаться")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
