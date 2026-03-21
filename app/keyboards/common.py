from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from app.bot.constants import TARIFFS


MAIN_MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='🛒 Купить VPN'), KeyboardButton(text='🎁 Тест 1 день')],
        [KeyboardButton(text='📄 Моя подписка'), KeyboardButton(text='🔄 Продлить')],
        [KeyboardButton(text='🆘 Поддержка')],
    ],
    resize_keyboard=True,
)


ADMIN_MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='📦 Список заказов'), KeyboardButton(text='👥 Активные пользователи')],
        [KeyboardButton(text='🧪 Выдать тест'), KeyboardButton(text='⏳ Продлить вручную')],
        [KeyboardButton(text='⛔ Заблокировать'), KeyboardButton(text='🔁 Переслать ссылку')],
        [KeyboardButton(text='💰 Подтвердить крипто'), KeyboardButton(text='🧾 Логи ошибок')],
    ],
    resize_keyboard=True,
)


def tariffs_inline_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f'{item.title} — {item.stars_price}⭐', callback_data=f'buy:{item.code}')]
        for item in TARIFFS
    ]
    buttons.append([InlineKeyboardButton(text='💸 Крипто (ручное подтверждение)', callback_data='buy_crypto')])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def subscription_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='🔄 Продлить', callback_data='open_renew')],
            [InlineKeyboardButton(text='🔗 Получить ссылку ещё раз', callback_data='resend_link')],
        ]
    )


def hiddify_kb(link: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='🚀 Открыть в Hiddify', url=f'hiddify://import/{link}')],
            [InlineKeyboardButton(text='📋 Скопировать ссылку', url=link)],
        ]
    )
