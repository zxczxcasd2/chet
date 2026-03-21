from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.config import get_settings
from app.bot.constants import TRIAL_DAYS, TRIAL_TRAFFIC_GB
from app.keyboards.common import ADMIN_MENU
from app.models.entities import OrderStatus
from app.services.container import build_subscription_service
from app.services.repositories import ErrorLogRepository, OrderRepository, SubscriptionRepository, UserRepository
from app.utils.time_utils import add_days, now_utc

router = Router(name='admin')
settings = get_settings()


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


@router.message(Command('admin'))
async def admin_cmd(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await message.answer('Нет доступа.')
        return
    await message.answer('Панель администратора', reply_markup=ADMIN_MENU)


@router.message(F.text == '📦 Список заказов')
async def orders_list(message: Message, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):
        return
    orders = await OrderRepository(session).list_latest(limit=20)
    if not orders:
        await message.answer('Заказов пока нет.')
        return
    lines = ['📦 Последние заказы:']
    for o in orders:
        lines.append(f'#{o.id} user={o.user_id} {o.tariff_code} {o.amount}⭐ {o.status.value}')
    await message.answer('\n'.join(lines))


@router.message(F.text == '👥 Активные пользователи')
async def active_users(message: Message, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):
        return
    users = await UserRepository(session).list_active(limit=50)
    lines = ['👥 Активные пользователи:']
    for u in users:
        lines.append(f'tg:{u.telegram_id} marzban:{u.marzban_username or "-"}')
    await message.answer('\n'.join(lines[:80]))


@router.message(F.text == '💰 Подтвердить крипто')
async def help_crypto_confirm(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    await message.answer('Используйте команду:\n/confirm_crypto <order_id> <telegram_id>')


@router.message(Command('confirm_crypto'))
async def confirm_crypto(message: Message, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 3:
        await message.answer('Формат: /confirm_crypto <order_id> <telegram_id>')
        return

    order_id, tg_id = int(parts[1]), int(parts[2])
    order_repo = OrderRepository(session)
    user_repo = UserRepository(session)

    order = await order_repo.get_by_id(order_id)
    user = await user_repo.get_by_telegram_id(tg_id)
    if not order or not user:
        await message.answer('Заказ или пользователь не найден.')
        return
    if order.status != OrderStatus.waiting_crypto:
        await message.answer('Этот заказ не в статусе ожидания крипто-оплаты.')
        return

    service = build_subscription_service(session)
    link = await service.apply_paid_order(user=user, order_id=order.id, days=order.days)
    await service.marzban.close()

    await message.answer(f'Готово. Заказ #{order.id} подтвержден.')
    await message.bot.send_message(user.telegram_id, f'✅ Крипто-оплата подтверждена!\nВаша ссылка:\n{link}')


@router.message(Command('admin_grant_trial'))
async def admin_grant_trial(message: Message, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 2:
        await message.answer('Формат: /admin_grant_trial <telegram_id>')
        return
    tg_id = int(parts[1])

    user_repo = UserRepository(session)
    sub_repo = SubscriptionRepository(session)
    user = await user_repo.get_or_create(tg_id, None, f'User {tg_id}')

    service = build_subscription_service(session)
    username = user.marzban_username or f'tg_{tg_id}'
    expire = add_days(now_utc(), TRIAL_DAYS)
    await service.marzban.create_user(username=username, expire_at=expire, data_limit_bytes=TRIAL_TRAFFIC_GB * 1024**3)
    link = await service.marzban.get_subscription_link(username)

    user.marzban_username = username
    user.subscription_url = link
    user.trial_used = True
    await sub_repo.create(user.id, now_utc(), expire, TRIAL_TRAFFIC_GB)

    await message.answer('Тест выдан вручную.')
    await message.bot.send_message(tg_id, f'🎁 Вам выдан тест от администратора.\nСсылка:\n{link}')
    await service.marzban.close()


@router.message(F.text == '🧾 Логи ошибок')
async def error_logs(message: Message, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):
        return
    logs = await ErrorLogRepository(session).latest(limit=20)
    if not logs:
        await message.answer('Логи ошибок пусты.')
        return
    text = '\n\n'.join(f'[{l.created_at}] {l.source}\n{l.message[:300]}' for l in logs)
    await message.answer(text)
