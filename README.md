# APIx — India's Real-Time Airfare Price Index

**"What Indian Travellers Actually Pay."**  
Developed by **Team Binary Beasts** | **Smart India Hackathon 2026** | **Problem Statement SIH26056**  
Domain: Smart Automation | Context: Ministry of Statistics and Programme Implementation (MoSPI), Government of India

---

## Overview

**APIx** is a full-stack national-level aviation price intelligence platform engineered to collect, validate, decompose, and aggregate domestic economy airfare quotes into a transparent, route-weighted price index designed to supplement India's Consumer Price Index (CPI).

### Key Capabilities
- **Public Landing & Live Index Dashboard**: Real-time index tracking (Base = 100), daily/weekly/monthly movements, tax-inclusive vs tax-exclusive indices, arithmetic vs geometric (Jevons) aggregation, YoY coverage guardrail (< 365 days), interactive filters, and CSV / Excel / PDF exports.
- **Route Explorer & Interactive India Map**: Monitors 10 configurable domestic trunk city-pairs (`DEL-BOM`, `BOM-BLR`, `DEL-BLR`, `DEL-CCU`, `BOM-MAA`, `BLR-HYD`, `DEL-HYD`, `MAA-CCU`, `BOM-GOI`, `DEL-COK`) with carrier comparisons, booking-window curves, and fare volatility (CV).
- **Airline & OTA Intelligence (Compliant Adapters)**: Modular Python adapters honoring `robots.txt`, rate-limiting, exponential back-off, zero PII collection, and zero CAPTCHA/anti-bot circumvention. External sources awaiting credentials are transparently marked `pending_live_permission`.
- **Data Processing & Cleaning Engine**: Pandas/NumPy pipeline separating Base Fare, Taxes (GST/UDF/PSF), and Mandatory Airline Charges while preserving every rejected duplicate/outlier in `excluded_quotes` for human-in-the-loop audit.
- **Admin Operations Console**: JWT + RBAC (`admin`, `analyst`) portal for route/weight management (`Σ weights = 1.0`), source controls, outlier approval/rejection, methodology switching, user/session management, and audit logs.

---

## 1. Prerequisites

- **Python**: 3.11+ (tested on Python 3.15.2)
- **Node.js & npm**: Node 20+ and npm 10+ (tested on Node v26.13.0 / npm 11.20.0)
- **Database**: SQLite (zero-config local default) or PostgreSQL 16 (production / Docker)
- **Optional**: Docker & Docker Compose for containerized deployment

---

## 2. Installation (Windows & Linux/macOS)

### Backend Setup
```powershell
cd apix\backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend Setup
```powershell
cd apix\frontend
npm.cmd install
```

---

## 3. Environment Configuration

Copy `.env.example` to `.env` inside `apix\backend\` (or project root):
```powershell
copy apix\.env.example apix\backend\.env
```
Update `JWT_SECRET_KEY`, `DEV_ADMIN_PASSWORD`, and `DEV_ANALYST_PASSWORD` before any non-local deployment. Never commit production credentials.

---

## 4. Database Setup & Migrations

By default, local development uses `sqlite:///./apix.db`. To use PostgreSQL, set `DATABASE_URL=postgresql+psycopg://apix:password@localhost:5432/apix` in `.env`.

Run Alembic migrations:
```powershell
cd apix\backend
.\.venv\Scripts\alembic.exe upgrade head
```

---

## 5. Loading Reproducible Sample Data

On first backend startup (when `SYNTHETIC_DEMO_MODE=true`), APIx automatically seeds airports, the 10 city-pair routes (weights summing to `1.0`), airlines, source adapters, and 35 days of clearly labelled synthetic airfare observations.

You can also run the standalone seed script:
```powershell
cd apix
.\backend\.venv\Scripts\python.exe database\seed\run_seed.py
```

---

## 6. Starting the Backend

```powershell
cd apix\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Swagger UI**: `http://127.0.0.1:8000/docs`
- **ReDoc**: `http://127.0.0.1:8000/redoc`

---

## 7. Starting the Frontend

```powershell
cd apix\frontend
npm.cmd run dev
```
Open **`http://localhost:5173`** in your browser. Vite proxies `/api/*` automatically to `http://127.0.0.1:8000`.

---

## 8. Running Tests

### Backend Tests (Pytest)
```powershell
cd apix\backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Tests (Vitest + React Testing Library)
```powershell
cd apix\frontend
npm.cmd run test
```

---

## 9. Building for Production

```powershell
cd apix\frontend
npm.cmd run build
```

### Docker Compose Deployment (PostgreSQL + Redis + FastAPI + Nginx/React)
```bash
cd apix
docker compose up --build -d
```

---

## 10. Configuring Permitted Live Data Sources

1. Obtain authorized API access or partner credentials for airline/OTA endpoints (e.g., NDC feeds, MoCA/DGCA tariff exchange, or permitted OTA affiliate APIs).
2. Implement the live HTTP/Playwright response parser inside the corresponding adapter class in `apix/backend/app/scrapers/adapters.py` and configure its permitted endpoint URL.
3. Set `SYNTHETIC_DEMO_MODE=false` in `.env` (or via Admin Console settings) and trigger a manual or scheduled collection run.
4. All live adapters automatically enforce `robots.txt`, rate caps, exponential back-off, and halt immediately on `HTTP 403/429` or CAPTCHA challenges.

---

## 11. Database Backups (PostgreSQL)

```bash
pg_dump -U apix -h localhost -Fc apix > apix_backup_$(date +%Y%m%d).dump
```
Administrators can also download a JSON configuration & index snapshot directly from **Admin Console → Audit & System → Download JSON Backup**.

