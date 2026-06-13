"""
Обработчик ежедневного чекина
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton
)

from database.crud import get_user_goals, add_daily_log, get_goal_logs
from services.ai_service import analyze_daily_log
from utils.formatters import goal_category_emoji

router = Router()


class CheckinForm(StatesGroup):
    selecting_goal = State()
    answering_time = State()
    answering_action = State()
    answering_obstacles = State()
    answering_mood = State()


@router.message(Command("checkin"))
async def cmd_checkin(message: Message, state: FSMContext):
    goals = await get_user_goals(message.from_user.id)
    if not goals:
        await message.answer("У тебя нет активных целей. Добавь первую: /addgoal")
        return

    if len(goals) == 1:
        # Сразу переходим к чекину
        goal = goals[0]
        await state.update_data(goal_id=goal.id, goal_title=goal.title, goal_category=goal.category)
        await state.set_state(CheckinForm.answering_time)
        await message.answer(
            f"✅ Чекин по цели: *{goal.title}*\n\n"
            f"⏱ *Сколько минут сегодня уделил цели?*\n\n"
            f"Просто напиши число (например: `45`)",
            parse_mode="Markdown"
        )
    else:
        buttons = [
            [InlineKeyboardButton(
                text=f"{goal_category_emoji(goal.category)} {goal.title[:40]}",
                callback_data=f"checkin_goal_{goal.id}"
            )]
            for goal in goals
        ]
        await state.set_state(CheckinForm.selecting_goal)
        await message.answer(
            "По какой цели делаем чекин?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
        )


@router.callback_query(F.data.startswith("checkin_goal_"), CheckinForm.selecting_goal)
async def select_checkin_goal(callback: CallbackQuery, state: FSMContext):
    goal_id = int(callback.data.replace("checkin_goal_", ""))
    goals = await get_user_goals(callback.from_user.id)
    goal = next((g for g in goals if g.id == goal_id), None)
    if not goal:
        await callback.answer("Цель не найдена")
        return

    await state.update_data(goal_id=goal_id, goal_title=goal.title, goal_category=goal.category)
    await state.set_state(CheckinForm.answering_time)
    await callback.answer()
    await callback.message.answer(
        f"✅ Чекин по цели: *{goal.title}*\n\n"
        f"⏱ *Сколько минут сегодня уделил цели?*\n\n"
        f"Просто напиши число (например: `45`)",
        parse_mode="Markdown"
    )


@router.message(CheckinForm.answering_time)
async def answer_time(message: Message, state: FSMContext):
    try:
        minutes = int(message.text.strip())
        if minutes < 0 or minutes > 1440:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Введи количество минут числом (от 0 до 1440).")
        return

    await state.update_data(time_spent=minutes)
    await state.set_state(CheckinForm.answering_action)
    await message.answer(
        "💡 *Что конкретно сделал сегодня для достижения цели?*\n\n"
        "_Можно написать кратко, 1–3 предложения_",
        parse_mode="Markdown"
    )


@router.message(CheckinForm.answering_action)
async def answer_action(message: Message, state: FSMContext):
    await state.update_data(action=message.text.strip())
    await state.set_state(CheckinForm.answering_obstacles)
    await message.answer(
        "🚧 *Что мешало или усложняло работу сегодня?*\n\n"
        "Напиши /skip если препятствий не было",
        parse_mode="Markdown"
    )


@router.message(CheckinForm.answering_obstacles)
async def answer_obstacles(message: Message, state: FSMContext):
    obstacles = "Препятствий не было" if message.text == "/skip" else message.text.strip()
    await state.update_data(obstacles=obstacles)
    await state.set_state(CheckinForm.answering_mood)

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="😞 1", callback_data="mood_1"),
            InlineKeyboardButton(text="😕 3", callback_data="mood_3"),
            InlineKeyboardButton(text="😐 5", callback_data="mood_5"),
            InlineKeyboardButton(text="😊 7", callback_data="mood_7"),
            InlineKeyboardButton(text="🔥 10", callback_data="mood_10"),
        ]
    ])
    await message.answer(
        "😊 *Как ощущения от сегодняшнего дня? (1–10)*",
        parse_mode="Markdown",
        reply_markup=kb
    )


@router.callback_query(F.data.startswith("mood_"), CheckinForm.answering_mood)
async def answer_mood(callback: CallbackQuery, state: FSMContext):
    mood = int(callback.data.replace("mood_", ""))
    await callback.answer()
    await save_checkin(callback.message, state, mood)


@router.message(CheckinForm.answering_mood)
async def answer_mood_text(message: Message, state: FSMContext):
    try:
        mood = int(message.text.strip())
        if mood < 1 or mood > 10:
            raise ValueError
    except ValueError:
        await message.answer("Введи число от 1 до 10")
        return
    await save_checkin(message, state, mood)


async def save_checkin(message: Message, state: FSMContext, mood: int):
    data = await state.get_data()
    await state.clear()

    # AI-анализ дня
    processing_msg = await message.answer("🤖 Анализирую твой день...")

    ai_summary = analyze_daily_log(
        goal_title=data["goal_title"],
        time_spent=data["time_spent"],
        action=data["action"],
        obstacles=data["obstacles"],
        mood=mood
    )

    await add_daily_log(
        goal_id=data["goal_id"],
        time_spent=data["time_spent"],
        action_done=data["action"],
        obstacles=data["obstacles"],
        mood=mood,
        ai_summary=ai_summary
    )

    # Считаем статистику
    logs = await get_goal_logs(data["goal_id"], days=30)
    total_days = len(logs)
    total_minutes = sum(l.time_spent_minutes or 0 for l in logs)
    avg_minutes = total_minutes // total_days if total_days else 0

    try:
        await processing_msg.delete()
    except Exception:
        pass

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔮 Посмотреть сценарии будущего", callback_data=f"scenarios_{data['goal_id']}")],
    ])

    await message.answer(
        f"✅ *Чекин сохранён!*\n\n"
        f"💬 *AI-анализ твоего дня:*\n{ai_summary}\n\n"
        f"📊 *Статистика за {total_days} дней:*\n"
        f"• Всего: {total_minutes} минут\n"
        f"• В среднем: {avg_minutes} мин/день\n"
        f"• Часов инвестировано: {total_minutes // 60}",
        parse_mode="Markdown",
        reply_markup=kb
    )
