# 🏥 MediVoice – Clinic Voice AI

An **AI-powered voice assistant** that lets patients book, cancel, reschedule, and inquire about doctor appointments over a phone call. The system acts as an AI receptionist using real-time voice processing, AI reasoning, and backend service integration.

---

## Architecture

```
Patient Phone Call
        │
        ▼
   Twilio (Telephony)
        │  WebSocket
        ▼
   FastAPI Voice Server (Python)
        │
        ▼
   Deepgram Voice Agent
   (STT → LLM → TTS)
        │  Function Calls
        ▼
   Backend Services
        │
        ▼
   PostgreSQL Database
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI |
| Voice AI | Deepgram Voice Agent API |
| Telephony | Twilio |
| Database | PostgreSQL 16 |
| Infra | Docker, WebSockets |

## Features

- 🗓️ **Book appointments** – natural voice booking with availability checks
- ❌ **Cancel appointments** – by appointment ID or phone lookup
- 🔄 **Reschedule appointments** – conflict-aware rescheduling
- 🔍 **Check availability** – 30-min slot generation based on doctor working hours
- 📱 **SMS confirmations** – appointment confirmations via Twilio
- 🏥 **Clinic info** – address, hours, emergency contact

## Project Structure

```
MediVoice/
├── backend/
│   ├── main.py              # FastAPI app, Twilio webhook, WS handler
│   └── voice_agent.py       # Deepgram WebSocket bridge
├── services/
│   ├── doctor_service.py     # Doctor lookup & availability
│   ├── patient_service.py    # Patient lookup/creation
│   ├── appointment_service.py# CRUD appointments + audit log
│   └── notification_service.py # SMS via Twilio
├── functions/
│   └── ai_functions.py       # AI function-call dispatcher
├── database/
│   ├── db.py                 # Async connection pool (asyncpg)
│   └── models.py             # Pydantic models
├── config/
│   └── voice_agent_config.json # Deepgram agent configuration
├── docker/
│   └── postgres/init.sql     # Schema + seed data
├── scripts/
│   └── seed_data.py          # Development seed script
├── docker-compose.yml
├── requirements.txt
└── .env
```

## Quick Start

### 1. Prerequisites

- Python 3.13+
- Docker & Docker Compose
- Deepgram API key ([deepgram.com](https://deepgram.com))
- Twilio account ([twilio.com](https://twilio.com))

### 2. Environment Setup

```bash
# Clone and enter the project
cd MediVoice

# Configure API keys
cp .env .env.backup
```

Edit `.env` with your credentials:

```env
DEEPGRAM_API_KEY=your_deepgram_api_key
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
TWILIO_PHONE_NUMBER=+1234567890
DATABASE_URL=postgresql://clinic_user:clinic_password@localhost:5432/clinic_ai
```

### 3. Start the Database

```bash
# Start PostgreSQL
docker compose up -d

# Apply schema and seed data
docker exec -i clinic-postgres psql -U clinic_user -d clinic_ai < docker/postgres/init.sql
```

### 4. Install Dependencies

This project uses `uv` for fast Python dependency management. Make sure you have [uv installed](https://docs.astral.sh/uv/getting-started/installation/).

```bash
# Create a virtual environment
uv venv

# Activate it
source .venv/bin/activate

# Install requirements
uv pip install -r requirements.txt
```

### 5. Run the Server

```bash
PYTHONPATH=. python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Verify it's running:

```bash
curl http://localhost:8000/health
# → {"status": "ok", "service": "medivoice"}
```

### 6. Connect Twilio

For local development, use [ngrok](https://ngrok.com) to expose the server:

```bash
ngrok http 8000
```

Then configure your Twilio phone number:
- **Voice webhook URL** → `https://<ngrok-id>.ngrok.io/twilio/voice` (HTTP POST)

### 7. Configure Deepgram Voice Agent

The Deepgram Voice Agent settings (like LLM provider, prompt instructions, and TTS voice) are stored in a dedicated configuration file.

1. Open `config/voice_agent_config.json`
2. You can modify the agent's behavior by editing the `"instructions"` field under `"think"`.
3. To change the language model, update the `"model"` field (default: `"gpt-4o-mini"`).
4. To change the text-to-speech voice, edit the `"model"` field under `"speak"` (default: `"aura-2-theia-en"`).

Note: Ensure your `DEEPGRAM_API_KEY` is correctly set in your `.env` file for the agent to authenticate successfully.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/twilio/voice` | Twilio incoming call webhook |
| `WS` | `/twilio/stream` | Twilio media stream WebSocket |

## AI Functions

The voice AI can call these functions during a conversation:

| Function | Description |
|----------|-------------|
| `check_doctor_availability` | List available slots for a doctor on a date |
| `book_appointment` | Book a new appointment |
| `cancel_appointment` | Cancel by appointment ID |
| `reschedule_appointment` | Move to a new time slot |
| `find_appointment_by_phone` | Look up appointment by patient phone |

## Database Schema

Five tables: `doctors`, `patients`, `appointments`, `clinic_settings`, `appointment_logs`

Seed data includes 4 doctors (Dermatology, Cardiology, General Medicine, Orthopedics) and clinic settings.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
