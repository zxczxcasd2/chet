from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.config import get_settings
from app.services.marzban_client import MarzbanClient
from app.services.repositories import OrderRepository, SubscriptionRepository, UserRepository
from app.services.subscription_service import SubscriptionService


def build_subscription_service(session: AsyncSession) -> SubscriptionService:
    settings = get_settings()
    marzban_client = MarzbanClient(
        base_url=str(settings.marzban_base_url),
        username=settings.marzban_username,
        password=settings.marzban_password,
        inbound_tag=settings.marzban_inbound_tag,
    )
    return SubscriptionService(
        marzban_client=marzban_client,
        user_repo=UserRepository(session),
        sub_repo=SubscriptionRepository(session),
        order_repo=OrderRepository(session),
    )
