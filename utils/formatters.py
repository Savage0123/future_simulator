"""
Вспомогательные функции форматирования
"""

from database.db import DailyLog


def format_logs_summary(logs: list[DailyLog]) -> str:
    """Формирует текстовую сводку логов для передачи в AI."""
    if not logs:
        return "Данных пока нет."

    lines = []
    total_time = 0
    for log in logs:
        date_str = log.date.strftime("%d.%m")
        time = log.time_spent_minutes or 0
        total_time += time
        mood = log.mood_score or "—"
        action = (log.action_done or "")[:120]
        obstacle = (log.obstacles or "")[:80]
        lines.append(f"• {date_str}: {time} мин, настроение {mood}/10 | {action} | препятствия: {obstacle}")

    avg_time = total_time // len(logs) if logs else 0
    summary = "\n".join(lines)
    summary += f"\n\nВсего дней: {len(logs)}, среднее время/день: {avg_time} мин, итого: {total_time} мин"
    return summary


def format_scenarios(scenarios: dict) -> str:
    """Красиво форматирует 3 сценария для отправки пользователю."""
    text = "🔮 *Твои сценарии будущего*\n\n"

    sp = scenarios.get("same_pace", {})
    text += f"📊 *Если продолжишь так же*\n"
    text += f"{sp.get('text', '—')}\n"
    if sp.get("timeline"):
        text += f"⏱ Срок: {sp['timeline']}\n"
    if sp.get("success_probability"):
        pct = int(sp["success_probability"] * 100)
        text += f"🎯 Вероятность успеха: *{pct}%*\n"
    text += "\n"

    inc = scenarios.get("increased", {})
    text += f"🚀 *Если увеличишь усилия на 20%*\n"
    text += f"{inc.get('text', '—')}\n"
    if inc.get("timeline"):
        text += f"⏱ Срок: {inc['timeline']}\n"
    if inc.get("success_probability"):
        pct = int(inc["success_probability"] * 100)
        text += f"🎯 Вероятность успеха: *{pct}%*\n"
    text += "\n"

    stopped = scenarios.get("stopped", {})
    text += f"⛔ *Если остановишься*\n"
    text += f"{stopped.get('text', '—')}\n"
    if stopped.get("cost_of_inaction"):
        text += f"💸 Потери: {stopped['cost_of_inaction']}\n"

    return text


def goal_category_emoji(category: str) -> str:
    return {
        "money": "💰",
        "language": "🗣",
        "health": "💪",
        "business": "🏢",
        "other": "🎯"
    }.get(category, "🎯")
