# Coding Assistant Handoff Guide

## Project Identity & Current State
- **Project**: RepoRevive — An AI-Powered Framework for Abandoned Software Project Recovery
- **Current Release**: v1.0 Production-Ready Full-Stack Framework
- **Primary Languages**: Python 3.12+ (Backend), JavaScript / React 19 (Frontend)
- **Database**: PostgreSQL with `pgvector` extension; SQLite fallback with JSON text vectors
- **ORM / Migrations**: SQLAlchemy 2.0 async mapped models + Alembic migrations (`alembic upgrade head`)

---

## Critical Invariants & Rules
1. **Human Oversight Invariant**: Never push or execute autonomous modifications directly against upstream repositories. All enhancements produce proposed diffs requiring explicit developer approval.
2. **Untrusted Code Invariant**: Never execute imported third-party code on the host machine. All execution must be confined to ephemeral non-root, read-only Docker containers (`--network=none`).
3. **Immutable Snapshots**: Original repository snapshots stored in `data/{id}/snapshot` must remain read-only and immutable.
4. **Data Isolation**: All queries must enforce `user_id == current_user.id` or `owner_id == current_user.id`.
5. **Exact Patch Hashes**: Reviews verify `sha256([commit_sha, path, replacement])`. Any subsequent alteration invalidates previous approval.
6. **No Committed Secrets**: Never commit `.env` or credentials.

---

## Quick Commands for Successive AI Assistants

- **Run all backend tests (50 tests)**:
  ```bash
  cd backend && source .venv/bin/activate && PYTHONPATH=. pytest -v
  ```

- **Run empirical benchmark suite (20 repositories)**:
  ```bash
  cd backend && source .venv/bin/activate && PYTHONPATH=. python benchmark_runner.py
  ```

- **Build frontend**:
  ```bash
  cd frontend && npm run build
  ```

- **Run Alembic migration**:
  ```bash
  cd backend && source .venv/bin/activate && alembic upgrade head
  ```

- **Start backend**:
  ```bash
  cd backend && source .venv/bin/activate && python run.py
  ```

- **Start frontend dev server**:
  ```bash
  cd frontend && npm run dev
  ```

- **Start Docker Compose stack**:
  ```bash
  docker compose up -d --build
  ```
