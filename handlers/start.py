"""
Обработчик команд /start и /help
"""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from database.crud import get_or_create_user

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message):
    await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎯 Добавить первую цель", callback_data="add_goal")],
        [InlineKeyboardButton(text="💎 Узнать о Premium", callback_data="premium_info")],
    ])

    await message.answer(
        f"👋 Привет, *{message.from_user.first_name}*!\n\n"
        "Я — *Симулятор будущего*. Помогаю моделировать несколько версий твоего будущего "
        "на основе ежедневных решений.\n\n"
        "🔮 *Как это работает:*\n"
        "1. Задаёшь цель (бизнес, деньги, здоровье, язык)\n"
        "2. Каждый вечер отвечаешь на 2–3 вопроса\n"
        "3. Я строю сценарии твоего будущего\n"
        "4. Каждое воскресенье — письмо от *будущего тебя*\n"
        "5. Через месяц — полный прогноз и вероятность успеха\n\n"
        "Готов начать?",
        parse_mode="Markdown",
        reply_markup=kb
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📋 *Команды бота:*\n\n"
        "/start — начало работы\n"
        "/goals — мои цели\n"
        "/addgoal — добавить новую цель\n"
        "/checkin — ежедневный чекин\n"
        "/scenarios — посмотреть сценарии будущего\n"
        "/report — месячный отчёт\n"
        "/premium — информация о Premium\n"
        "/help — эта справка",
        parse_mode="Markdown"
    )
