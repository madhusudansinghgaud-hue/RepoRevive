# RepoRevive v1.0
### An AI-Powered Framework for Abandoned Software Project Recovery

RepoRevive is an intelligent full-stack framework that discovers inactive, unmaintained, or abandoned GitHub repositories, performs compiler-grade multi-language static analysis, generates surgical code modernization proposals with hybrid semantic RAG, and validates patches in disposable Docker sandboxes.

---

## Key Features

- **Automated Repository Discovery & Risk Scoring**: Scans GitHub with advanced filters or accepts direct repository URLs. Calculates a 0-100 composite maintenance risk score based on commit recency, archive flags, open issues backlog, and licensing clarity.
- **Compiler-Grade Multi-Language Analysis**: Deep AST parsing for Python, pattern analyzers for JavaScript & TypeScript, and heuristics for Java, Go, Rust, C, C++, PHP, and Ruby. Audits dependencies and detects committed secrets.
- **Hybrid RAG Retrieval Engine**: Combines 384-dimensional dense semantic embeddings (`sentence-transformers/all-MiniLM-L6-v2` or offline `hash-384`) with keyword overlap using Reciprocal Rank Fusion (RRF). Strictly defended against prompt injection.
- **Human-Assisted Enhancement & Diffing**: Features side-by-side and unified diff viewers, exact patch-hash approval verification (`sha256([commit_sha, path, replacement])`), and instantaneous rollback.
- **Isolated Disposable Docker Sandboxes**: Runs syntax and regression tests inside non-root, read-only containers with disabled networking (`--network=none`) to protect the host against untrusted workloads.
- **License-Aware Export**: Generates Git patches, revived ZIP archives, and JSON/HTML audit reports respecting original open-source license attribution.

---

## Quickstart with Docker Compose

1. Clone and configure:
   ```bash
   cp .env.example .env
   ```

2. Start all services:
   ```bash
   docker compose up -d --build
   ```

3. Open in browser:
   - Frontend: `http://localhost:5173` or `http://localhost`
   - API Docs: `http://localhost:8000/docs`

---

## Local Development Setup

### Backend (Terminal 1)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start API server
python run.py
```

### Frontend (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```

### Run Tests (50 Tests)
```bash
cd backend
source .venv/bin/activate
PYTHONPATH=. pytest -v
```

### Run Empirical Benchmark Suite (20 Repositories)
```bash
cd backend
source .venv/bin/activate
PYTHONPATH=. python benchmark_runner.py
```

---

## Architecture & Documentation

- [Project Overview — How It Works](file:///docs/PROJECT_OVERVIEW.md)
- [System Architecture](file:///docs/ARCHITECTURE.md)
- [Database Schema & ERD](file:///docs/SCHEMA.md)
- [REST API Reference](file:///docs/API_DOCUMENTATION.md)
- [Security Model & Threat Defense](file:///docs/SECURITY.md)
- [Empirical Benchmark Results](file:///docs/BENCHMARK_RESULTS.md)
- [Test Report](file:///docs/TEST_REPORT.md)
- [Deployment & DevOps](file:///docs/DEPLOYMENT.md)
- [Architectural Decisions (ADR)](file:///docs/DECISIONS.md)
- [Project Status](file:///docs/STATUS.md)
- [Assistant Handoff](file:///docs/HANDOFF.md)
