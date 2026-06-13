"""
Планировщик: ежедневные вопросы в 20:00 и еженедельные письма по воскресеньям
"""

import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from aiogram import Bot

from config import Config
from database.crud import get_all_active_goals, get_goal_logs, save_weekly_letter
from services.ai_service import generate_weekly_letter
from utils.formatters import format_logs_summary

logger = logging.getLogger(__name__)
config = Config()


async def send_daily_questions(bot: Bot):
    """Отправляет напоминание о ежедневном чекине всем активным пользователям."""
    goals = await get_all_active_goals()
    sent = set()

    for goal in goals:
        user_tg_id = goal.user.telegram_id
        if user_tg_id in sent:
            continue
        sent.add(user_tg_id)

        try:
            await bot.send_message(
                chat_id=user_tg_id,
                text=(
                    f"🌙 *Время вечернего чекина!*\n\n"
                    f"Как прошёл твой день в работе над целью «*{goal.title}*»?\n\n"
                    f"Нажми /checkin чтобы ответить на вопросы и обновить прогноз."
                ),
                parse_mode="Markdown"
            )
        except Exception as e:
            logger.warning(f"Не удалось отправить сообщение пользователю {user_tg_id}: {e}")


async def send_weekly_letters(bot: Bot):
    """Отправляет еженедельное письмо от «будущего себя»."""
    goals = await get_all_active_goals()

    for goal in goals:
        user_tg_id = goal.user.telegram_id
        logs = await get_goal_logs(goal.id, days=7)

        if len(logs) < 2:
            continue  # Недостаточно данных для письма

        try:
            summary = format_logs_summary(logs)
            letter = generate_weekly_letter(goal.title, goal.category or "other", summary)
            await save_weekly_letter(goal.id, letter)

            await bot.send_message(
                chat_id=user_tg_id,
                text=f"✉️ *Письмо от будущего тебя*\n\n{letter}\n\n"
                     f"_Продолжай работать над «{goal.title}» — ты на правильном пути!_",
                parse_mode="Markdown"
            )
            logger.info(f"Отправлено еженедельное письмо пользователю {user_tg_id}")
        except Exception as e:
            logger.warning(f"Ошибка при отправке письма пользователю {user_tg_id}: {e}")


async def start_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()

    # Ежедневные вопросы в 20:00
    scheduler.add_job(
        send_daily_questions,
        CronTrigger(hour=config.DAILY_QUESTION_HOUR, minute=0),
        args=[bot],
        id="daily_questions"
    )

    # Еженедельное письмо по воскресеньям в 10:00
    scheduler.add_job(
        send_weekly_letters,
        CronTrigger(day_of_week=config.WEEKLY_LETTER_DAY, hour=10, minute=0),
        args=[bot],
        id="weekly_letters"
    )

    scheduler.start()
    logger.info("Планировщик запущен ✅")
    return scheduler
