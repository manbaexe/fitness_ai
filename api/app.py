"""FastAPI application — entry point for the fitness AI API."""

import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI
from config import TELEGRAM_BOT_TOKEN
from api.routes import users, meals, frequent_meals, summary, foods, chat
from api.routes import telegram


@asynccontextmanager
async def lifespan(app: FastAPI):
    """On startup: register Telegram webhook if BOT_TOKEN is set."""
    if TELEGRAM_BOT_TOKEN:
        # Webhook URL will be set via env var after deploy
        import os
        base_url = os.getenv("BASE_URL")  # e.g. https://your-app.railway.app
        if base_url:
            webhook_url = f"{base_url}/webhook/telegram"
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/setWebhook",
                    json={"url": webhook_url},
                )
    yield


app = FastAPI(
    title="Fitness AI API",
    description="Nutrition tracking & AI coach API",
    version="1.0.0",
    lifespan=lifespan,
)

# Register all routers
app.include_router(users.router)
app.include_router(meals.router)
app.include_router(frequent_meals.router)
app.include_router(summary.router)
app.include_router(foods.router)
app.include_router(chat.router)
app.include_router(telegram.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
