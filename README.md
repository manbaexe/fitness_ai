# Fitness AI

AI-powered nutrition tracking — log meals with natural language and hit your macro targets.

## Project Structure

```
fitness_ai/
├── backend/       # FastAPI + NVIDIA NIM agent + Supabase
│   ├── api/       # FastAPI routes
│   ├── agent/     # LLM agent (tool-calling loop)
│   ├── services/  # Business logic
│   ├── db/        # Supabase REST client
│   └── config.py  # Environment config
├── frontend/      # Next.js web app (PWA)
│   ├── src/app/   # Pages (App Router)
│   ├── src/components/
│   ├── src/hooks/
│   └── src/lib/   # API client, Supabase, utils
└── .gitignore
```

## Getting Started

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
# Create a .env file with your keys (see Environment Variables below)
uvicorn api.app:app --reload
```

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local  # fill in your keys
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Environment Variables

### Backend (.env in backend/)
- `SUPABASE_URL` — Your Supabase project URL
- `SUPABASE_KEY` — Supabase anon key
- `NVIDIA_API_KEY` — NVIDIA NIM API key (for Llama 3.3 70B + ASR)
- `TELEGRAM_BOT_TOKEN` — Telegram bot token (from @BotFather)
- `BASE_URL` — Public HTTPS URL for the backend (for webhook registration)
- `FRONTEND_URL` — Frontend URL for CORS (defaults to http://localhost:3000)

### Frontend (.env.local in frontend/)
- `NEXT_PUBLIC_SUPABASE_URL` — Same Supabase project URL
- `NEXT_PUBLIC_SUPABASE_ANON_KEY` — Same Supabase anon key
- `NEXT_PUBLIC_API_URL` — Backend URL (e.g. http://localhost:8000)

## Database Setup

Add an `auth_id` column to your `users` table in Supabase:

```sql
ALTER TABLE users ADD COLUMN auth_id TEXT UNIQUE;
```

## Features

- **Conversational meal logging** — "I had 2 eggs and toast for breakfast"
- **Automatic macro estimation** — AI breaks down meals into components
- **TDEE & macro targets** — Mifflin-St Jeor with goal adjustments
- **Frequent meals** — Save templates, log with one tap
- **Voice support** — Telegram voice notes transcribed via NVIDIA ASR
- **Web app (PWA)** — Installable, mobile-first, works offline

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | Llama 3.3 70B via NVIDIA NIM |
| Speech-to-Text | NVIDIA Parakeet CTC 1.1B |
| Backend | FastAPI + Python |
| Database | Supabase (PostgreSQL) |
| Frontend | Next.js 14, Tailwind CSS, TanStack Query |
| Auth | Supabase Auth (magic link + Google) |
| Bot | Telegram (webhook) |

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/users` | Create user profile |
| GET | `/users/{id}` | Get user profile |
| GET | `/users/by-auth/{auth_id}` | Get user by auth ID |
| PATCH | `/users/{id}` | Update profile |
| POST | `/meals` | Log a meal |
| GET | `/meals?user_id=&days=` | Meal history |
| DELETE | `/meals/{id}` | Delete meal |
| GET | `/summary/daily?user_id=&date=` | Daily macro summary |
| POST | `/frequent-meals` | Save meal template |
| GET | `/frequent-meals?user_id=` | List templates |
| POST | `/frequent-meals/{id}/log` | Log from template |
| POST | `/chat` | AI conversation endpoint |
| GET | `/health` | Health check |
