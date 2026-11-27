# DRISHTI — Smart Classroom Energy Monitoring

DRISHTI is a college mini-project that detects potential electricity wastage in classrooms. It combines occupancy and power readings to identify rooms that remain empty while equipment is still drawing power. The current prototype uses simulated readings to demonstrate the complete monitoring and alert workflow.

## Features

- **Dashboard** — View classroom occupancy, the latest reported power, active alerts, and daily energy consumption.
- **Classroom Monitoring** — Search classrooms and filter by occupancy status.
- **Energy Monitoring** — View power readings, cumulative meter totals, and fan and light status.
- **Alerts** — Detect potential energy wastage and stale readings. Acknowledge or resolve alerts from the interface.
- **Analytics & Reports** — Compare daily, weekly, and monthly energy use, view estimated electricity cost and wastage, and export readings to CSV.

By default, DRISHTI flags potential wastage when a room has been continuously empty for at least **5 minutes**, power exceeds **50 W**, and both feeds have recent readings.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Recharts, Lucide |
| Backend | Python, FastAPI, Uvicorn |
| Database | Supabase PostgreSQL |
| Demo data | Python simulator and alert monitor |

## Repository Layout

| Path | Contents |
|---|---|
| `DRISHTI-Frontend-main/` | React dashboard, monitoring pages, alerts, and reports |
| `drishti-backend/app/` | FastAPI routes, Supabase connection, and alert logic |
| `drishti-backend/scripts/` | Simulated readings and periodic alert evaluation |
| `drishti-backend/requirements.txt` | Python dependencies |

## Run Locally on Windows

You’ll need Git, Node.js with npm, Python, and a configured Supabase project.

### 1. Clone the repository

```powershell
git clone https://github.com/pavan18ai-tech/DRISHTI.git
cd DRISHTI
```

### 2. Configure Supabase

The backend expects the `classrooms`, `occupancy_logs`, `energy_readings`, and `alerts` tables. The simulator also expects an active classroom with ID `CR101`. The repository currently assumes this schema has already been created in Supabase. It does not include a database migration script.

Create `drishti-backend/.env` using these settings and replace the placeholders with your own Supabase credentials.

```dotenv
SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
SUPABASE_KEY=YOUR_BACKEND_SUPABASE_KEY
ELECTRICITY_TARIFF_PER_KWH=8.00
EMPTY_DURATION_MINUTES=5
POWER_THRESHOLD_WATTS=50
MAX_OCCUPANCY_DATA_AGE_MINUTES=2
MAX_ENERGY_DATA_AGE_MINUTES=2
```

`8.00` is a sample tariff in INR per kWh. Use your actual tariff for cost estimates. Keep the Supabase key in the backend `.env` file and out of Git.

### 3. Start the backend

From the repository root, run this in PowerShell.

```powershell
cd drishti-backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

- [API documentation](http://127.0.0.1:8000/docs)
- [Database health check](http://127.0.0.1:8000/api/health)

### 4. Start the frontend

Open a second terminal at the repository root.

```powershell
cd DRISHTI-Frontend-main
npm.cmd ci --include=dev
npm.cmd run dev
```

Open the URL printed by Vite, usually [http://localhost:5173](http://localhost:5173). The login screen is a demo entry point. Use a sample email and password to enter the interface.

## Run the Demo

Keep both servers running. From `drishti-backend`, start the monitor and simulator in separate PowerShell terminals.

```powershell
# Monitor terminal
.\.venv\Scripts\python.exe .\scripts\monitor_alerts.py
```

```powershell
# Simulator terminal
.\.venv\Scripts\python.exe .\scripts\simulate_readings.py
```

The simulator reports `CR101` as empty while drawing **250 W**, then reports it as occupied. Watch the wastage alert appear after the vacancy threshold and resolve after the occupied reading arrives. Reopen the Alerts page to load the latest saved status. In **Analytics & Reports**, select **Export CSV** to download the readings.

## Project Scope

DRISHTI is a local demonstration prototype with simulated occupancy and energy data. Live camera-based person detection, ESP32/PZEM-004T integration, staff authentication, and deployment are future work.
