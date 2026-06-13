"""
Обработчик целей: добавление, просмотр, управление
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton
)

from database.crud import (
    create_goal, get_user_goals, get_user,
    get_goal_by_id
)
from utils.formatters import goal_category_emoji

router = Router()

FREE_GOALS_LIMIT = 1


class AddGoalForm(StatesGroup):
    choosing_category = State()
    entering_title = State()
    entering_description = State()
    entering_deadline = State()


CATEGORIES = {
    "money": "💰 Деньги / Финансы",
    "language": "🗣 Изучение языка",
    "health": "💪 Здоровье / Фитнес",
    "business": "🏢 Бизнес / Карьера",
    "other": "🎯 Другое",
}


def category_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"cat_{key}")]
        for key, label in CATEGORIES.items()
    ]
    buttons.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_goal")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("goals"))
async def cmd_goals(message: Message):
    goals = await get_user_goals(message.from_user.id)
    if not goals:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить цель", callback_data="add_goal")]
        ])
        await message.answer("У тебя пока нет активных целей. Начни прямо сейчас!", reply_markup=kb)
        return

    text = "🎯 *Твои активные цели:*\n\n"
    buttons = []
    for i, goal in enumerate(goals, 1):
        emoji = goal_category_emoji(goal.category)
        text += f"{i}. {emoji} *{goal.title}*\n"
        if goal.target_date:
            text += f"   📅 Дедлайн: {goal.target_date.strftime('%d.%m.%Y')}\n"
        text += "\n"
        buttons.append([
            InlineKeyboardButton(text=f"📊 Сценарии для «{goal.title[:20]}»",
                                 callback_data=f"scenarios_{goal.id}")
        ])

    buttons.append([InlineKeyboardButton(text="➕ Добавить цель", callback_data="add_goal")])
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer(text, parse_mode="Markdown", reply_markup=kb)


@router.message(Command("addgoal"))
@router.callback_query(F.data == "add_goal")
async def start_add_goal(event, state: FSMContext):
    message = event if isinstance(event, Message) else event.message
    if isinstance(event, CallbackQuery):
        await event.answer()

    # Проверка лимита бесплатных целей
    telegram_id = event.from_user.id
    user = await get_user(telegram_id)
    goals = await get_user_goals(telegram_id)

    if not user.is_premium and len(goals) >= FREE_GOALS_LIMIT:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💎 Получить Premium", callback_data="premium_info")]
        ])
        await message.answer(
            "⚠️ На бесплатном плане доступна *1 активная цель*.\n\n"
            "Переходи на *Premium* чтобы добавлять неограниченное количество целей, "
            "получать детальные прогнозы и AI-анализ привычек.",
            parse_mode="Markdown",
            reply_markup=kb
        )
        return

    await state.set_state(AddGoalForm.choosing_category)
    await message.answer(
        "🎯 *Добавляем новую цель!*\n\nВыбери категорию:",
        parse_mode="Markdown",
        reply_markup=category_keyboard()
    )


@router.callback_query(F.data.startswith("cat_"), AddGoalForm.choosing_category)
async def choose_category(callback: CallbackQuery, state: FSMContext):
    category = callback.data.replace("cat_", "")
    await state.update_data(category=category)
    await state.set_state(AddGoalForm.entering_title)
    await callback.answer()
    await callback.message.answer(
        f"Отлично! Категория: *{CATEGORIES[category]}*\n\n"
        f"Теперь напиши свою цель конкретно.\n\n"
        f"Примеры:\n"
        f"• «Заработать €10 000 за 6 месяцев»\n"
        f"• «Выучить английский до уровня B2»\n"
        f"• «Похудеть на 15 кг к лету»",
        parse_mode="Markdown"
    )


@router.message(AddGoalForm.entering_title)
async def enter_title(message: Message, state: FSMContext):
    if len(message.text) < 5:
        await message.answer("Цель слишком короткая. Опиши подробнее!")
        return
    await state.update_data(title=message.text.strip())
    await state.set_state(AddGoalForm.entering_description)
    await message.answer(
        "📝 Добавь контекст (необязательно):\n"
        "Почему эта цель важна для тебя? Что изменится когда достигнешь?\n\n"
        "Или напиши /skip чтобы пропустить."
    )


@router.message(AddGoalForm.entering_description)
async def enter_description(message: Message, state: FSMContext):
    desc = None if message.text == "/skip" else message.text.strip()
    await state.update_data(description=desc)
    await state.set_state(AddGoalForm.entering_deadline)
    await message.answer(
        "📅 Когда хочешь достичь цели?\n\n"
        "Напиши дату в формате *ДД.ММ.ГГГГ* (например: `31.12.2025`)\n"
        "Или /skip чтобы без дедлайна.",
        parse_mode="Markdown"
    )


@router.message(AddGoalForm.entering_deadline)
async def enter_deadline(message: Message, state: FSMContext):
    from datetime import datetime
    target_date = None
    if message.text != "/skip":
        try:
            target_date = datetime.strptime(message.text.strip(), "%d.%m.%Y")
        except ValueError:
            await message.answer("⚠️ Неверный формат даты. Используй ДД.ММ.ГГГГ или /skip")
            return

    data = await state.get_data()
    goal = await create_goal(
        telegram_id=message.from_user.id,
        title=data["title"],
        category=data["category"],
        description=data.get("description"),
        target_date=target_date
    )

    await state.clear()
    emoji = goal_category_emoji(data["category"])
    await message.answer(
        f"✅ *Цель добавлена!*\n\n"
        f"{emoji} *{goal.title}*\n\n"
        f"Каждый вечер в 20:00 я буду спрашивать о твоём прогрессе.\n"
        f"Первый чекин можно сделать прямо сейчас: /checkin",
        parse_mode="Markdown"
    )


@router.callback_query(F.data == "cancel_goal")
async def cancel_goal(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer("Отменено")
    await callback.message.answer("Добавление цели отменено. /addgoal — чтобы начать заново.")
