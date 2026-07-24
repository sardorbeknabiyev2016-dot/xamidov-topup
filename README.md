# Free Fire Diamond Top-Up Bot

A production-ready Telegram bot for selling Free Fire diamonds with automatic
Click / Payme payment verification, built with Clean Architecture.

## Stack

- **Python 3.12**, fully async
- **aiogram 3** — Telegram bot
- **FastAPI** — payment provider webhooks (Click & Payme)
- **PostgreSQL** + **SQLAlchemy 2.0 (async)** + **Alembic**
- **Docker / Docker Compose**

## Architecture

```
app/
  config.py, logger.py            # cross-cutting concerns
  domain/                         # enums, pure domain rules
  infrastructure/
    models.py                     # SQLAlchemy ORM models
    repositories/                 # data access, one per aggregate
  payments/                       # Click & Payme provider adapters
  services/                       # business logic (order, user, product, stats, broadcast)
  bot/
    handlers/                     # aiogram routers (user + admin)
    keyboards/, states/, middlewares/
    dispatcher.py, main.py         # bot process entrypoint
  api/
    routes/                       # FastAPI webhook endpoints
    notifier.py                   # sends Telegram messages from the API process
    main.py                       # API process entrypoint
```

The **bot** and **API** run as two separate processes/containers, sharing the
same PostgreSQL database and business logic (`services/`). The API notifies
users and admins via a lightweight `aiogram.Bot` instance created per request
(`app/api/notifier.py`) — no shared in-memory state is required between the
two processes.

## Flow

1. User sends `/start` → sees the main menu.
2. **Buy Diamonds** → enters Free Fire UID → picks a diamond package → picks
   **Click** or **Payme** → bot creates a `pending` order and sends a "Pay Now" link.
3. User pays on Click/Payme's own page.
4. Click/Payme calls our webhook (`/webhooks/click`, `/webhooks/payme`).
   The API verifies the signature, marks the order `paid`, and:
   - notifies the user that payment was received,
   - posts the order card to the admin group/admins with
     **✅ Diamonds Sent** / **❌ Cancel Order** buttons.
5. Admin taps **✅ Diamonds Sent** → order becomes `completed`, user is notified.
   Admin taps **❌ Cancel Order** → prompted for a reason → order becomes
   `cancelled`, user is notified with the reason.

## Admin panel (`/admin`, admins only)

- **Dashboard** — entry menu
- **Orders** — paginated list + detail view + Diamonds Sent / Cancel
- **Users** — paginated list + ban/unban
- **Products & Prices** — add, edit, activate/deactivate, delete packages
- **Statistics** — users, orders, revenue (today / 7 days / total)
- **Broadcast** — compose → preview → confirm → send to all users
- **Settings** — support username, welcome message

## Local setup

1. Copy `.env.example` to `.env` and fill in real values:
   - `BOT_TOKEN` from [@BotFather](https://t.me/BotFather)
   - `ADMIN_IDS` — your Telegram numeric user ID(s)
   - `CLICK_*` / `PAYME_*` — credentials from your merchant cabinets
   - `WEBHOOK_BASE_URL` — a public HTTPS URL that forwards to the `api` service
     (e.g. behind nginx/Caddy or a tunnel in development)

2. Build and start everything:

   ```bash
   docker compose up --build
   ```

   This starts PostgreSQL, runs Alembic migrations + seeds default diamond
   packages (`migrate` one-off service), then starts the `bot` and `api`
   services.

3. Register the webhook URLs in your Click/Payme merchant cabinets:
   - Click: `https://yourdomain.com/webhooks/click/`
   - Payme: `https://yourdomain.com/webhooks/payme/`

## Running without Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit values, point DATABASE_URL at a local Postgres
alembic upgrade head
python -m app.seed
python -m app.bot.main            # terminal 1
uvicorn app.api.main:app --reload # terminal 2
```

## Notes on payment providers

- **Click**: signature is `MD5(click_trans_id + service_id + secret_key +
  merchant_trans_id + [merchant_prepare_id +] amount + action + sign_time)`,
  verified in `app/payments/click.py`.
- **Payme**: webhook auth is HTTP Basic (`Paycom:<PAYME_KEY>`), verified in
  `app/payments/payme.py`. Amounts are in *tiyin* (1 UZS = 100 tiyin).
- Both integrations persist every provider transaction in
  `payment_transactions` so Prepare/Create is idempotent and safe to retry.
