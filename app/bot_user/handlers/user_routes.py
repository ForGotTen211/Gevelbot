import logging
import os
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    PreCheckoutQuery,
    LabeledPrice,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
)
from app.keyboards.user_kb import main_menu
from app.database.core import get_setting, get_services, get_user_role
from app.database.models import UserRole
from app.config import config

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer("Добро пожаловать!", reply_markup=main_menu())


@router.message(F.text == "🎓 Обучение")
async def show_training(message: Message):
    text = await get_setting("training_text")
    await message.answer(text or "Информация отсутствует.")


@router.message(F.text == "📞 Связаться")
async def show_contact(message: Message):
    text = await get_setting("contact_text")
    await message.answer(text or "Информация отсутствует.")


@router.message(F.text == "🛠 Услуги")
async def show_services(message: Message):
    services = await get_services()
    if not services:
        await message.answer("Список услуг пуст.")
        return

    response = "🛠 **Наши услуги:**\n\n"
    for s in services:
        response += f"🔹 *{s.name}*\n💸 Цена: {s.price}\n📝 {s.description}\n\n"

    await message.answer(response, parse_mode="Markdown")


@router.message(F.text == "📖 Гайд")
async def buy_guide_info(message: Message):
    title = await get_setting("guide_name")
    desc = await get_setting("guide_description")
    price_val = await get_setting("guide_price")
    discount_val = await get_setting("guide_discount_price")

    try:
        price_int = int(price_val)
        discount_price = int(discount_val) if discount_val else 0
    except (ValueError, TypeError):
        await message.answer("Ошибка конфигурации цены. Обратитесь к админу.")
        return

    final_price = price_int
    display_desc = desc

    if 0 < discount_price < price_int:
        final_price = discount_price
        # Calculate discount percentage for display
        discount_percent = int((1 - discount_price / price_int) * 100)
        display_desc = f"🔥 СКИДКА {discount_percent} %! 🔥\n\n{dedesc}\n\n~~Старая цена: {
            price_int
        }~~"

    # CRITICAL CHECK: Price must be positive
    if final_price <= 0:
        await message.answer(
            "На данный момент цена не установлена или некорректна. "
            "Пожалуйста, свяжитесь с администрацией."
        )
        return

    # Determine Payment Method
    if config.payment_provider_token and config.payment_provider_token.strip():
        # Use Provider (Fiat - e.g., RUB)
        currency = "RUB"
        amount = final_price * 100  # Convert to cents/kopecks
        token = config.payment_provider_token
    else:
        # Use Telegram Stars
        currency = "XTR"
        amount = final_price  # Stars are integers
        token = ""  # Empty for XTR

    prices = [LabeledPrice(label=title, amount=amount)]

    # Check Admin Role for Debug Button
    role = await get_user_role(message.from_user.id)
    reply_markup = None
    if role in [UserRole.ADMIN, UserRole.SUPERADMIN]:
        # IMPORTANT: If providing custom markup for invoice, must include a Pay
        # button!
        pay_btn = InlineKeyboardButton(
            text=f"Оплатить {amount} {currency}", pay=True)
        debug_btn = InlineKeyboardButton(
            text="🛠 ADMIN_DEBUG (Получить бесплатно)",
            callback_data="admin_get_guide_free",
        )
        reply_markup = InlineKeyboardMarkup(
            inline_keyboard=[[pay_btn], [debug_btn]])

    await message.answer_invoice(
        title=title,
        description=display_desc,
        payload="guide_purchase",
        provider_token=token,
        currency=currency,
        prices=prices,
        start_parameter="buy_guide",
        reply_markup=reply_markup,
    )


@router.callback_query(F.data == "admin_get_guide_free")
async def admin_get_guide_free(callback: CallbackQuery):
    role = await get_user_role(callback.from_user.id)
    if role not in [UserRole.ADMIN, UserRole.SUPERADMIN]:
        await callback.answer("У вас нет прав.", show_alert=True)
        return

    file_path = "data/guide.pdf"

    if not os.path.exists(file_path):
        await callback.answer("Файл гайда не найден!", show_alert=True)
        return

    try:
        file = FSInputFile(file_path)
        await callback.message.answer_document(
            file, caption="[ADMIN MODE] Ваш гайд (бесплатно)."
        )
        await callback.answer()
    except Exception as e:
        await callback.message.answer(f"Ошибка отправки: {e}")


@router.pre_checkout_query(lambda query: True)
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)


@router.message(F.successful_payment)
async def success_payment(message: Message):
    file_path = "data/guide.pdf"

    # Check existence
    if not os.path.exists(file_path):
        await message.answer(
            "Спасибо за оплату!\n" + "К сожалению, файл гайда не найден на сервере. \n"
            "Мы уже уведомили администратора. Пожалуйста, напишите нам в раздел 'Связаться'."
        )
        return

    try:
        file = FSInputFile(file_path)
        await message.answer_document(file, caption="Спасибо за покупку! Вот ваш гайд.")
    except Exception as e:
        await message.answer("Призошла ошибка при отправке файла")
        logging.error(e)
