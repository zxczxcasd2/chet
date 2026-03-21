#!/usr/bin/env bash
set -e

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo 'Готово. Скопируйте .env.example в .env и заполните значения.'
echo 'Запуск: source .venv/bin/activate && python main.py'
