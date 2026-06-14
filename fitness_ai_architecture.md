# Fitness AI — Complete Technical Ownership Guide

**Purpose:** This document exists so that you can explain every design choice, trace any data flow, debug any failure, and extend any feature in this project — without needing to ask Claude Code "why did you write it this way?"

---

## Part 1: What This Project Is

Fitness AI is a CLI chatbot that lets you log meals and track macros through natural conversation. Instead of manually searching food databases and entering grams like MyFitnessPal, you type "I had rice and dal for lunch" and the AI estimates the macros, logs everything to a database, and tells you how you're tracking against your daily targets.

The core insight: an LLM can act as both the user interface (understanding natural language) AND the nutritionist (estimating portion sizes and macros for Indian food). The structured data still lives in a proper database — the LLM is just the bridge between human language and database operations.

---

## Part 2: High-Level Architecture

There are five layers, each with exactly one job. Data flows top-to-bottom on writes, bottom-to-top on reads.

```
┌─────────────────────────────────────────────────┐
│              main.py (Entry Point)               │
│  Job: Onboard user, run the input/output loop    │
└────────────────────┬────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────┐
│            agent/ (AI Brain Layer)               │
│  Job: Talk to the LLM, route tool calls          │
│                                                  │
│  prompts.py — What the AI knows and must follow  │
│  tools.py   — What functions the AI can call     │
│  core.py    — The conversation engine            │
└────────────────────┬────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────┐
│          services/ (Business Logic)              │
│  Job: Calculations, validation, orchestration    │
│                                                  │
│  user_service.py — Profile, TDEE, macro targets  │
│  meal_service.py — Log/edit/delete meals         │
│  food_service.py — Canonical food normalization  │
└────────────────────┬────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────┐
│             db/client.py (Data Access)           │
│  Job: Translate Python calls into HTTP requests  │
└────────────────────┬────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────┐
│           Supabase (PostgreSQL)                  │
│  Job: Store and retrieve structured data         │
│                                                  │
│  Tables: users, meals, meal_items, foods,        │
│          user_frequent_meals                     │
└─────────────────────────────────────────────────┘
```

**Why these layers exist:** Each layer knows nothing about the ones above it. `meal_service.py` doesn't know it's being called by an AI — you could call it from a web app, a mobile app, or a test script. `db/client.py` doesn't know it's storing meals — it just makes HTTP requests. This separation means you can replace any layer without rewriting the others.

---

## Part 3: Layer-by-Layer Deep Dive

### 3.1 config.py — Environment Setup

This file runs first. It loads your `.env` file and sets up everything the rest of the code needs.

**What it does:**

1. Calls `load_dotenv()` which reads key-value pairs from a `.env` file in your project root and sets them as environment variables.

2. Sets `SSL_CERT_FILE` to point to your Zscaler certificate. This is necessary because Eli Lilly's corporate network runs a proxy called Zscaler that intercepts all HTTPS traffic. Zscaler terminates your HTTPS connection, inspects it, and re-encrypts it with its own certificate. Your code doesn't trust Zscaler's certificate by default, so without this line, every HTTPS call (to Supabase, to NVIDIA) fails with an SSL verification error.

3. Exports `SUPABASE_URL`, `SUPABASE_KEY`, and `NVIDIA_API_KEY` as Python variables that other modules import.

**Legacy lines:** `GRPC_DEFAULT_SSL_ROOTS_FILE_PATH` and `REQUESTS_CA_BUNDLE` are leftover from when the project used Google's Gemini API (which communicates over gRPC, a different protocol). NVIDIA NIM uses the OpenAI SDK over HTTPS, so only `SSL_CERT_FILE` matters. These leftover lines are harmless — they set environment variables that nothing reads — but you can remove them.

**The .env file contains:**
```
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_KEY=eyJ...
NVIDIA_API_KEY=nvapi-...
```

These are secrets. The `.env` file is in `.gitignore` so it never gets committed. Anyone cloning the repo needs to create their own.

---

### 3.2 db/client.py — Database Access Layer

This is the thinnest layer in the project. It has four functions that map directly to HTTP methods.

**Why Supabase REST and not an ORM like SQLAlchemy:**

When you create tables in Supabase, it automatically generates a REST API through a component called PostgREST. Every table becomes an HTTP endpoint. This means:

