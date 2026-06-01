# Trip Planner (Wandr) — README

This README is generated from `app.py` and documents the app's purpose, endpoints, setup, and usage based only on that file.

## Overview
- **App purpose:** Lightweight Flask-based travel planner that uses Google Generative AI (Gemini) to generate trip itineraries and suggestions.
- **Main AI integration:** `google.generativeai` configured with the `GEMINI_API_KEY` environment variable and `gemini-1.5-flash` model.
- **In-memory storage:** Trips are stored in a simple in-memory dictionary (`trips_db`) for demo purposes.

## Requirements
- Python 3.8+
- Packages (minimum inferred from `app.py`): `Flask`, `google-generativeai`, `python-dotenv`

You can install the basics with:

```bash
python -m pip install Flask python-dotenv google-generativeai
```

## Environment
- `GEMINI_API_KEY` — required: API key for Google Generative AI (Gemini).

The app loads environment variables with `python-dotenv`.

## Run (development)

```bash
export GEMINI_API_KEY="your_key_here"
python app.py
```

On Windows (cmd):

```powershell
set GEMINI_API_KEY=your_key_here
python app.py
```

The app runs with Flask `debug=True` by default (see `if __name__ == "__main__": app.run(debug=True)`).

## Endpoints (from `app.py`)
- `GET /` — Renders `index.html` (home UI).
- `POST /api/chat` — Send a JSON body: `{ "message": "...", "history": [...], "trip_id": "..." }`. Returns `{ "reply": "...", "trip_id": "..." }`.
  - The endpoint constructs a system prompt (`SYSTEM_PROMPT`) and uses Gemini chat to produce itinerary-style replies.
- `POST /api/save-trip` — Save trip JSON `{ "title":..., "destination":..., "history":..., "summary":... }`. Returns new `trip_id`.
- `GET /api/get-trips` — Returns list of saved trips (in-memory).
- `GET /api/get-trip/<trip_id>` — Returns trip data or 404 if not found.
- `DELETE /api/delete-trip/<trip_id>` — Deletes trip, returns 200 message or 404.
- `POST /api/suggest-destinations` — Body `{ "preferences": "..." }`. Calls the Gemini model to generate a JSON array of 6 destination suggestions and returns parsed JSON. If parsing fails, returns an empty array.

Example `curl` for chat:

```bash
curl -X POST http://127.0.0.1:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Plan a 3-day trip to Goa","history":[]}'
```

Example `curl` to save a trip:

```bash
curl -X POST http://127.0.0.1:5000/api/save-trip \
  -H "Content-Type: application/json" \
  -d '{"title":"Goa trip","destination":"Goa","history":[],"summary":"Sample"}'
```

## Notes & Limitations
- `trips_db` is in-memory; restarting the app clears saved trips. Replace with a persistent DB for production.
- `app.secret_key` is generated with `os.urandom(24)` each start — this will invalidate sessions across restarts.
- The Gemini integration assumes the `google-generativeai` client is installed and `GEMINI_API_KEY` is valid.
- `POST /api/suggest-destinations` expects the model to return a raw JSON array; the code strips common markdown fences and attempts to `json.loads` the response.

## Suggestions (quick)
- Move AI keys and external config into `config.py` and avoid setting secret keys at runtime.
- Replace in-memory `trips_db` with a simple SQLite or JSON file store for persistence during development.
- Add error handling and input validation to `POST /api/chat` to guard against empty messages.

---
Generated from `app.py` on request.
