# Pocket Option hybrid bot — docker-compose + ngrok example (demo/paper only)

This repository contains a scaffold for a Telegram-based hybrid options bot that uses a shared Pocket Option demo account (no OAuth). The project uses an unofficial client (pocketoptionapi-async) to place binary trades on Pocket Option in demo mode. Use demo accounts only while developing.

Contents
- Dockerfile, docker-compose.yml — containerized services (webapp, bot, ngrok)
- webapp.py — FastAPI webapp with execute endpoint
- telegram_bot.py — aiogram-based Telegram bot that posts signals and handles callbacks
- broker_adapter.py — Pocket Option adapter using pocketoptionapi-async (falls back to simulator)
- models.py, crypto_utils.py — minimal DB and encryption utilities
- .env.example — example environment variables
- requirements.txt

Quickstart
1) Copy .env.example -> .env and fill values (TELEGRAM_BOT_TOKEN, FERNET_KEY, POCKET_SESSION_TOKEN, NGROK_AUTHTOKEN optional).

2) Build and run with Docker Compose:
   docker-compose up --build

3) The webapp will be available at http://localhost:8000 and the bot will run and connect via long-polling.

Generating an archive (tar.gz / zip)
A helper script create_archive.sh is included to generate project.tar.gz and project.zip locally inside the container or on your host. Run:

  ./create_archive.sh

Security & notes
- Pocket Option has no official public API; this uses an unofficial client and session-based auth (session token). Use demo accounts only.
- Do NOT store real credentials in the repo. .env.example is provided instead of .env.
- In production, store secrets in a vault or KMS and follow security best practices.
