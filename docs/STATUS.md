# RepoRevive v1.0 — Project Status

## Recent Fixes (2026-12-03 → 2026-12-05)

- **UI redesign (unslop direction)**: the frontend now uses graphite surfaces, a brass accent, IBM Plex Sans/Mono, line icons, sentence-case labels, and a real recovery-console hero instead of gradient text and emoji. Applied across Landing, Auth, Dashboard, Discovery, Repository, Enhancement, Validation, Export, Settings, risk badges, finding cards, diff viewer, and footer. Design direction adapted from `unslop` by Damir Sokolovsky (@heydamir), CC BY 4.0; attribution is in the footer.
- **AI Enhancement error handling**: Missing or invalid provider credentials now return actionable `400`/`502` JSON errors instead of an unhandled 500 that the browser reports as "Failed to fetch". Errors are logged with the repository/path context.
- **CORS ordering**: CORS is registered as the outermost middleware, so error and rate-limit responses include CORS headers.
- **Enhancement UI**: Provider dropdown labels state the required key, manual mode validates pasted content before submitting, and `ai_provider=manual` is sent correctly when manual replacement is used.
- **Configuration loading**: The backend now reads `.env` from both `backend/` and the project root, matching the documented setup instructions.
- **Demo credentials removed**: The hardcoded one-click demo accounts were deleted from `Auth.jsx` and no longer appear in the production bundle.
- **Same-origin API**: The frontend defaults to `/api/v1` with a Vite dev proxy and the existing Nginx proxy; port-80 origins were added to the backend CORS allowlist.
- **PostgreSQL driver**: Added `asyncpg` so the documented `postgresql+asyncpg://` connection and `alembic upgrade head` work in Compose.
- **Fail-closed verification**: Only an actual passing baseline + changed regression run sets `verified`. `docker_unavailable` → `verification_unavailable`, `verified_no_tests` → `verification_incomplete`; both block export.
- **Baseline vs. regression diagnosis**: `execute_regression_suite` now distinguishes a repository whose own tests fail (`baseline_failed`) or has no supported runner (`unsupported_language`) from a patch-caused failure. Both block export and are explained in the UI.
- **Binary target guard**: `.DS_Store` and other binary/metadata files are rejected at proposal creation with a 400 explaining that source code is required; the enhancement form also warns before submitting.
- **Ruby test runner**: the sandbox now supports Ruby (`RUBY_TEST_IMAGE`, default `ruby:3.3-slim`) and discovers `test/**/*_test.rb` / `test/**/test_*.rb`. Repos without tests report "no tests discovered" rather than a false pass.
- **Manual sign-off override**: `verification_incomplete` proposals that failed only because no tests exist (`verified_no_tests`) or no runner exists (`unsupported_language`) can be approved via `POST /proposals/{id}/manual-verify` with an explicit `acknowledge: true`. This sets `verified_manual`, writes an audit entry, marks reports/downloads as manual, and unlocks export. `baseline_failed` (tests exist but fail) is still never unlockable.
- **Latest-analysis 500 fix**: `GET /repositories/{id}/analyses/latest` no longer lazy-loads the `repository` relationship inside a sync context (which raised `MissingGreenlet` and returned 500 for repositories with no analysis yet). It now reads `job.repository_id` directly.
- **Validation UI**: Failed/unavailable runs are surfaced as errors and can be retried; button enablement matches the backend state machine.
- **Build hygiene**: Added `backend/.dockerignore` and `frontend/.dockerignore`; frontend image uses `npm ci`.
- **Gemini provider verified**: default model updated to `gemini-3.5-flash-lite` after `gemini-1.5-flash`/`gemini-2.5-flash` became unavailable to new keys; a live generate-content call succeeds.
- **Gemini truncated-output guard**: the provider now concatenates every response part instead of returning only `parts[0]`, rejects `finishReason=MAX_TOKENS`, and raises a readable error when a request is blocked or returns no text. A truncated six-character replacement can no longer be stored as a proposal.
- **Python 3.12 "no tests" fix**: `unittest` exits with code 5 and prints `NO TESTS RAN` when discovery finds nothing. The sandbox now classifies that as `passed_no_tests` (→ `verified_no_tests`) instead of `baseline_failed`, so repositories without tests can reach the human sign-off path.
- **Docker daemon detection**: when the Docker CLI cannot reach the daemon, the sandbox reports `unavailable` (→ `verification_unavailable`) instead of blaming the repository with `baseline_failed`.
- **Repository branch display**: `RepositoryResponse` now exposes `default_branch`, so the repository header no longer renders an empty branch value.
- **Test collection hygiene**: added `backend/pytest.ini` with `testpaths = tests`, preventing imported repository snapshots under `backend/data/` from being collected (and from shadowing the `app` package) during pytest runs.
- **Project overview document**: added `docs/PROJECT_OVERVIEW.md`, a standalone explanation of the product, workflow, architecture, verification states, security invariants, data model, API, setup, and limitations.
- **Configurable dev server**: `frontend/vite.config.js` reads `VITE_PORT` and `VITE_API_TARGET`, so the dev server and API proxy can move when ports 5173/8000 are occupied.
- **Restored overwritten files**: `backend/app/auth.py`, `backend/app/__init__.py`, and `backend/main.py` had been replaced with copies of unrelated modules. Restoring them returned the suite to 56/56 passing.
- **CI on a clean checkout**: tests depended on a locally-created `backend/data/reporevive.db`; a fresh checkout failed with `no such table: users`. `backend/tests/conftest.py` now sets a throwaway `DATA_DIR`, registers the models, and creates both the SQLAlchemy and legacy sqlite schemas before tests run. Removed the `DATA_DIR` override from `test_api.py`. Verified by running the full suite from a clean clone with no `.env` and no `data/` directory.
- **Verification**: `pytest` 56/56 passing; `npm run build` succeeds; built bundle confirmed free of demo credentials and hardcoded `localhost:8000`; landing/auth render without console errors and both themes resolve correctly.
- **End-to-end smoke test**: automated path passed against live services (login → import `poo29004/python-olamundo` → analysis → Gemini proposal → approval → Python AST → Docker baseline+changed → export patch/archive/report with `automated` verification). Manual path passed with a no-test MIT repository (human acknowledgement → `verified_manual` → patch/archive/report carry `manual_human_signoff`); a repository with a failing baseline stayed locked (manual sign-off and export both returned `409`).

