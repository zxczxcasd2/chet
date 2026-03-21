from __future__ import annotations

from datetime import datetime

from sqlalchemy import Select, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import ErrorLog, Order, OrderStatus, Subscription, User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create(self, telegram_id: int, username: str | None, full_name: str) -> User:
        user = await self.get_by_telegram_id(telegram_id)
        if user:
            user.username = username
            user.full_name = full_name
            await self.session.flush()
            return user

        user = User(telegram_id=telegram_id, username=username, full_name=full_name)
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self.session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> User | None:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def list_active(self, limit: int = 100) -> list[User]:
        q: Select[tuple[User]] = select(User).where(User.is_blocked.is_(False)).order_by(desc(User.updated_at)).limit(limit)
        result = await self.session.execute(q)
        return list(result.scalars().all())


class SubscriptionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_id: int, starts_at: datetime, expires_at: datetime, traffic_limit_gb: int) -> Subscription:
        subscription = Subscription(
            user_id=user_id,
            starts_at=starts_at,
            expires_at=expires_at,
            traffic_limit_gb=traffic_limit_gb,
        )
        self.session.add(subscription)
        await self.session.flush()
        return subscription

    async def get_last_for_user(self, user_id: int) -> Subscription | None:
        result = await self.session.execute(
            select(Subscription).where(Subscription.user_id == user_id).order_by(desc(Subscription.expires_at)).limit(1)
        )
        return result.scalar_one_or_none()

    async def expiring_between(self, start: datetime, end: datetime) -> list[Subscription]:
        result = await self.session.execute(
            select(Subscription).where(Subscription.expires_at >= start, Subscription.expires_at < end)
        )
        return list(result.scalars().all())


class OrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        user_id: int,
        tariff_code: str,
        days: int,
        amount: int,
        payment_method,
        status: OrderStatus = OrderStatus.pending,
    ) -> Order:
        order = Order(
            user_id=user_id,
            tariff_code=tariff_code,
            days=days,
            amount=amount,
            payment_method=payment_method,
            status=status,
        )
        self.session.add(order)
        await self.session.flush()
        return order

    async def get_by_id(self, order_id: int) -> Order | None:
        result = await self.session.execute(select(Order).where(Order.id == order_id))
        return result.scalar_one_or_none()

    async def list_latest(self, limit: int = 50) -> list[Order]:
        result = await self.session.execute(select(Order).order_by(desc(Order.created_at)).limit(limit))
        return list(result.scalars().all())

    async def list_by_status(self, status: OrderStatus) -> list[Order]:
        result = await self.session.execute(select(Order).where(Order.status == status).order_by(desc(Order.created_at)))
        return list(result.scalars().all())


class ErrorLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def write(self, source: str, message: str, telegram_id: int | None = None) -> ErrorLog:
        log = ErrorLog(source=source, message=message[:4000], telegram_id=telegram_id)
        self.session.add(log)
        await self.session.flush()
        return log

    async def latest(self, limit: int = 20) -> list[ErrorLog]:
        result = await self.session.execute(select(ErrorLog).order_by(desc(ErrorLog.created_at)).limit(limit))
        return list(result.scalars().all())