- `GET /meals?user_id=eq.abc` is equivalent to `SELECT * FROM meals WHERE user_id = 'abc'`
- `POST /meals` with a JSON body is equivalent to `INSERT INTO meals (...) VALUES (...)`
- `PATCH /meals?id=eq.123` is equivalent to `UPDATE meals SET ... WHERE id = '123'`
- `DELETE /meals?id=eq.123` is equivalent to `DELETE FROM meals WHERE id = '123'`

You don't need SQLAlchemy models, migrations, or a connection pool. You just make HTTP requests.

**The four functions:**

```
query(table, params)  → GET request  → returns rows matching filters
insert(table, data)   → POST request → creates a new row, returns it
update(table, match, data) → PATCH request → updates matching rows
delete(table, match)  → DELETE request → removes matching rows
```

**How PostgREST filter syntax works:**

When you call `query("meals", {"user_id": "eq.abc-123", "order": "logged_for.desc"})`, the function builds a URL: `GET /meals?user_id=eq.abc-123&order=logged_for.desc`.

The `eq.` prefix means "equals." PostgREST supports many operators:
- `eq.` — equals
- `gte.` — greater than or equal
- `lte.` — less than or equal
- `ilike.` — case-insensitive pattern match (used for food name lookup)
- `order` — sorts results

These are query parameters in the URL, not Python operators. The Supabase server parses them and converts them into SQL WHERE clauses.

**Authentication:** Every request includes a header `Authorization: Bearer <SUPABASE_KEY>` and `apikey: <SUPABASE_KEY>`. Supabase uses this to verify the request is authorized. The key comes from `config.py`.

**Error handling:** The function calls `response.raise_for_status()` after every request. This means: if the HTTP response code is 4xx (client error) or 5xx (server error), Python throws an `httpx.HTTPStatusError` exception. The function doesn't handle this exception — it lets it bubble up to whoever called it.

**Why httpx and not requests:** `httpx` is a modern HTTP client for Python. It's API-compatible with `requests` but also supports async. The project uses it synchronously, so functionally it's identical to `requests`, but it was chosen because the `supabase-py` SDK (which was rejected due to build errors) uses `httpx` internally, and keeping one HTTP library avoids conflicts.

---

### 3.3 services/ — Business Logic Layer

This is where the actual intelligence lives — not AI intelligence, but domain logic. These functions know about nutrition, TDEE calculations, and how meals are structured. They know nothing about LLMs.

#### 3.3.1 user_service.py — User Profiles and Macro Targets

**What it does:**

1. Creates a user profile from their physical stats (weight, height, age, sex, activity level, goal).
2. Calculates their daily calorie target using a three-step process.
3. Stores the profile and targets in the `users` table.

**The three-step calorie calculation:**

Step 1 — BMR (Basal Metabolic Rate): How many calories your body burns just existing (breathing, heartbeat, temperature regulation). Uses the Mifflin-St Jeor equation:
- Male: `10 × weight(kg) + 6.25 × height(cm) - 5 × age - 161`
- Female: same but `- 161` instead of `+ 5`

This gives you a number like 1,600–2,000 calories.

Step 2 — TDEE (Total Daily Energy Expenditure): BMR multiplied by an activity factor:
- Sedentary (desk job): BMR × 1.2
- Lightly active: BMR × 1.375
- Moderately active: BMR × 1.55
- Very active: BMR × 1.725
- Extremely active: BMR × 1.9

Step 3 — Goal adjustment:
- Cutting (lose fat): TDEE - 500 calories (creates a deficit)
- Maintaining: TDEE unchanged
- Bulking (gain muscle): TDEE + 300 calories (creates a surplus)

**Macro split calculation:** Once you have a calorie target, it's divided into protein, fat, and carbs:
- Protein: based on grams per kg of bodyweight (e.g., 1.6–2.2 g/kg)
- Fat: based on grams per kg (e.g., 0.8–1.0 g/kg)
- Carbs: whatever calories remain after protein and fat, divided by 4 (since 1g carb = 4 calories)

These targets are stored on the `users` row so they don't need to be recalculated every time someone asks "how am I tracking today?"

#### 3.3.2 meal_service.py — Meal Logging and Tracking

