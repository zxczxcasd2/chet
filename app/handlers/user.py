from __future__ import annotations

from datetime import datetime, timezone

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.config import get_settings
from app.keyboards.common import MAIN_MENU, hiddify_kb, subscription_kb, tariffs_inline_kb
from app.services.container import build_subscription_service
from app.services.marzban_client import MarzbanClientError
from app.services.repositories import SubscriptionRepository, UserRepository
from app.utils.texts import main_menu_text, marzban_unavailable_text, tariffs_text, trial_success_text
from app.utils.time_utils import bytes_to_gb, now_tz, now_utc

router = Router(name='user')
settings = get_settings()


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    user_repo = UserRepository(session)
    await user_repo.get_or_create(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    await message.answer(main_menu_text(settings.app_name), reply_markup=MAIN_MENU)


@router.message(F.text == '🎁 Тест 1 день')
async def trial_handler(message: Message, session: AsyncSession) -> None:
    user_repo = UserRepository(session)
    user = await user_repo.get_or_create(message.from_user.id, message.from_user.username, message.from_user.full_name)

    service = build_subscription_service(session)
    try:
        link = await service.issue_trial(user)
        await message.answer(trial_success_text(link, str(settings.hiddify_download_url)), reply_markup=hiddify_kb(link))
    except ValueError:
        await message.answer('Вы уже получали тест. Нажмите «Купить VPN» или «Продлить».', reply_markup=MAIN_MENU)
    except MarzbanClientError:
        await message.answer(marzban_unavailable_text())
    finally:
        await service.marzban.close()


@router.message(F.text == '🛒 Купить VPN')
@router.message(F.text == '🔄 Продлить')
async def buy_handler(message: Message) -> None:
    await message.answer(tariffs_text(), reply_markup=tariffs_inline_kb())


@router.message(F.text == '📄 Моя подписка')
async def my_subscription(message: Message, session: AsyncSession) -> None:
    user_repo = UserRepository(session)
    sub_repo = SubscriptionRepository(session)

    user = await user_repo.get_by_telegram_id(message.from_user.id)
    if not user or not user.marzban_username:
        await message.answer('Подписка не найдена. Нажмите «Купить VPN» для оформления.', reply_markup=MAIN_MENU)
        return

    sub = await sub_repo.get_last_for_user(user.id)
    if not sub:
        await message.answer('Подписка пока не оформлена.', reply_markup=MAIN_MENU)
        return

    service = build_subscription_service(session)
    try:
        stats = await service.marzban.get_usage_stats(user.marzban_username)
    except MarzbanClientError:
        await message.answer(marzban_unavailable_text())
        await service.marzban.close()
        return

    expires_local = sub.expires_at.astimezone(now_tz(settings.timezone).tzinfo)
    remaining_days = max((sub.expires_at - now_utc()).days, 0)

    used = bytes_to_gb(int(stats.get('used_traffic', 0)))
    limit = bytes_to_gb(int(stats.get('data_limit', 0))) if int(stats.get('data_limit', 0)) > 0 else 0

    limit_text = f'{limit} ГБ' if limit > 0 else 'Безлимит'
    text = (
        '📄 <b>Ваша подписка</b>\n\n'
        f'Срок действия до: <b>{expires_local.strftime("%d.%m.%Y %H:%M")}</b>\n'
        f'Осталось дней: <b>{remaining_days}</b>\n'
        f'Использовано трафика: <b>{used} ГБ</b>\n'
        f'Лимит трафика: <b>{limit_text}</b>'
    )
    await message.answer(text, reply_markup=subscription_kb())
    await service.marzban.close()


@router.callback_query(F.data == 'open_renew')
async def open_renew(callback: CallbackQuery) -> None:
    await callback.message.answer(tariffs_text(), reply_markup=tariffs_inline_kb())
    await callback.answer()


@router.callback_query(F.data == 'resend_link')
async def resend_link(callback: CallbackQuery, session: AsyncSession) -> None:
    user_repo = UserRepository(session)
    user = await user_repo.get_by_telegram_id(callback.from_user.id)
    if not user or not user.subscription_url:
        await callback.answer('Ссылка пока не найдена', show_alert=True)
        return
    await callback.message.answer(
        trial_success_text(user.subscription_url, str(settings.hiddify_download_url)),
        reply_markup=hiddify_kb(user.subscription_url),
    )
    await callback.answer('Отправил ссылку ещё раз ✅')


@router.message(F.text == '🆘 Поддержка')
async def support_handler(message: Message) -> None:
    await message.answer(f'Напишите в поддержку: {settings.support_url}')
