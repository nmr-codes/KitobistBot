# Kitobist Telegram Referral Contest Bot

Production-ready Telegram Referral Contest Bot built with **Python 3.11+**, **aiogram 3.x**, **SQLAlchemy 2.0 (asyncpg)**, **Alembic**, and **Supabase PostgreSQL**.

## Architecture

- **Handlers (`app/handlers/`):** Thin Telegram update handlers for user onboarding, contest sections, and the `/admin` panel.
- **Services (`app/services/`):** Core business logic for referral qualification, subscription verification, leaderboard formatting, broadcasts, exports, and dynamic settings.
- **Repositories (`app/repositories/`):** Encapsulated async SQLAlchemy queries and transactional helpers.
- **Database (`app/database/`):** SQLAlchemy 2.0 models, async engine with Supabase SSL & PgBouncer pooler support, and PostgreSQL-backed FSM storage (used automatically when `REDIS_URL` is unset).
- **Middlewares (`app/middlewares/`):** Per-update transactional DB session injection, server-side `AdminMiddleware`, and `SubscriptionMiddleware`.

---

## 1. Creating a Telegram Bot via BotFather

1. Open [@BotFather](https://t.me/BotFather) in Telegram.
2. Send `/newbot`, choose a display name (e.g., `Kitobist Konkurs Bot`) and a username ending in `bot`.
3. Copy the HTTP API token provided by BotFather.

## 2. Configuring the Bot Token

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Set `BOT_TOKEN` in `.env`:

```env
BOT_TOKEN=1234567890:AAYourActualBotTokenHere
```

## 3. Configuring Supabase PostgreSQL

1. Create a project in [Supabase](https://supabase.com).
2. Go to **Project Settings → Database → Connection String (URI)**.
3. Choose either:
   - **Direct connection (port 5432):**
     ```env
     DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@db.YOUR_PROJECT_REF.supabase.co:5432/postgres
     DB_SSL_MODE=require
     DB_POOLER_MODE=false
     ```
   - **Transaction Pooler (port 6543, PgBouncer):**
     ```env
     DATABASE_URL=postgresql+asyncpg://postgres.YOUR_PROJECT_REF:YOUR_PASSWORD@aws-0-eu-central-1.pooler.supabase.com:6543/postgres
     DB_SSL_MODE=require
     DB_POOLER_MODE=true
     ```

## 4. Finding and Configuring Channel IDs

1. Forward any message from your target channel to [@userinfobot](https://t.me/userinfobot) or [@RawDataBot](https://t.me/RawDataBot) to get the `forward_from_chat.id` (e.g., `-1001234567890`).
2. Add channels dynamically from the bot's `/admin` → **📢 Kanallar** → **➕ Kanal qo'shish** menu.

## 5. Adding the Bot as Administrator to Mandatory Channels

**Required:** Telegram's `getChatMember` API requires the bot to be an **Administrator** in every mandatory channel.

1. Open Channel Settings → **Administrators** → **Add Admin**.
2. Search for your bot's `@username` and add it.
3. No destructive permissions are required (default minimal admin rights or Invite Users is sufficient).

## 6. Setting Admin Telegram IDs

Find your numeric Telegram ID via [@userinfobot](https://t.me/userinfobot) and set `ADMIN_IDS` in `.env`:

```env
ADMIN_IDS=123456789,987654321
```

Server-side `AdminMiddleware` enforces this list on every `/admin` command and `admin:*` callback.

## 7. Running Alembic Migrations

Ensure `.env` is configured, then apply migrations to Supabase PostgreSQL:

```bash
alembic upgrade head
```

To create a new migration after model changes:

```bash
alembic revision --autogenerate -m "describe_change"
```

## 8. Starting the Bot Locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
python -m app.main
```

Run tests:

```bash
pytest
```

## 9. Deploying with Docker (VPS)

1. Copy `.env.example` to `.env` and fill in production values.
2. Build and start the container (runs `alembic upgrade head` automatically before starting the bot):

```bash
docker compose up -d --build
```

3. View logs:

```bash
docker compose logs -f bot
```

4. Stop gracefully:

```bash
docker compose down
```

## 10. Deploying on Render

The repository includes a [render.yaml](render.yaml) Blueprint and a built-in `/health` HTTP endpoint (automatically enabled when Render sets `PORT`).

1. Push your code to GitHub.
2. In the **Render Dashboard**, click **New → Blueprint** (or **New → Web Service**) and connect your repository.
3. Set the required secret environment variables:
   - `BOT_TOKEN`: Your Telegram bot token from `@BotFather`.
   - `ADMIN_IDS`: Comma-separated Telegram user IDs.
   - `DATABASE_URL`: Your Supabase **Session** or **Transaction Pooler** URI (`postgresql+asyncpg://...`).
   - `DB_SSL_MODE=require` and `DB_POOLER_MODE=true` (if using Transaction Pooler port `6543`).
4. Render will run `pip install --upgrade pip && pip install .` during build, then `alembic upgrade head && python -m app.main` on startup.

> **Note:** On Render's Free Web Service tier, services spin down after 15 minutes of inactivity without incoming HTTP traffic. For 24/7 uninterrupted bot polling, use a paid **Background Worker** or keep the `/health` endpoint pinged.

## 11. Backing Up and Restoring the Database

### Backup (pg_dump)

```bash
pg_dump "postgresql://postgres:YOUR_PASSWORD@db.YOUR_PROJECT_REF.supabase.co:5432/postgres?sslmode=require" \
  --format=custom --file=kitobist_backup_$(date +%Y%m%d).dump
```

### Restore (pg_restore)

```bash
pg_restore --clean --if-exists --no-owner \
  --dbname="postgresql://postgres:YOUR_PASSWORD@db.YOUR_PROJECT_REF.supabase.co:5432/postgres?sslmode=require" \
  kitobist_backup_YYYYMMDD.dump
```