This is the largest service file and the heart of the application. It handles six operations:

**log_meal()** — The main function. Takes a meal description, meal type (breakfast/lunch/dinner/snack), and a list of items with their macros. Does three things:
1. Cleans each item by calling `_clean_item()` (which normalizes the food name via `food_service`)
2. Sums up all items' macros into totals
3. Inserts one row into `meals` (with cached totals) and one row per item into `meal_items`

**get_daily_summary()** — Queries all meals for today, sums their cached totals, and compares against the user's targets from the `users` table. Returns something like "1,800 / 2,200 cal, 120 / 150g protein."

**save_frequent_meal()** — Takes a meal's items and saves them as a reusable template with an alias (like "office lunch"). Stores the items as JSONB in `user_frequent_meals`.

**log_frequent_meal()** — Looks up a saved template by alias, creates fresh `meals` + `meal_items` rows from it with today's timestamp. Increments `usage_count`.

**get_frequent_meals()** — Lists all saved templates for a user.

**delete_frequent_meal()** — Removes a saved template by alias.

**The _clean_item() function — why it matters:**

When the LLM calls `log_meal`, it sends items like `{"food_name": "rice", "quantity": 200, "unit": "g", "calories": 260, ...}`. The `_clean_item()` function takes each item and:

1. Calls `food_service.get_or_create_food()` to find or create a canonical food entry
2. Attaches the returned `food_id` to the item
3. Returns the cleaned item ready for database insertion

This is the bridge between "the LLM said the user ate rice" and "the database has a canonical food entry for rice with ID 'abc-123'."

**Why cache totals on the meals row:**

The `meals` table has columns like `calories_total`, `protein_total`, etc. These are the sum of all that meal's items. This is a deliberate **denormalization** — storing computed data that could be derived from `meal_items`.

Why? Speed. When you ask "how many calories today?", the system only needs to query and sum `meals` rows. Without caching, it would need to JOIN `meals` with `meal_items`, then SUM across all items for all meals — a more expensive query, especially as data grows.

The trade-off: if you edit or delete a meal item, you must also update the cached totals on the parent meal. That's what `recalculate_meal_totals()` handles.

#### 3.3.3 food_service.py — Food Normalization

**The problem it solves:** If every meal item creates its own food entry, you end up with 50 rows for "rice" with inconsistent macro values. Normalization means "rice" exists exactly once in the `foods` table, and every meal item that contains rice references that one row.

**get_or_create_food()** — The only significant function:
1. Query: `SELECT * FROM foods WHERE name ILIKE '{food_name}'` (case-insensitive exact match)
2. If found: return the existing food's ID
3. If not found: INSERT a new food row with the macros from this first log, return the new ID

**Current limitation:** `ILIKE` only handles case differences. "Rice" matches "rice" (good). But "basmati rice" does NOT match "rice" (problem). Each unique string creates a separate food row, so the table bloats over time.

**Best current fix:** Add a rule to the system prompt telling the LLM to always use the simplest possible food name. Since the LLM is the one generating food names in tool calls, this mostly works. Fuzzy matching with PostgreSQL's `pg_trgm` extension is the proper long-term fix but adds complexity.

---

### 3.4 agent/ — The AI Layer

This is the layer that makes the project "AI-powered" rather than just a CRUD app. It has three files with distinct responsibilities.

#### 3.4.1 prompts.py — The System Prompt

The system prompt is a block of text sent as the first message in every API call. It defines the AI's personality, knowledge, and rules. Think of it as the AI's job description.

**What it contains:**

1. **Identity**: "You are a fitness and nutrition tracking assistant specializing in Indian food."

2. **Capabilities**: What tools it can call (log meals, show summaries, manage frequent meals, etc.)

3. **Estimation knowledge**: Guidelines for estimating macros for Indian foods. The LLM already has nutritional knowledge from training, but the prompt adds specifics: typical portion sizes for roti, rice, dal in Indian home cooking, common preparation methods that affect calories (e.g., tadka adds oil).

4. **Critical rules**: These are the most important part. Without them, the model makes specific, predictable mistakes:

   - "Call log_meal ONLY ONCE per meal" — without this, the model logs rice and curry as two separate meals instead of one meal with two items.
   
   - "Always use tools for data operations, never fabricate data" — without this, the model sometimes invents macro numbers from its training data instead of actually querying the database.
   
   - "Use the simplest food name" — prevents food normalization bloat (rice, not "steamed basmati rice").

