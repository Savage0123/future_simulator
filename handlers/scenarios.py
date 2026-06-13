"""
Обработчик сценариев будущего и месячного отчёта
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from database.crud import get_user_goals, get_goal_logs, get_goal_by_id, save_scenario, get_user
from services.ai_service import generate_scenarios, generate_monthly_report, analyze_habits
from utils.formatters import format_logs_summary, format_scenarios, goal_category_emoji

router = Router()


@router.message(Command("scenarios"))
async def cmd_scenarios(message: Message):
    goals = await get_user_goals(message.from_user.id)
    if not goals:
        await message.answer("Сначала добавь цель: /addgoal")
        return

    if len(goals) == 1:
        await show_scenarios_for_goal(message, goals[0].id, message.from_user.id)
    else:
        buttons = [
            [InlineKeyboardButton(
                text=f"{goal_category_emoji(goal.category)} {goal.title[:40]}",
                callback_data=f"scenarios_{goal.id}"
            )]
            for goal in goals
        ]
        await message.answer(
            "По какой цели посмотреть сценарии?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
        )


@router.callback_query(F.data.startswith("scenarios_"))
async def callback_scenarios(callback: CallbackQuery):
    goal_id = int(callback.data.replace("scenarios_", ""))
    await callback.answer()
    await show_scenarios_for_goal(callback.message, goal_id, callback.from_user.id)


async def show_scenarios_for_goal(message: Message, goal_id: int, telegram_id: int):
    goal = await get_goal_by_id(goal_id)
    if not goal:
        await message.answer("Цель не найдена.")
        return

    logs = await get_goal_logs(goal_id, days=30)
    if len(logs) < 3:
        await message.answer(
            f"📊 Для построения сценариев нужно минимум *3 дня* чекинов.\n\n"
            f"У тебя пока: *{len(logs)} дней*. Продолжай — сценарии появятся скоро!\n\n"
            f"Сделай чекин: /checkin",
            parse_mode="Markdown"
        )
        return

    user = await get_user(telegram_id)
    is_premium = user.is_premium if user else False

    processing = await message.answer("🤖 Строю сценарии твоего будущего...")

    summary = format_logs_summary(logs)
    scenarios = generate_scenarios(
        goal_title=goal.title,
        category=goal.category or "other",
        logs_summary=summary,
        days_tracked=len(logs),
        is_premium=is_premium
    )

    # Сохраняем в БД
    for sc_type, sc_data in scenarios.items():
        await save_scenario(
            goal_id=goal_id,
            scenario_type=sc_type,
            content=sc_data.get("text", ""),
            success_prob=sc_data.get("success_probability"),
            cost_of_inaction=sc_data.get("cost_of_inaction")
        )

    try:
        await processing.delete()
    except Exception:
        pass

    text = format_scenarios(scenarios)
    kb_buttons = []
    if is_premium:
        kb_buttons.append([
            InlineKeyboardButton(text="📈 AI-анализ привычек", callback_data=f"habits_{goal_id}")
        ])
    kb_buttons.append([
        InlineKeyboardButton(text="📋 Месячный отчёт", callback_data=f"report_{goal_id}")
    ])
    if not is_premium:
        kb_buttons.append([
            InlineKeyboardButton(text="💎 Premium: детальные прогнозы", callback_data="premium_info")
        ])

    await message.answer(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_buttons))


@router.message(Command("report"))
async def cmd_report(message: Message):
    goals = await get_user_goals(message.from_user.id)
    if not goals:
        await message.answer("Сначала добавь цель: /addgoal")
        return

    goal = goals[0]  # Первая активная цель
    await generate_report(message, goal.id)


@router.callback_query(F.data.startswith("report_"))
async def callback_report(callback: CallbackQuery):
    goal_id = int(callback.data.replace("report_", ""))
    await callback.answer()
    await generate_report(callback.message, goal_id)


async def generate_report(message: Message, goal_id: int):
    goal = await get_goal_by_id(goal_id)
    logs = await get_goal_logs(goal_id, days=30)

    if len(logs) < 7:
        await message.answer(
            f"📋 Месячный отчёт доступен после *7+ дней* трекинга.\n"
            f"Сейчас: *{len(logs)} дней*. Продолжай! /checkin",
            parse_mode="Markdown"
        )
        return

    processing = await message.answer("📊 Готовлю твой месячный отчёт...")
    summary = format_logs_summary(logs)
    report = generate_monthly_report(goal.title, goal.category or "other", summary, len(logs))

    try:
        await processing.delete()
    except Exception:
        pass

    await message.answer(
        f"📋 *Месячный отчёт*\n🎯 Цель: {goal.title}\n\n{report}",
        parse_mode="Markdown"
    )


@router.callback_query(F.data.startswith("habits_"))
async def callback_habits(callback: CallbackQuery):
    goal_id = int(callback.data.replace("habits_", ""))
    user = await get_user(callback.from_user.id)

    if not user or not user.is_premium:
        await callback.answer("Эта функция доступна только в Premium!", show_alert=True)
        return

    await callback.answer()
    goal = await get_goal_by_id(goal_id)
    logs = await get_goal_logs(goal_id, days=30)

    if len(logs) < 5:
        await callback.message.answer("Нужно минимум 5 дней данных для анализа привычек.")
        return

    processing = await callback.message.answer("🧠 Анализирую твои привычки и паттерны...")
    from services.ai_service import analyze_habits
    analysis = analyze_habits(goal.title, logs)

    try:
        await processing.delete()
    except Exception:
        pass

    await callback.message.answer(
        f"🧠 *AI-анализ привычек*\n🎯 {goal.title}\n\n{analysis}",
        parse_mode="Markdown"
    )
