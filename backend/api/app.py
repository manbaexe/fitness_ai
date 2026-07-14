"""FastAPI application — entry point for the fitness AI API."""

import os
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import users, meals, frequent_meals, summary, foods, chat
from api.routes import telegram


@asynccontextmanager
async def lifespan(app: FastAPI):
    """On startup: register Telegram webhook if BOT_TOKEN is set."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    base_url = os.getenv("BASE_URL")
    if token and base_url:
        webhook_url = f"{base_url}/webhook/telegram"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"https://api.telegram.org/bot{token}/setWebhook",
                json={"url": webhook_url},
            )
            print(f"Telegram webhook registration: {resp.json()}")
    yield


app = FastAPI(
    title="Fitness AI API",
    description="Nutrition tracking & AI coach API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow the frontend (local dev + production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        os.getenv("FRONTEND_URL", "http://localhost:3000"),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
