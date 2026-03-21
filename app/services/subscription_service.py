from __future__ import annotations

from datetime import datetime

from app.bot.constants import TRIAL_DAYS, TRIAL_TRAFFIC_GB
from app.models.entities import OrderStatus, PaymentMethod, User
from app.services.marzban_client import MarzbanClient
from app.services.repositories import OrderRepository, SubscriptionRepository, UserRepository
from app.utils.time_utils import add_days, now_utc


class SubscriptionService:
    def __init__(
        self,
        marzban_client: MarzbanClient,
        user_repo: UserRepository,
        sub_repo: SubscriptionRepository,
        order_repo: OrderRepository,
    ):
        self.marzban = marzban_client
        self.user_repo = user_repo
        self.sub_repo = sub_repo
        self.order_repo = order_repo

    @staticmethod
    def _build_marzban_username(telegram_id: int) -> str:
        return f'tg_{telegram_id}'

    async def issue_trial(self, user: User) -> str:
        if user.trial_used:
            raise ValueError('Тест уже был использован')

        username = user.marzban_username or self._build_marzban_username(user.telegram_id)
        start = now_utc()
        expire = add_days(start, TRIAL_DAYS)
        data_limit_bytes = TRIAL_TRAFFIC_GB * 1024**3

        try:
            await self.marzban.get_user(username)
            await self.marzban.modify_user(username, expire_at=expire, data_limit_bytes=data_limit_bytes, status='active')
        except Exception:
            await self.marzban.create_user(username=username, expire_at=expire, data_limit_bytes=data_limit_bytes)

        link = await self.marzban.get_subscription_link(username)

        user.marzban_username = username
        user.subscription_url = link
        user.trial_used = True
        await self.sub_repo.create(user.id, start, expire, TRIAL_TRAFFIC_GB)
        return link

    async def apply_paid_order(
        self,
        user: User,
        order_id: int,
        days: int,
        traffic_limit_gb: int = 0,
        paid_at: datetime | None = None,
    ) -> str:
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            raise ValueError('Заказ не найден')

        username = user.marzban_username or self._build_marzban_username(user.telegram_id)
        last_sub = await self.sub_repo.get_last_for_user(user.id)
        start = now_utc() if not last_sub or last_sub.expires_at <= now_utc() else last_sub.expires_at
        expire = add_days(start, days)

        data_limit = traffic_limit_gb * 1024**3 if traffic_limit_gb > 0 else 0

        try:
            await self.marzban.get_user(username)
            await self.marzban.modify_user(username, expire_at=expire, data_limit_bytes=data_limit, status='active')
        except Exception:
            await self.marzban.create_user(username=username, expire_at=expire, data_limit_bytes=data_limit)

        link = await self.marzban.get_subscription_link(username)

        user.marzban_username = username
        user.subscription_url = link

        order.status = OrderStatus.paid
        if paid_at:
            order.comment = f'paid_at={paid_at.isoformat()}'

        await self.sub_repo.create(user.id, start, expire, traffic_limit_gb)
        return link

    async def create_crypto_order(self, user_id: int, tariff_code: str, days: int, amount: int):
        return await self.order_repo.create(
            user_id=user_id,
            tariff_code=tariff_code,
            days=days,
            amount=amount,
            payment_method=PaymentMethod.crypto_stub,
            status=OrderStatus.waiting_crypto,
        )
