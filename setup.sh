#!/usr/bin/env bash
set -euo pipefail

# создание виртуального окружения
if [ ! -d .venv ]; then
  python3.13 -m venv .venv
fi

# активация окружения
source .venv/bin/activate

# установка зависимостей
pip install -r requirements.txt

# миграции
python src/manage.py makemigrations api
python src/manage.py migrate --noinput

if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  # создание суперпользователя
  python src/manage.py createsuperuser --noinput || true
fi

if [ "${1:-}" = "--seed" ]; then
  # демо данные
  python src/manage.py seed_demo
fi