**Why rules matter:** LLMs are probabilistic — they generate the most likely next token. Without explicit rules, the "most likely" behavior often isn't the correct behavior for your application. The system prompt constrains the model's behavior to match your app's requirements.

#### 3.4.2 tools.py — The Bridge Between AI and Code

This file has two halves that serve completely different purposes:

**Half 1: TOOL_DECLARATIONS** — JSON schemas that describe what functions the AI can call.

When you send a message to the LLM, you also send these tool schemas. The LLM reads them and decides: "Given what the user said, should I call a function, and if so, which one with what arguments?"

Each declaration has:
- `name`: function identifier (e.g., "log_meal")
- `description`: tells the LLM when to use this tool
- `parameters`: JSON Schema defining what arguments the function accepts, their types, and which are required

Example structure:
```json
{
    "name": "log_meal",
    "description": "Log a new meal with its food items and macros",
    "parameters": {
        "type": "object",
        "properties": {
            "meal_description": {"type": "string"},
            "items_json": {"type": "string"},
            "meal_type": {"type": "string", "enum": ["breakfast", "lunch", "dinner", "snack"]}
        },
        "required": ["meal_description", "items_json", "meal_type"]
    }
}
```

**Why items_json is a string, not an array:** This is a workaround. The correct schema would declare `items` as `"type": "array"` with nested `"items": {"type": "object", ...}`. But NVIDIA NIM's template engine crashes on deeply nested schemas. So the workaround is: declare it as `"type": "string"`, the LLM sends a JSON string, and Python parses it with `json.loads()`. Ugly but functional.

**Half 2: execute() and _dispatch()** — Routes the LLM's function call to real Python code.

When the LLM decides to call a tool, it returns structured data: `{"name": "log_meal", "arguments": {"meal_description": "rice and dal", "items_json": "[...]", "meal_type": "lunch"}}`.

The `execute()` function:
1. Receives the function name and arguments
2. If the args contain `items_json`, calls `_parse_items()` to convert the JSON string into a Python list
3. Calls `_dispatch()` which is a routing table (if/elif chain) mapping function names to service functions
4. Wraps everything in try/except — on success returns `{"status": "success", "data": {...}}`, on failure returns `{"status": "error", "message": "..."}`

The return value goes back to the LLM as a "tool result" message. The LLM reads this result and generates a human-friendly response.

#### 3.4.3 core.py — The Conversation Engine

This is the most mechanically complex file. It implements the chat loop — the back-and-forth between user, LLM, and tools.

**How a single exchange works:**

```
1. User types a message
2. Message gets appended to the messages list
3. Entire messages list sent to NVIDIA NIM API
4. API responds with either:
   a. A text response → return it to the user, done
   b. A tool call → execute the tool, add the result to messages,
      send the updated messages list back to the API, go to step 4
```

**Why step 4 loops:** Sometimes the LLM needs multiple tool calls to answer a question. "How am I doing today?" might require:
- First call: `get_daily_summary()` to get today's totals
- Second call: the LLM reads the totals, sees it needs the user's targets for comparison, calls `get_user_profile()`
- Third call: now it has both pieces of data and generates a text response

The loop runs a maximum of 3 rounds to prevent runaway API usage (each round costs money and latency).

**_call_api() — Rate limit handling:**

NVIDIA's free tier rate-limits aggressively. When you hit the limit, the API returns HTTP 429 (Too Many Requests). The `_call_api()` function catches this and retries with increasing wait times: 30s, 60s, 90s, 120s. This is called "backoff" — each retry waits longer than the last.

**The messages list — how stateless APIs work:**

OpenAI-compatible APIs have zero memory between calls. The server doesn't store your conversation. Every single API call must include the FULL conversation history.

The `messages` list is a Python list that grows throughout a session:
```python
messages = [
    {"role": "system", "content": "You are a fitness assistant..."},      # system prompt
    {"role": "user", "content": "I had rice for lunch"},                   # user msg 1
    {"role": "assistant", "content": null, "tool_calls": [...]},           # LLM called a tool
    {"role": "tool", "content": '{"status": "success", ...}'},             # tool result
    {"role": "assistant", "content": "Logged your lunch! 260 cal..."},     # LLM response
    {"role": "user", "content": "How am I doing today?"},                  # user msg 2
    # ...keeps growing
]
```

