#!/usr/bin/env sh
set -eu

echo "Running Alembic database migrations..."
alembic upgrade head

echo "Starting Telegram Referral Contest Bot..."
exec python -m app.main