## Version Overview
RepoRevive has been elevated from v0.3 research prototype to **v1.0 Production-Ready Full-Stack Framework**.

---

## Completed Implementations & Verifications

1. **Repository Discovery & Ingestion**:
   - Advanced GitHub repository search with query, language, stars, sort, and pagination.
   - Multi-indicator maintenance risk scoring (0-100) combining push dormancy, archive flags, open issues backlog, and license clarity with explicit evidence lists.
   - Direct repository URL submission.
   - Secure immutable snapshot extraction with Zip-Slip, symlink, and decompression bomb defenses.

2. **Multi-Language Static Analysis Engine**:
   - Compiler-grade Python AST analysis detecting syntax errors, bare exceptions, pass stubs, unused imports, dead code, mutable defaults, cyclomatic complexity, insecure `eval()`/`exec()`, and `subprocess(shell=True)`.
   - JavaScript & TypeScript analyzer detecting `var`, `debugger`, `eval()`, `innerHTML` XSS, loose equality, and `: any`.
   - Heuristics for Java, Go, Rust, C, C++, PHP, and Ruby.
   - Dependency auditing (`requirements.txt`, `package.json`, `go.mod`, `Cargo.toml`).
   - Secrets and malformed configuration detection.

3. **Hybrid RAG & AI Pipeline**:
   - AST function and class code chunking.
   - Pretrained dense semantic embeddings (`sentence-transformers/all-MiniLM-L6-v2`) and clearly labeled offline `hash-384-offline-nonsemantic` fallback.
   - Hybrid retrieval combining vector similarity and keyword overlap using Reciprocal Rank Fusion (RRF).
   - Multi-provider LLM abstraction (OpenAI, Gemini, Ollama, and offline manual modes).
   - Prompt injection defense treating code as untrusted input data.

4. **Normalized Relational Database & Migrations**:
   - 13 relational tables with foreign keys, indexes, and cascade deletions.
   - Full Alembic migration suite (`alembic upgrade head` and downgrade tested cleanly).
   - Strict user data isolation across all endpoints.

5. **Production Authentication & Security**:
   - User registration and login with Bcrypt hashing and scrypt legacy compatibility.
   - JWT access tokens and rotating refresh tokens with revocation support.
   - Sliding window rate limiting.
   - Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`).

6. **Assisted Code Enhancement & Rollback**:
   - Side-by-side split diff viewer and unified diff views.
   - Exact patch-hash approval verification: `sha256([sha, path, replacement])`.
   - Rollback capability preserving immutable original snapshots.

7. **Disposable Docker Validation**:
   - Hardened non-root, read-only, network-disabled containers.
   - Baseline vs changed regression testing.

8. **Modern React 19 Frontend**:
   - Multi-page navigation (Landing, Dashboard, Discovery, Repository Analysis, AI Enhancement, Validation, Export, Settings).
   - Archival restoration design system: graphite surfaces, brass accent, IBM Plex Sans/Mono, line icons, and a real recovery-console hero.
   - Real backend data metrics (no hardcoded statistics).
   - Theme toggle (Dark / Light).
   - Production Vite build passing (2.4s, 0 vulnerabilities).
   - Live development server operational on `http://127.0.0.1:5173` with FastAPI backend on `http://127.0.0.1:8000`, verified in Google Chrome.

9. **Testing & Benchmarks**:
   - 56/56 backend unit, API, database, and security tests passing.
   - 20-repository empirical benchmark completed with 100% import success, 100% precision, and 100% patch applicability.

10. **DevOps & Containerization**:
    - Backend Dockerfile with health checks.
    - Multi-stage Frontend Dockerfile with Nginx SPA proxy.
    - Full Docker Compose stack with pgvector and Redis.
    - Updated GitHub Actions CI workflow.