Every new API call sends this entire list. The LLM re-reads the whole conversation from scratch each time.

**Current limitation:** The list grows unbounded. If you chat for 50+ exchanges in one session, you could exceed the model's context window (token limit), causing an API error. The current "fix" is that closing the terminal resets the list. For production, you'd implement a sliding window (keep system prompt + last N messages, drop older ones).

---

### 3.5 main.py — Entry Point

The simplest file. Does three things in sequence:

1. **Onboarding**: Calls `user_service` to find or create a user. If you're new, it asks for your physical stats and calculates your macro targets. If you're returning, it looks you up by name.

2. **Chat initialization**: Creates the `messages` list with the system prompt as the first entry.

3. **REPL loop** (Read-Eval-Print Loop): An infinite loop that:
   - Reads your input (`input()`)
   - Sends it through `core.send_message()` (which handles the entire LLM → tool → LLM cycle)
   - Prints the response
   - Repeats until you type "quit"

---

## Part 4: Database Schema Deep Dive

### 4.1 Table Relationships

```
users (1) ──────< (many) meals
                           │
meals (1) ──────< (many) meal_items
                           │
foods (1) ──────< (many) meal_items (via food_id)

users (1) ──────< (many) user_frequent_meals
```

The `<` symbol means "has many." One user has many meals. One meal has many meal items. One food can appear in many meal items.

### 4.2 users table

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID (PK) | Unique identifier, auto-generated |
| name | text | User's name, used for lookup on return visits |
| weight_kg | numeric | Used for TDEE and macro calculations |
| height_cm | numeric | Used for BMR calculation |
| age | integer | Used for BMR calculation |
| sex | text | 'male' or 'female', affects BMR formula |
| activity_level | text | Sedentary to extremely active |
| goal | text | 'cut', 'maintain', or 'bulk' |
| tdee | numeric | Calculated daily calorie target |
| protein_g | numeric | Daily protein target in grams |
| carbs_g | numeric | Daily carbs target in grams |
| fat_g | numeric | Daily fat target in grams |
| created_at | timestamptz | When the profile was created |

**Why store calculated values (tdee, protein_g, etc.)?** These only change when the user updates their physical stats or goal. Computing them once and storing them avoids recalculating on every "how am I tracking?" query.

### 4.3 meals table

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID (PK) | Unique identifier |
| user_id | UUID (FK → users) | Who ate this meal |
| description | text | Human-readable label ("Rice and dal for lunch") |
| meal_type | text | breakfast, lunch, dinner, or snack |
| logged_for | timestamptz | When the meal was eaten |
| created_at | timestamptz | When the row was inserted |
| calories_total | numeric | Sum of all items' calories (cached) |
| protein_total | numeric | Sum of all items' protein (cached) |
| carbs_total | numeric | Cached sum |
| fat_total | numeric | Cached sum |

**logged_for vs created_at:** These are deliberately separate. If at 9 PM you say "I had eggs for breakfast," `logged_for` is set to this morning and `created_at` is 9 PM. This supports retroactive meal logging — you can log meals you ate earlier in the day.

**The cached totals (calories_total etc.):** Denormalized data. The "true" source of macro data lives in `meal_items`. These totals are pre-computed sums for fast reads. Trade-off: if you edit a meal item, you must also recalculate these totals.

### 4.4 meal_items table

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID (PK) | Unique identifier |
| meal_id | UUID (FK → meals) | Which meal this item belongs to |
| food_id | UUID (FK → foods) | Which canonical food this is |
| food_name | text | Redundant copy of the food name (for convenience) |
| quantity | numeric | Amount eaten (e.g., 200) |
| unit | text | Unit of measurement (e.g., "g", "ml", "pieces") |
| calories | numeric | Calories for THIS specific portion |
| protein_g | numeric | Protein for this portion |
| carbs_g | numeric | Carbs for this portion |
| fat_g | numeric | Fat for this portion |

