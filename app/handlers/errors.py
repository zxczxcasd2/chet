from __future__ import annotations

import logging
import traceback

from aiogram import Router
from aiogram.types import ErrorEvent

from app.db.session import SessionLocal
from app.services.repositories import ErrorLogRepository

logger = logging.getLogger(__name__)
router = Router(name='errors')


@router.errors()
async def on_error(event: ErrorEvent) -> None:
    user_id = None
    if event.update.message and event.update.message.from_user:
        user_id = event.update.message.from_user.id

    tb = ''.join(traceback.format_exception(type(event.exception), event.exception, event.exception.__traceback__))
    logger.exception('Unhandled error: %s', event.exception)

    async with SessionLocal() as session:
        await ErrorLogRepository(session).write(source='aiogram', message=tb, telegram_id=user_id)
        await session.commit()

    if event.update.message:
        await event.update.message.answer('⚠️ Что-то пошло не так. Мы уже разбираемся. Попробуйте ещё раз.')
