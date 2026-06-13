"""
AI-сервис через OpenRouter API
"""

import json
import requests
from config import Config

config = Config()

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "meta-llama/llama-3.1-8b-instruct:free"


def _call_ai(system: str, user_prompt: str, max_tokens: int = 1500) -> str:
    headers = {
        "Authorization": f"Bearer {config.ANTHROPIC_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/future-simulator-bot",
    }
    data = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt}
        ]
    }
    try:
        response = requests.post(OPENROUTER_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"AI ошибка: {e}")
        return None


def generate_daily_questions(goal_title: str, category: str, day_number: int) -> list[str]:
    prompt = f"""
Цель пользователя: «{goal_title}» (категория: {category})
День трекинга: {day_number}

Сгенерируй 3 коротких вопроса для ежедневного чекина.
Верни ТОЛЬКО JSON массив:
["вопрос 1", "вопрос 2", "вопрос 3"]
"""
    system = "Ты коуч. Отвечай только JSON без пояснений."
    raw = _call_ai(system, prompt, max_tokens=300)
    try:
        raw = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        return json.loads(raw)
    except Exception:
        return [
            "Сколько минут сегодня уделил цели?",
            "Что конкретно сделал для достижения цели?",
            "Что мешало сегодня?"
        ]


def analyze_daily_log(goal_title: str, time_spent: int, action: str, obstacles: str, mood: int) -> str:
    prompt = f"""
Цель: «{goal_title}»
Время: {time_spent} минут
Что сделано: {action}
Препятствия: {obstacles}
Настроение: {mood}/10

Дай краткий (2-3 предложения) вдохновляющий анализ дня и один совет на завтра.
"""
    system = "Ты поддерживающий коуч. Коротко и мотивирующе."
    result = _call_ai(system, prompt, max_tokens=200)
    return result if result else "Отличная работа сегодня! Каждый шаг приближает тебя к цели. Продолжай в том же духе завтра!"


def generate_scenarios(goal_title: str, category: str, logs_summary: str,
                       days_tracked: int, is_premium: bool) -> dict:
    detail = "детальный" if is_premium else "краткий"
    prompt = f"""
Цель: «{goal_title}» (категория: {category})
Дней трекинга: {days_tracked}
Активность:
{logs_summary}

Создай {detail} прогноз. Верни ТОЛЬКО JSON:
{{
  "same_pace": {{
    "text": "сценарий если продолжишь так же",
    "success_probability": 0.65,
    "timeline": "срок"
  }},
  "increased": {{
    "text": "сценарий если увеличишь усилия на 20%",
    "success_probability": 0.82,
    "timeline": "срок"
  }},
  "stopped": {{
    "text": "сценарий если перестанешь",
    "cost_of_inaction": "потери"
  }}
}}
Только JSON, без пояснений.
"""
    system = "Ты аналитик. Отвечай только JSON."
    raw = _call_ai(system, prompt, max_tokens=800)
    try:
        raw = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        return json.loads(raw)
    except Exception:
        return {
            "same_pace": {"text": "При текущем темпе ты двигаешься к цели.", "success_probability": 0.6, "timeline": "6-12 месяцев"},
            "increased": {"text": "Увеличив усилия, достигнешь цели быстрее.", "success_probability": 0.8, "timeline": "4-8 месяцев"},
            "stopped": {"text": "Без работы над целью прогресс остановится.", "cost_of_inaction": "Потеря времени и возможностей."}
        }


def generate_weekly_letter(goal_title: str, category: str, logs_summary: str,
                           months_ahead: int = 6) -> str:
    prompt = f"""
Цель: «{goal_title}»
Прогресс:
{logs_summary}

Напиши письмо от первого лица будто прошло {months_ahead} месяцев.
Начни с: «Привет. Я — ты через {months_ahead} месяцев.»
5-7 предложений, личное и конкретное.
"""
    system = "Ты пишешь от имени человека из будущего. Личный и искренний стиль."
    result = _call_ai(system, prompt, max_tokens=500)
    return result if result else f"Привет. Я — ты через {months_ahead} месяцев. Ты справился и достиг своей цели. Продолжай работать каждый день!"


def generate_monthly_report(goal_title: str, category: str, logs_summary: str,
                            days_tracked: int) -> str:
    prompt = f"""
Цель: «{goal_title}»
Дней: {days_tracked}
Данные:
{logs_summary}

Создай месячный отчёт:
1. 📊 ПРОГНОЗ
2. 🎯 ВЕРОЯТНОСТЬ УСПЕХА
3. 💸 СТОИМОСТЬ БЕЗДЕЙСТВИЯ
4. 🚀 ТОП-3 ДЕЙСТВИЯ
"""
    system = "Ты аналитик личной эффективности."
    result = _call_ai(system, prompt, max_tokens=700)
    return result if result else "Отчёт временно недоступен. Попробуй позже."


def analyze_habits(goal_title: str, logs: list) -> str:
    logs_text = "\n".join([
        f"День {i+1}: {l.time_spent_minutes} мин, настроение {l.mood_score}/10"
        for i, l in enumerate(logs)
    ])
    prompt = f"""
Цель: «{goal_title}»
Данные за {len(logs)} дней:
{logs_text}

Анализ привычек:
1. 📈 Тренды
2. 🧠 Паттерны
3. ⚡ Сильные стороны
4. 🎯 Рекомендации
"""
    system = "Ты аналитик поведенческих паттернов."
    result = _call_ai(system, prompt, max_tokens=600)
    return result if result else "Анализ временно недоступен. Попробуй позже."