**Why meal_items stores macros separately from foods:** The `foods` table stores macros per serving (e.g., rice has 130 cal per 100g). But a meal item stores the macros for the actual amount eaten (200g rice = 260 cal). The same food appears in different meals with different quantities and therefore different macro values.

**Why food_name is duplicated:** Strictly speaking, you could join to the `foods` table to get the name. But having it directly on `meal_items` means you can display a meal's contents without a JOIN — one less query.

### 4.5 foods table

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID (PK) | Unique identifier |
| user_id | UUID | Who first created this food entry |
| name | text | Canonical food name ("rice", "dal", "roti") |
| calories_per_serving | numeric | Reference macros |
| protein_per_serving | numeric | Reference macros |
| carbs_per_serving | numeric | Reference macros |
| fat_per_serving | numeric | Reference macros |

**This is the normalization table.** Its purpose is to ensure "rice" exists once, not 50 times. Every `meal_items` row that contains rice points to the same `foods` row via `food_id`.

**Why user_id on foods?** Each user has their own food entries. Your "rice" might have different reference macros than another user's "rice" because you use a different recipe or portion convention.

### 4.6 user_frequent_meals table

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID (PK) | Unique identifier |
| user_id | UUID (FK → users) | Whose template this is |
| alias | text | Human-friendly name ("office lunch", "morning oats") |
| meal_items_json | JSONB | Template: list of items with macros |
| usage_count | integer | How many times this template has been logged |
| created_at | timestamptz | When saved |

**JSONB column explained:** PostgreSQL's JSONB type stores structured JSON data natively. The `meal_items_json` column holds something like:

```json
[
  {"food_name": "rice", "quantity": 200, "unit": "g", "calories": 260, "protein_g": 5},
  {"food_name": "dal", "quantity": 150, "unit": "g", "calories": 150, "protein_g": 9}
]
```

This is a template. When you say "log my office lunch," the system reads this JSONB, creates fresh `meals` and `meal_items` rows from it, and increments `usage_count`.

### 4.7 Indexes

Performance indexes exist on:
- `meals.user_id` — fast lookup of "all meals for this user"
- `meals.logged_for` — fast lookup of "all meals for today"
- `meal_items.meal_id` — fast lookup of "all items in this meal"
- `foods.name` — fast lookup for food normalization

Without indexes, PostgreSQL would do a full table scan (read every row) for these queries. With indexes, it jumps directly to the matching rows.

---

## Part 5: Complete Data Flow Walkthrough

### 5.1 "I had rice and dal for lunch" — Full Trace

