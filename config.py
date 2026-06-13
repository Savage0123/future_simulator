import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Config:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///future_simulator.db")
    DAILY_QUESTION_HOUR: int = int(os.getenv("DAILY_QUESTION_HOUR", "20"))
    WEEKLY_LETTER_DAY: str = os.getenv("WEEKLY_LETTER_DAY", "sun")
    FREE_GOALS_LIMIT: int = 1
    PREMIUM_PRICE_EUR: float = 7.0