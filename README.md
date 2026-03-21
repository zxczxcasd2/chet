# LumoConnect VPN Bot (MVP)

Полноценный MVP Telegram-бота на **aiogram 3** для продажи VPN-подписок через **Marzban API**.

## Что умеет бот

- `/start` и главное меню
- Бесплатный тест 1 день, 5 ГБ, только 1 раз на Telegram ID
- Покупка/продление через Telegram Stars
- Архитектура под крипто-оплату + рабочая заглушка с ручным подтверждением админом
- «Моя подписка» (срок, остаток дней, трафик, лимит, повторная выдача ссылки)
- Автонапоминания: за 3 дня, за 1 день, после окончания
- Админ-команды: заказы, пользователи, ручная выдача/продление, блокировка, подтверждение крипто, логи
- Логи в файл `logs/bot.log` и в консоль

---

## Стек

- Python 3.11/3.12
- aiogram 3 (long polling)
- httpx
- SQLAlchemy + SQLite (легко перейти на PostgreSQL)
- APScheduler
- pydantic-settings + `.env`

---

## Важное про Marzban API

В коде используется стандартная схема API Marzban:

- `POST /api/admin/token`
- `POST /api/user`
- `GET /api/user/{username}`
- `PUT /api/user/{username}`

Если у вас другая версия/форк Marzban, проверьте `https://panel.lumoconnect.ru/docs` или `.../redoc` и при необходимости скорректируйте `app/services/marzban_client.py`.

---

## Важное про Telegram Stars

Бот использует официальный механизм инвойсов Telegram (`sendInvoice`) с валютой `XTR`.

- На стороне BotFather бот должен иметь возможность принимать платежи.
- Для Stars обычно используется `currency=XTR`.
- `STARS_PROVIDER_TOKEN` оставлен в `.env` на случай изменений Bot API (в некоторых сценариях может быть пустым).

---

## Структура проекта

```text
app/
  bot/
  handlers/
  keyboards/
  services/
  db/
  models/
  middlewares/
  utils/
main.py
.env.example
requirements.txt
install.sh
deploy/lumoconnect-bot.service
```

---

## Быстрый запуск (Ubuntu)

### 1) Установите Python

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
```

### 2) Скопируйте проект

```bash
git clone <YOUR_REPO_URL> lumoconnect-bot
cd lumoconnect-bot
```

### 3) Установите зависимости

```bash
./install.sh
```

### 4) Заполните `.env`

```bash
cp .env.example .env
nano .env
```

### 5) Запустите локально

```bash
source .venv/bin/activate
python main.py
```

Если бот запущен — в логах увидите `Bot started in long polling mode`.

---

## Запуск на Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python main.py
```

---

## Настройка systemd автозапуска (Ubuntu)

1. Положите проект в `/opt/lumoconnect-bot`.
2. Скопируйте unit:

```bash
sudo cp deploy/lumoconnect-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable lumoconnect-bot
sudo systemctl start lumoconnect-bot
sudo systemctl status lumoconnect-bot
```

3. Логи:

```bash
journalctl -u lumoconnect-bot -f
```

---

## Как получить BOT_TOKEN

1. Откройте `@BotFather`
2. `/newbot`
3. Скопируйте токен в `.env` → `BOT_TOKEN`
4. Юзернейм бота укажите в `BOT_USERNAME`

---

## ADMIN_IDS

`ADMIN_IDS` — это Telegram ID админов через запятую.

Пример:

```env
ADMIN_IDS=123456789,987654321
```

---

## Как проверить работу MVP вручную

1. Нажмите `/start`
2. Нажмите `Тест 1 день`:
   - должен создаться пользователь в Marzban
   - должна прийти ссылка подписки
3. Нажмите `Купить VPN` и оплатите Stars
4. После оплаты бот отправит ссылку и инструкцию
5. Проверьте `Моя подписка`
6. Проверьте напоминания (или уменьшите интервал в scheduler для теста)

---

## Админ-команды

- `/admin` — меню администратора
- `/confirm_crypto <order_id> <telegram_id>` — подтверждение крипто-оплаты
- `/admin_grant_trial <telegram_id>` — выдать тест вручную

В MVP часть админ-пунктов сделана через команды и меню; при желании легко расширить FSM-сценариями.

---

## Как добавить реальную крипто-платежку потом

Сейчас в проекте уже есть:

- создание крипто-заказа
- статус `waiting_crypto`
- ручное подтверждение админом

Чтобы подключить Crypto Bot/другой провайдер:

1. Добавьте клиент API провайдера в `app/services/`
2. При создании заказа создавайте invoice у провайдера
3. Добавьте webhook/polling статуса платежа
4. При статусе `paid` вызывайте `SubscriptionService.apply_paid_order(...)`

---

## Безопасность и отказоустойчивость

- Все ключи только в `.env`
- Нет хардкода токенов
- Ошибки логируются, бот не падает от единичной ошибки
- Если Marzban недоступен — пользователь получает понятное сообщение

