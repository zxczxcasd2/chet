from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.config import get_settings
from app.bot.constants import TARIFF_MAP
from app.models.entities import OrderStatus, PaymentMethod
from app.services.container import build_subscription_service
from app.services.repositories import OrderRepository, UserRepository

router = Router(name='payments')
settings = get_settings()


@router.callback_query(F.data.startswith('buy:'))
async def buy_stars(callback: CallbackQuery, session: AsyncSession) -> None:
    tariff_code = callback.data.split(':', maxsplit=1)[1]
    tariff = TARIFF_MAP.get(tariff_code)
    if not tariff:
        await callback.answer('Неизвестный тариф', show_alert=True)
        return

    user_repo = UserRepository(session)
    order_repo = OrderRepository(session)
    user = await user_repo.get_or_create(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
    order = await order_repo.create(
        user_id=user.id,
        tariff_code=tariff.code,
        days=tariff.days,
        amount=tariff.stars_price,
        payment_method=PaymentMethod.stars,
        status=OrderStatus.pending,
    )

    prices = [LabeledPrice(label=f'{settings.app_name} {tariff.title}', amount=tariff.stars_price)]
    await callback.bot.send_invoice(
        chat_id=callback.from_user.id,
        title=f'Подписка {tariff.title}',
        description=f'VPN-подписка {tariff.title} для {settings.app_name}',
        payload=f'order:{order.id}',
        currency=settings.stars_currency,
        prices=prices,
        provider_token=settings.stars_provider_token,
    )
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout(pre_checkout_query: PreCheckoutQuery) -> None:
    await pre_checkout_query.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: Message, session: AsyncSession) -> None:
    payload = message.successful_payment.invoice_payload
    if not payload.startswith('order:'):
        await message.answer('Ошибка оплаты: не найден payload заказа.')
        return

    order_id = int(payload.split(':', 1)[1])
    order_repo = OrderRepository(session)
    user_repo = UserRepository(session)

    order = await order_repo.get_by_id(order_id)
    user = await user_repo.get_by_telegram_id(message.from_user.id)
    if not order or not user:
        await message.answer('Оплата получена, но заказ не найден. Напишите в поддержку.')
        return

    order.telegram_payment_charge_id = message.successful_payment.telegram_payment_charge_id
    order.provider_payment_charge_id = message.successful_payment.provider_payment_charge_id

    service = build_subscription_service(session)
    try:
        link = await service.apply_paid_order(user=user, order_id=order.id, days=order.days)
    except Exception:
        await message.answer('Оплата прошла, но возникла временная ошибка выдачи. Поддержка уже поможет вам.')
        await service.marzban.close()
        return

    await message.answer(
        '✅ Оплата прошла успешно!\n\n'
        f'Ваша ссылка:\n{link}\n\n'
        f'Скачайте Hiddify: {settings.hiddify_download_url}\n'
        'Вставьте ссылку и нажмите Подключить.'
    )
    await service.marzban.close()


@router.callback_query(F.data == 'buy_crypto')
async def buy_crypto_stub(callback: CallbackQuery, session: AsyncSession) -> None:
    user_repo = UserRepository(session)
    user = await user_repo.get_or_create(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)

    tariff = TARIFF_MAP['plan_30']
    service = build_subscription_service(session)
    order = await service.create_crypto_order(user.id, tariff.code, tariff.days, tariff.stars_price)
    await service.marzban.close()

    await callback.message.answer(
        '🧾 Создан крипто-заказ (режим MVP):\n'
        f'Номер заказа: <b>{order.id}</b>\n'
        'Статус: <b>ожидает оплату</b>\n\n'
        'После оплаты админ подтвердит заказ вручную.'
    )
    await callback.answer()