```
Step 1:  You type "I had rice and dal for lunch" in the terminal

Step 2:  main.py appends {"role": "user", "content": "I had rice and dal for lunch"}
         to the messages list

Step 3:  main.py calls core.send_message(messages, user_id)

Step 4:  core.py calls _call_api() which sends the ENTIRE messages list
         to NVIDIA NIM's /chat/completions endpoint, along with
         all TOOL_DECLARATIONS

Step 5:  NVIDIA NIM's LLM reads:
         - The system prompt (knows it's a fitness assistant)
         - The tool schemas (knows it can call log_meal)
         - The user message
         It decides to call log_meal and generates:
         {
           "name": "log_meal",
           "arguments": {
             "meal_description": "Rice and dal",
             "items_json": "[{\"food_name\": \"rice\", \"quantity\": 200, ...}, 
                             {\"food_name\": \"dal\", \"quantity\": 150, ...}]",
             "meal_type": "lunch"
           }
         }
         Note: the LLM ESTIMATED the quantities and macros based on its
         training data about Indian food portions.

Step 6:  core.py receives this tool call, extracts the function name
         and arguments, calls tools.execute("log_meal", args, user_id)

Step 7:  tools.execute() calls _parse_items(args["items_json"]) which
         runs json.loads() to convert the JSON string into a Python list

Step 8:  tools._dispatch() routes to meal_service.log_meal(user_id,
         description, items, meal_type)

Step 9:  meal_service.log_meal() iterates over items:
         
         For "rice":
           → calls _clean_item({"food_name": "rice", ...}, user_id)
           → _clean_item calls food_service.get_or_create_food("rice", user_id, macros)
           → food_service queries: GET /foods?name=ilike.rice&user_id=eq.{user_id}
           → db/client.py makes the HTTP request to Supabase
           → Supabase runs: SELECT * FROM foods WHERE name ILIKE 'rice' AND user_id = '...'
           → If found: returns existing food_id
           → If not: INSERTs new food row, returns new food_id
           → _clean_item attaches food_id to the item dict
         
         For "dal":
           → Same process, gets or creates a food_id for "dal"

Step 10: meal_service._sum_items() adds up all items:
         calories: 260 + 150 = 410
         protein: 5 + 9 = 14
         (and carbs, fat)

Step 11: meal_service inserts into meals table:
         POST /meals → {user_id, description: "Rice and dal",
                        meal_type: "lunch", logged_for: <now>,
                        calories_total: 410, protein_total: 14, ...}
         Supabase returns the new meal with its generated id

Step 12: meal_service inserts into meal_items table (one row per item):
         POST /meal_items → {meal_id: <from step 11>, food_id: <from step 9>,
                             food_name: "rice", quantity: 200, calories: 260, ...}
         POST /meal_items → {meal_id: <same>, food_id: <dal's food_id>,
                             food_name: "dal", quantity: 150, calories: 150, ...}

Step 13: meal_service returns success data back through the chain:
         meal_service → tools.execute() → wraps in {"status": "success", "data": {...}}

Step 14: core.py receives the tool result, appends it to messages as:
         {"role": "tool", "content": "{\"status\": \"success\", \"data\": {...}}"}

Step 15: core.py sends the UPDATED messages list (now including the tool
         call and its result) back to NVIDIA NIM

Step 16: The LLM reads the tool result, sees the meal was logged
         successfully with 410 cal and 14g protein, and generates:
         "Logged your lunch! Rice and dal — 410 cal, 14g protein ✅"

Step 17: core.py returns this text to main.py

Step 18: main.py prints it to the terminal
```

### 5.2 "How am I doing today?" — Read Flow

```
Step 1-4: Same as above (user types, messages sent to LLM)

Step 5:   LLM decides to call get_daily_summary(date=today)

Step 6-8: Routed to meal_service.get_daily_summary()

Step 9:   meal_service queries meals for today:
          GET /meals?user_id=eq.{id}&logged_for=gte.{today_start}&logged_for=lte.{today_end}
          Returns: [{calories_total: 410, ...}, {calories_total: 350, ...}]

Step 10:  Sums the cached totals: 410 + 350 = 760 cal today

Step 11:  Queries user's targets: GET /users?id=eq.{user_id}
          Returns: {tdee: 2200, protein_g: 150, ...}

Step 12:  Returns both to the LLM as tool result

Step 13:  LLM generates: "You've had 760 / 2,200 cal today (34%).
          Protein: 38 / 150g. You've got room for a solid dinner!"
```

---

## Part 6: Error Handling — What Breaks and Where

### The Exception Bubble-Up Chain

```
Supabase returns 500
  → db/client.py: raise_for_status() throws httpx.HTTPStatusError
    → meal_service.py: no try/catch, exception passes through
      → tools.execute(): catches Exception, returns {"status": "error", "message": "..."}
        → core.py: sends error to LLM
          → LLM: "Sorry, something went wrong. Try again?"
```

### Specific Failure Modes

| Failure | What happens | Severity |
|---------|-------------|----------|
| Supabase down | httpx.ConnectError → LLM apologizes | Medium — retry manually |
| Auth key expired | 401 error → LLM apologizes | High — need new key in .env |
| Network drop (Zscaler) | SSL error → LLM apologizes | Medium — check VPN |
| Rate limit (429) | core.py retries 4 times with backoff | Low — auto-recovers |
| Context window exceeded | API error → crash | Low — restart terminal |
| Invalid food name | foods insertion may fail | Low — rare |
| Malformed items_json | json.loads fails → ValueError caught by execute() | Low — LLM usually sends valid JSON |

### What's Missing (For Production)

- No retry logic in db/client.py for transient failures
- No circuit breaker (if Supabase is down, every call still tries and fails)
- No structured logging (errors print to terminal, not a log file)
- No input validation in services (trusts LLM to send correct data)

---

## Part 7: Key Design Decisions and Their Reasoning

### Why Supabase REST instead of SQLAlchemy ORM

