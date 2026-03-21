from __future__ import annotations

from app.bot.constants import TARIFFS


def main_menu_text(app_name: str) -> str:
    return (
        f'👋 Добро пожаловать в {app_name}!\n\n'
        'Здесь вы можете взять тест, купить VPN и управлять подпиской.'
    )


def trial_success_text(link: str, hiddify_url: str) -> str:
    return (
        '✅ Тест выдан на 1 день (5 ГБ).\n\n'
        f'Ваша ссылка подписки:\n{link}\n\n'
        'Как подключиться:\n'
        f'1) Скачайте Hiddify: {hiddify_url}\n'
        '2) Откройте приложение\n'
        '3) Вставьте ссылку и нажмите Подключить'
    )


def tariffs_text() -> str:
    lines = ['💳 Выберите тариф:']
    for tariff in TARIFFS:
        lines.append(f'• {tariff.title} — {tariff.stars_price} ⭐')
    lines.append('\nОплата проходит через Telegram Stars.')
    return '\n'.join(lines)


def marzban_unavailable_text() -> str:
    return '⚠️ Сейчас есть временная проблема с VPN-сервером. Попробуйте чуть позже.'
