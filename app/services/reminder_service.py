from __future__ import annotations

import logging
from datetime import timedelta

from aiogram import Bot

from app.db.session import SessionLocal
from app.services.repositories import SubscriptionRepository, UserRepository
from app.utils.time_utils import now_utc

logger = logging.getLogger(__name__)


class ReminderService:
    def __init__(self, bot: Bot):
        self.bot = bot

    async def run(self) -> None:
        now = now_utc()
        windows = [
            (now + timedelta(days=3), now + timedelta(days=3, minutes=30), '⏰ Ваша подписка закончится через 3 дня.'),
            (now + timedelta(days=1), now + timedelta(days=1, minutes=30), '⏰ Ваша подписка закончится через 1 день.'),
            (now - timedelta(minutes=30), now, '⚠️ Подписка закончилась. Нажмите «Продлить», чтобы продолжить пользоваться VPN.'),
        ]

        async with SessionLocal() as session:
            sub_repo = SubscriptionRepository(session)
            user_repo = UserRepository(session)
            for start, end, text in windows:
                subs = await sub_repo.expiring_between(start, end)
                for sub in subs:
                    user = await user_repo.get_by_id(sub.user_id)
                    if not user:
                        continue
                    try:
                        await self.bot.send_message(user.telegram_id, text)
                    except Exception as err:
                        logger.warning('Не отправлено напоминание пользователю %s: %s', user.telegram_id, err)

            await session.commit()
