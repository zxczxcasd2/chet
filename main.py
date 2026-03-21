from __future__ import annotations

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.bot.config import get_settings
from app.bot.factory import create_bot_and_dispatcher
from app.db.init_db import init_db
from app.services.reminder_service import ReminderService
from app.utils.logger import setup_logging


async def main() -> None:
    setup_logging()
    settings = get_settings()

    await init_db()

    bot, dp = create_bot_and_dispatcher(settings)
    reminder = ReminderService(bot)

    scheduler = AsyncIOScheduler(timezone=settings.timezone)
    scheduler.add_job(reminder.run, IntervalTrigger(minutes=30), id='subscription_reminders', replace_existing=True)
    scheduler.start()

    logging.info('Bot started in long polling mode')
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


if __name__ == '__main__':
    asyncio.run(main())
