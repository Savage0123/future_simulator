"""
Обработчик Premium-подписки
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from database.crud import get_user, set_premium

router = Router()

# В реальном проекте здесь подключается платёжная система (Stripe, Telegram Payments и т.д.)
DEMO_PROMO_CODE = "FUTURE2025"


@router.message(Command("premium"))
@router.callback_query(F.data == "premium_info")
async def show_premium(event):
    message = event if isinstance(event, Message) else event.message
    if isinstance(event, CallbackQuery):
        await event.answer()

    user = await get_user(event.from_user.id)
    is_premium = user.is_premium if user else False

    if is_premium:
        until = user.premium_until.strftime("%d.%m.%Y") if user.premium_until else "∞"
        await message.answer(
            f"💎 *У тебя активен Premium до {until}!*\n\n"
            f"Доступно:\n"
            f"✅ Неограниченное количество целей\n"
            f"✅ Детальные сценарии с точными прогнозами\n"
            f"✅ AI-анализ привычек и паттернов\n"
            f"✅ Приоритетная генерация отчётов",
            parse_mode="Markdown"
        )
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Оплатить €7/месяц", callback_data="buy_premium")],
        [InlineKeyboardButton(text="🎁 Ввести промокод", callback_data="enter_promo")],
    ])

    await message.answer(
        "💎 *Premium — €7/месяц*\n\n"
        "Что входит:\n"
        "• 🎯 *Неограниченное количество целей*\n"
        "• 📊 *Детальные сценарии* с точными сроками и вероятностями\n"
        "• 🧠 *AI-анализ привычек* — паттерны, сильные стороны, оптимизация\n"
        "• 📋 *Расширенные месячные отчёты*\n"
        "• ✉️ *Персонализированные письма* от будущего себя\n\n"
        "Бесплатно: 1 цель, базовые сценарии",
        parse_mode="Markdown",
        reply_markup=kb
    )


@router.callback_query(F.data == "buy_premium")
async def buy_premium(callback: CallbackQuery):
    await callback.answer()
    # В реальном проекте — интеграция с платёжной системой
    await callback.message.answer(
        "💳 *Оплата Premium*\n\n"
        "Для подключения оплаты интегрируй:\n"
        "• Telegram Payments (Stars или карта)\n"
        "• Stripe через webhook\n"
        "• ЮKassa / LiqPay для СНГ\n\n"
        "После оплаты используй команду /activate для активации.\n\n"
        "_Для теста введи промокод: используй кнопку ниже_",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎁 Ввести промокод", callback_data="enter_promo")]
        ])
    )


@router.callback_query(F.data == "enter_promo")
async def enter_promo(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        f"🎁 Введи промокод:\n\n"
        f"_(Тестовый промокод для демо: `{DEMO_PROMO_CODE}`)_",
        parse_mode="Markdown"
    )


@router.message(Command("promo"))
async def use_promo(message: Message):
    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("Использование: /promo КОД")
        return

    code = parts[1].upper()
    if code == DEMO_PROMO_CODE:
        await set_premium(message.from_user.id, months=1)
        await message.answer(
            "🎉 *Промокод принят! Premium активирован на 1 месяц!*\n\n"
            "Теперь тебе доступны:\n"
            "• Неограниченные цели\n"
            "• Детальные прогнозы\n"
            "• AI-анализ привычек (/scenarios)\n\n"
            "Добавляй новые цели: /addgoal",
            parse_mode="Markdown"
        )
    else:
        await message.answer("❌ Промокод не найден. Проверь правильность написания.")
