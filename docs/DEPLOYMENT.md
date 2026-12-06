# RepoRevive Deployment & DevOps Guide

## Deployment Options

RepoRevive can be deployed either via **Docker Compose (Recommended)** for multi-container production topologies or manually on local development workstations.

---

## 1. Quickstart with Docker Compose

### Prerequisites
- Docker Engine 24+ and Docker Compose v2+
- Pre-pulled testing images (for isolated regression tests):
  ```bash
  docker pull python:3.12-slim
  docker pull node:22-slim
  ```

### Startup Steps
1. Clone the repository and configure environment variables:
   ```bash
   cp .env.example .env
   # Edit .env to set your POSTGRES_PASSWORD, SECRET_KEY, and optional API keys
   ```

2. Launch all services:
   ```bash
   docker compose up -d --build
   ```

3. Verify running containers:
   ```bash
   docker compose ps
   ```
   Services running:
   - `reporevive_db`: PostgreSQL 16 with `pgvector`
   - `reporevive_redis`: Redis 7 alpine cache & broker
   - `reporevive_backend`: FastAPI app running Alembic migrations on boot
   - `reporevive_worker`: Celery worker for async analysis & embeddings
   - `reporevive_frontend`: Nginx serving optimized React 19 SPA (ports 80 and 5173)

4. Access the application:
   - Frontend: `http://localhost:5173` or `http://localhost`
   - API Docs: `http://localhost:8000/docs`
   - Health Check: `http://localhost:8000/api/v1/health`

---

## 2. Manual Local Development Setup

### Backend Terminal:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Run backend
python run.py
```
Backend will be live at `http://127.0.0.1:8000`.

### Frontend Terminal:
```bash
cd frontend
npm install
npm run dev
```
Frontend will be live at `http://localhost:5173`.

### Optional Celery Worker Terminal:
```bash
cd backend
source .venv/bin/activate
celery -A app.tasks.celery_app.celery_app worker --loglevel=info
```

---

## 3. Database Migrations Management

- **Apply latest migrations**:
  ```bash
  cd backend && alembic upgrade head
  ```
- **Rollback last migration**:
  ```bash
  cd backend && alembic downgrade -1
  ```
- **Generate new migration revision**:
  ```bash
  cd backend && alembic revision -m "description_of_change"
  ```
