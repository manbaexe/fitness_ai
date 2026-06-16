# Fitness AI — Nutrition Tracker & AI Coach

An AI-powered nutrition tracking system that lets users log meals via natural conversation. Built with a conversational AI agent (Llama 3.3 70B via NVIDIA NIM) that understands food, estimates macros, and tracks daily nutrition against personalized TDEE targets.

**Live interface:** Telegram bot — send text or voice messages to log meals.

## Architecture

```
┌─────────────────────────────────────┐
│   Telegram Bot / REST API clients   │
└──────────────────┬──────────────────┘
                   │ HTTP (webhook / REST)
                   ▼
┌─────────────────────────────────────┐
│         FastAPI (api/)              │
│  • REST endpoints (CRUD)            │
│  • /chat (AI conversation)          │
│  • /webhook/telegram                │
└──────────────────┬──────────────────┘
                   │
        ┌──────────┴──────────┐
        ▼                     ▼
┌──────────────┐    ┌──────────────────┐
│  Agent Loop  │    │  Service Layer   │
│  (agent/)    │    │  (services/)     │
│  LLM + Tools │───▶│  Business logic  │
└──────────────┘    └────────┬─────────┘
                             │
                             ▼
                   ┌──────────────────┐
                   │   Supabase       │
                   │   (PostgreSQL)   │
                   └──────────────────┘
```

## Features

- **Conversational meal logging** — "I had 2 eggs and toast for breakfast"
- **Automatic macro estimation** — AI breaks down meals into components with calories/protein/carbs/fat
- **TDEE & macro targets** — Mifflin-St Jeor formula with goal-based adjustments (cut/maintain/bulk)
- **Frequent meals** — Save templates for repeated meals, log with one command
- **Voice support** — Send voice notes on Telegram, transcribed via NVIDIA Parakeet ASR
- **Food normalization** — Canonical food entries prevent duplicates, learn your portions
- **Full REST API** — Every operation available as a standard endpoint for frontend integration

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | Llama 3.3 70B (NVIDIA NIM, OpenAI-compatible) |
| Speech-to-Text | NVIDIA Parakeet CTC 1.1B ASR |
| API Framework | FastAPI |
| Database | Supabase (PostgreSQL + PostgREST) |
| Interface | Telegram Bot (webhook) |
| Deployment | Railway / Render |

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/users` | Create user profile |
| GET | `/users/{id}` | Get user profile |
| PATCH | `/users/{id}` | Update profile |
| POST | `/meals` | Log a meal |
| GET | `/meals?user_id=&days=` | Meal history |
| GET | `/meals/{id}` | Get single meal |
| PATCH | `/meals/{id}` | Update meal |
| DELETE | `/meals/{id}` | Delete meal |
| POST | `/meals/{id}/items` | Add items to meal |
| DELETE | `/meals/{id}/items/{item_id}` | Delete item |
| GET | `/summary/daily?user_id=&date=` | Daily macro summary |
| GET | `/summary/range?user_id=&start=&end=` | Range summary |
| POST | `/frequent-meals` | Save meal template |
| GET | `/frequent-meals?user_id=` | List templates |
| POST | `/frequent-meals/{id}/log` | Log from template |
| DELETE | `/frequent-meals/{id}` | Delete template |
| GET | `/foods?user_id=` | List user's foods |
| POST | `/chat` | AI conversation endpoint |
| GET | `/health` | Health check |

## Setup

```bash
# Clone
git clone https://github.com/YOUR_USERNAME/fitness-ai.git
cd fitness-ai

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Fill in your API keys in .env

# Run locally
uvicorn api.app:app --reload --port 8000
```

## Environment Variables

| Variable | Required | Source |
|----------|----------|--------|
| `SUPABASE_URL` | Yes | Supabase dashboard |
| `SUPABASE_KEY` | Yes | Supabase dashboard |
| `NVIDIA_API_KEY` | Yes | build.nvidia.com |
| `TELEGRAM_BOT_TOKEN` | Yes | @BotFather on Telegram |
| `BASE_URL` | Yes (deploy) | Your deployed app URL |

## Deploy

The app is deploy-ready with the included `Procfile`:

```bash
# Railway
railway login
railway init
railway up

# Set env vars in Railway dashboard, then the webhook auto-registers on boot
```

## Project Structure

```
fitness_ai/
├── api/
│   ├── app.py              # FastAPI app + lifespan (webhook registration)
│   ├── schemas.py          # Pydantic request/response models
│   └── routes/
│       ├── users.py        # User CRUD
│       ├── meals.py        # Meal CRUD
│       ├── frequent_meals.py
│       ├── summary.py      # Daily/range nutrition summaries
│       ├── foods.py        # Food entries
│       ├── chat.py         # AI conversation endpoint
│       └── telegram.py     # Telegram webhook handler
├── agent/
│   ├── core.py             # LLM agent loop (NVIDIA NIM)
│   ├── tools.py            # Tool declarations & dispatcher
│   └── prompts.py          # System prompt
├── services/
│   ├── user_service.py     # User profiles & TDEE calculations
│   ├── meal_service.py     # Meal logging & queries
│   └── food_service.py     # Food normalization
├── db/
│   └── client.py           # Supabase REST client
├── config.py               # Environment & config
├── main.py                 # CLI entry point (legacy)
├── Procfile                # Deployment process command
└── requirements.txt
```