An ORM like SQLAlchemy requires: defining Python model classes for each table, running migration scripts when schemas change, managing a connection pool, and installing database drivers. Supabase REST requires: making HTTP requests. For a personal project where you're the only developer and the schema is simple, the ORM overhead isn't worth it.

### Why OpenAI-compatible API format

NVIDIA NIM, Groq, Together AI, OpenAI, and many others all use the same API format (messages array, tool_calls, function calling). By using this format, you can switch LLM providers by changing just `BASE_URL` and `MODEL_NAME` in config. The rest of the code stays identical.

### Why services are separate from the agent

If `meal_service.log_meal()` contained LLM-specific code, you could only log meals through the chatbot. By keeping services pure (no LLM awareness), you could build a web UI, a Telegram bot, or a REST API that all call the same `meal_service` functions.

### Why the system prompt has strict rules

LLMs don't follow instructions perfectly — they follow them probabilistically. The more explicit and specific your rules, the more likely the model follows them. Vague rules like "be careful with data" don't work. Specific rules like "call log_meal EXACTLY ONCE per meal, including ALL items in a single call" do.

### Why cached totals on the meals row (denormalization)

The most common query is "how many calories today?" With normalization (no caching), this requires:
```sql
SELECT SUM(mi.calories)
FROM meals m
JOIN meal_items mi ON mi.meal_id = m.id
WHERE m.user_id = ? AND m.logged_for >= today
```

With denormalization (cached totals):
```sql
SELECT SUM(m.calories_total)
FROM meals m
WHERE m.user_id = ? AND m.logged_for >= today
```

No JOIN needed. Faster, simpler, cheaper. The cost: you maintain the cache when items change.

### Why logged_for is separate from created_at

If you eat breakfast at 8 AM but log it at noon, `logged_for` = 8 AM, `created_at` = noon. Without this distinction, retroactive logging would put your breakfast in the lunch time slot, making daily summaries inaccurate.

---

## Part 8: Known Gaps and Future Work

| Gap | Impact | Fix |
|-----|--------|-----|
| Food name bloat ("rice" vs "basmati rice") | Medium — foods table grows with duplicates | Add system prompt rule for simple names (done). Long-term: pg_trgm fuzzy matching |
| No conversation history cap | Low for CLI — restart resets | Add sliding window: keep system prompt + last 20 messages |
| No retry on Supabase errors | Low — rarely fails locally | Add 3-retry loop in db/client.py with exponential backoff |
| Legacy SSL env vars in config.py | None — harmless | Remove GRPC and REQUESTS_CA_BUNDLE lines |
| conversation_history table in Supabase | None — unused | Drop the table |
| items_json is a string workaround | Low — works fine | Fix if switching to an API that handles nested schemas |
| No tests | Medium — bugs hide | Add unit tests for services, integration tests for db |
| UTC-only timestamps | Low — you're in one timezone | Add timezone support if going multi-user |

---

## Part 9: Glossary

| Term | Meaning |
|------|---------|
| **BMR** | Basal Metabolic Rate — calories burned at rest |
| **TDEE** | Total Daily Energy Expenditure — BMR × activity factor |
| **Denormalization** | Storing computed/duplicate data for faster reads |
| **PostgREST** | Postgres add-on that auto-generates REST APIs from tables |
| **ILIKE** | Case-insensitive LIKE query in PostgreSQL |
| **JSONB** | PostgreSQL's binary JSON type — queryable, indexable |
| **Context window** | Maximum tokens an LLM can process in one API call |
| **Tool calling / Function calling** | LLM's ability to output structured function calls instead of text |
| **System prompt** | Instructions sent as the first message in every API call |
| **429** | HTTP "Too Many Requests" — rate limited |
| **Backoff** | Waiting longer between each retry attempt |
| **REPL** | Read-Eval-Print Loop — interactive command line |
| **Zscaler** | Corporate HTTPS proxy that intercepts and re-signs traffic |
| **httpx** | Python HTTP client library (modern alternative to requests) |
| **ORM** | Object-Relational Mapper — maps Python classes to database tables |
| **FK** | Foreign Key — a column that references another table's primary key |
| **PK** | Primary Key — unique identifier for each row |
| **UUID** | Universally Unique Identifier — random 128-bit ID |
