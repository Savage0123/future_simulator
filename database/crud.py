"""
CRUD операции с базой данных
"""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database.db import AsyncSessionLocal, User, Goal, DailyLog, Scenario, WeeklyLetter


async def get_or_create_user(telegram_id: int, username: str = None, full_name: str = None) -> User:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        user = result.scalar_one_or_none()
        if not user:
            user = User(telegram_id=telegram_id, username=username, full_name=full_name)
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user


async def get_user(telegram_id: int) -> Optional[User]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()


async def set_premium(telegram_id: int, months: int = 1):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        user = result.scalar_one_or_none()
        if user:
            user.is_premium = True
            user.premium_until = datetime.utcnow() + timedelta(days=30 * months)
            await session.commit()


async def create_goal(telegram_id: int, title: str, category: str,
                      description: str = None, target_date: datetime = None) -> Goal:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        user = result.scalar_one_or_none()
        goal = Goal(
            user_id=user.id,
            title=title,
            category=category,
            description=description,
            target_date=target_date
        )
        session.add(goal)
        await session.commit()
        await session.refresh(goal)
        return goal


async def get_user_goals(telegram_id: int, active_only: bool = True) -> list[Goal]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        user = result.scalar_one_or_none()
        if not user:
            return []
        query = select(Goal).where(Goal.user_id == user.id)
        if active_only:
            query = query.where(Goal.is_active == True)
        result = await session.execute(query)
        return result.scalars().all()


async def add_daily_log(goal_id: int, time_spent: int, action_done: str,
                        obstacles: str, mood: int, ai_summary: str = None) -> DailyLog:
    async with AsyncSessionLocal() as session:
        log = DailyLog(
            goal_id=goal_id,
            time_spent_minutes=time_spent,
            action_done=action_done,
            obstacles=obstacles,
            mood_score=mood,
            ai_summary=ai_summary
        )
        session.add(log)
        await session.commit()
        await session.refresh(log)
        return log


async def get_goal_logs(goal_id: int, days: int = 30) -> list[DailyLog]:
    async with AsyncSessionLocal() as session:
        since = datetime.utcnow() - timedelta(days=days)
        result = await session.execute(
            select(DailyLog)
            .where(and_(DailyLog.goal_id == goal_id, DailyLog.date >= since))
            .order_by(DailyLog.date.desc())
        )
        return result.scalars().all()


async def get_goal_by_id(goal_id: int) -> Optional[Goal]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Goal).options(selectinload(Goal.user)).where(Goal.id == goal_id)
        )
        return result.scalar_one_or_none()


async def save_scenario(goal_id: int, scenario_type: str, content: str,
                        success_prob: float = None, cost_of_inaction: str = None) -> Scenario:
    async with AsyncSessionLocal() as session:
        sc = Scenario(
            goal_id=goal_id,
            scenario_type=scenario_type,
            content=content,
            success_probability=success_prob,
            cost_of_inaction=cost_of_inaction
        )
        session.add(sc)
        await session.commit()
        await session.refresh(sc)
        return sc


async def save_weekly_letter(goal_id: int, content: str, months_ahead: int = 6) -> WeeklyLetter:
    async with AsyncSessionLocal() as session:
        letter = WeeklyLetter(goal_id=goal_id, content=content, months_ahead=months_ahead)
        session.add(letter)
        await session.commit()
        await session.refresh(letter)
        return letter


async def get_all_active_goals() -> list[Goal]:
    """Для планировщика — все активные цели всех пользователей."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Goal)
            .options(selectinload(Goal.user))
            .where(Goal.is_active == True)
        )
        return result.scalars().all()
