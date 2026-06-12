# Emergency Healthcare Optimization System

A FastAPI-based emergency healthcare web application for managing hospitals, ambulances, and emergency requests with real-time tracking.

## Project Structure

- `main.py` — FastAPI app and WebSocket tracking
- `routers/` — API route modules
- `models/` — SQLAlchemy database models and Pydantic schemas
- `services/` — algorithms for routing and hospital selection
- `.env` — app configuration and secrets

## Setup

1. Activate your virtual environment:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Run the app:

   ```powershell
   uvicorn main:app --reload
   ```

4. Open documentation:

   - http://127.0.0.1:8000/docs

## Seed demo data

- `GET /api/hospitals/seed-demo`
- `GET /api/ambulance/seed-demo`

## Notes

- The app uses SQLite by default via `.env`.
- JWT auth is configured in `.env`.
- WebSocket endpoint for ambulance tracking:
  - `/ws/track/{request_id}`
