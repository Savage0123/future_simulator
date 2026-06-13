"""
Модели базы данных (SQLite + aiosqlite через SQLAlchemy async)
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    ForeignKey, Text, JSON
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker

from config import Config

config = Config()
engine = create_async_engine(config.DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    username = Column(String(100), nullable=True)
    full_name = Column(String(200), nullable=True)
    is_premium = Column(Boolean, default=False)
    premium_until = Column(DateTime, nullable=True)
    timezone = Column(String(50), default="Europe/Vilnius")
    created_at = Column(DateTime, default=datetime.utcnow)

    goals = relationship("Goal", back_populates="user", cascade="all, delete-orphan")


class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(300), nullable=False)          # «Выучить английский»
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=True)         # money / language / health / business / other
    target_date = Column(DateTime, nullable=True)        # дедлайн
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="goals")
    daily_logs = relationship("DailyLog", back_populates="goal", cascade="all, delete-orphan")
    scenarios = relationship("Scenario", back_populates="goal", cascade="all, delete-orphan")


class DailyLog(Base):
    __tablename__ = "daily_logs"

    id = Column(Integer, primary_key=True)
    goal_id = Column(Integer, ForeignKey("goals.id"), nullable=False)
    date = Column(DateTime, default=datetime.utcnow)
    time_spent_minutes = Column(Integer, nullable=True)  # сколько минут уделил
    action_done = Column(Text, nullable=True)            # что сделал
    obstacles = Column(Text, nullable=True)              # препятствия
    mood_score = Column(Integer, nullable=True)          # 1-10
    ai_summary = Column(Text, nullable=True)             # краткий анализ от AI

    goal = relationship("Goal", back_populates="daily_logs")


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True)
    goal_id = Column(Integer, ForeignKey("goals.id"), nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    scenario_type = Column(String(50))   # same_pace / increased / stopped
    content = Column(Text, nullable=False)
    success_probability = Column(Float, nullable=True)   # 0.0 - 1.0
    cost_of_inaction = Column(Text, nullable=True)       # потери от бездействия

    goal = relationship("Goal", back_populates="scenarios")


class WeeklyLetter(Base):
    __tablename__ = "weekly_letters"

    id = Column(Integer, primary_key=True)
    goal_id = Column(Integer, ForeignKey("goals.id"), nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow)
    content = Column(Text, nullable=False)               # письмо от «будущего себя»
    months_ahead = Column(Integer, default=6)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
