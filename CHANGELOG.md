# Changelog

## [1.0.4] - 2026-12-05

### Fixed
- **CI failed on a clean checkout**: the v1 API tests only passed when a developer's `backend/data/reporevive.db` already existed, so a fresh GitHub Actions checkout failed with `no such table: users`. Added `backend/tests/conftest.py`, which points `DATA_DIR` at a throwaway directory before importing the app, registers the models, and creates both the SQLAlchemy and legacy sqlite schemas. Removed the per-module `DATA_DIR` override from `test_api.py`. The suite now passes with no `.env` and no pre-existing `data/` directory.
- **Python repositories without tests were permanently locked**: Python 3.12+ makes `unittest` exit with code 5 and print `NO TESTS RAN` when discovery finds nothing. The sandbox treated that as a failing baseline, so `verified_no_tests` and the human sign-off path were unreachable. It is now classified as `passed_no_tests`.
- **Docker daemon outages misreported as repository failures**: when the Docker CLI cannot reach the daemon, the sandbox now reports `unavailable` → `verification_unavailable` instead of `baseline_failed`. Export stays locked either way, but the reason is accurate.
- **Gemini truncated responses**: the provider now joins all response parts instead of using only `parts[0]`, rejects `finishReason=MAX_TOKENS`, and raises a readable error when a request is blocked or returns no text. A truncated replacement can no longer be saved as a proposal.
- **Empty default branch in the repository header**: `RepositoryResponse` now includes `default_branch`.
- **pytest collected imported repository snapshots**: added `backend/pytest.ini` (`testpaths = tests`) so files under `backend/data/` are never imported by the test run.
- **Restored overwritten source files**: `backend/app/auth.py` (password/JWT/rate-limiter helpers), `backend/app/__init__.py`, and the legacy `backend/main.py` entrypoint had been replaced by copies of unrelated modules. Restored them so the suite collects and all tests pass again.

### Added
- **`docs/PROJECT_OVERVIEW.md`**: a standalone explanation of what RepoRevive does, its end-to-end workflow, architecture, verification state machine, security invariants, data model, API surface, setup, and limitations. Linked from `README.md`.
- **Configurable dev server**: `frontend/vite.config.js` now reads `VITE_PORT` and `VITE_API_TARGET`, so the dev server and API proxy can be moved when the default ports (5173/8000) are already in use.

### Verification
- `pytest`: 56/56 passing.
- `npm run build`: succeeded (43.75 kB CSS, 312.30 kB JS).
- End-to-end smoke test: automated path (`verified`) and manual sign-off path (`verified_manual`) both exported successfully with the correct `X-RepoRevive-Verification` header and report `verification_mode`; a failing baseline stayed locked with `409`.

## [1.0.3] - 2026-12-04

### Changed
- **Frontend redesign**: replaced the cyan-on-navy, gradient-and-emoji interface with an archival restoration direction: graphite surfaces, a single brass accent, IBM Plex Sans / Mono, line icons from `lucide-react`, sentence-case labels, and consistent 8/12/16px radii. The landing page now leads with a real recovery-console example instead of a gradient headline.
- **Every view redesigned**: Landing, Auth, Dashboard, Discovery, Repository analysis, Enhancement, Validation, Export, Settings, diff viewer, finding cards, risk badges, and the app footer now share the same type scale, spacing rhythm, and status language. Emoji status markers were replaced with icons or plain text.
- **Attribution**: added the required `unslop` credit (Damir Sokolovsky / @heydamir, CC BY 4.0) to the footer and documented the design direction in `docs/STATUS.md`.
- Added `lucide-react` to the frontend dependencies and an inline `BrandMark` component used by the navbar and auth screen.

### Verification
- `pytest`: 52/52 passing.
- `npm run build`: succeeded; production CSS is 43.6 kB and the JS bundle is 312.3 kB (90.5 kB gzip).
- Browser check: landing and auth render with no console errors, IBM Plex loads, both dark and light themes resolve to the intended tokens.

## [1.0.2] - 2026-12-04

### Security
- **Removed hardcoded demo credentials** from the login page. The accounts and passwords no longer appear in source or the production bundle.
- Corrected the login footer to describe signed, expiring access tokens instead of claiming tokens are "encrypted".

### Fixed
- **Same-origin API access**: the frontend now defaults to `/api/v1` and uses the Vite/Nginx proxy, so the documented `http://localhost` Docker deployment no longer fails CORS. Added a Vite dev proxy and the port-80 origins to the backend allowlist.
- **PostgreSQL startup**: added `asyncpg`, which the async SQLAlchemy URL (`postgresql+asyncpg://`) requires. The Compose stack can now connect and run migrations.
- **Fail-closed regression verification**: a proposal only reaches `verified` after a real passing baseline and changed test run. `docker_unavailable` and `verified_no_tests` now map to `verification_unavailable` / `verification_incomplete`, which block export instead of silently unlocking it. Baseline failures and unsupported languages are also classified separately (`baseline_failed`, `unsupported_language`) so a repository that cannot run its own suite is never reported as a regression caused by the patch.
- **Binary target guard**: proposal creation now rejects binary and metadata files (`.DS_Store`, images, archives, etc.) by NUL-byte and extension checks, instead of attempting to "enhance" content that is not source code.
- **Validation UI**: syntax failures are shown as errors, unavailable/no-test regression runs are reported as not verified, action buttons match the backend state machine, and failed/unavailable runs can be retried.
- **Gemini model default**: updated from the retired `gemini-1.5-flash` to `gemini-3.5-flash-lite`, which Google currently recommends for new API keys. The Settings label and `.env.example` were updated to match.
- **Latest-analysis 500**: `GET /repositories/{id}/analyses/latest` touched the `repository` relationship in a sync context, raising `MissingGreenlet` and returning 500 for repositories without an analysis. It now uses `job.repository_id` directly.

### Added
- **Manual sign-off for repos without tests**: when the sandbox reports `verified_no_tests` or `unsupported_language`, a reviewer can explicitly acknowledge that no automated regression ran and approve export (`verified_manual`). The decision is audit-logged, the JSON/HTML reports record `verification_mode: manual_human_signoff`, and downloads carry an `X-RepoRevive-Verification` header. Repositories whose own tests fail (`baseline_failed`) remain locked.
- **Ruby regression runner**: repositories with `primary_language` Ruby now run their `test/**/*_test.rb` / `test/**/test_*.rb` suites in a hardened `ruby:3.3-slim` container. Repositories with no test files are reported as "no tests discovered" instead of a false pass. Configurable via `RUBY_TEST_IMAGE`.

### Changed
- Added `backend/.dockerignore` and `frontend/.dockerignore` to keep `.venv`, `node_modules`, local data, and env files out of build contexts.
- Frontend Docker build now uses `npm ci` for reproducible installs from the lockfile.

## [1.0.1] - 2026-12-03

### Fixed
- **AI Enhancement "Failed to fetch"**: Unhandled provider errors (for example a missing `OPENAI_API_KEY`) previously produced a 500 response without CORS headers, which the browser surfaced as an opaque network failure. The API now returns a readable JSON error (`400` for missing keys/invalid input, `502` for upstream provider failures) and logs the cause.
- **CORS on error responses**: CORS middleware is now the outermost middleware so error responses always include the required CORS headers.
- **Missing API key guidance**: The Enhancement UI now explains which provider keys are required and blocks manual-mode submissions without replacement content instead of sending an invalid request.
- **`.env` discovery**: Settings now load both `backend/.env` and the project-root `.env` created by the documented `cp .env.example .env` step.
- **Network error message**: The frontend API client replaces the browser's generic "Failed to fetch" with an actionable message that names the API URL.

### Changed
- `.env.example` AI/GitHub keys are commented out by default so an unconfigured local checkout clearly falls back to manual/offline enhancement.

## [1.0.0] - 2026-11-28

### Added
- **Multi-Language Analysis Engine**: Modular adapter architecture supporting compiler-grade Python AST, JS/TS pattern analysis, Java, Go, Rust, C/C++, PHP, Ruby heuristics, dependency health auditing, and secrets detection.
- **Hybrid RAG & Retrieval Engine**: Function-level and class-level AST chunking, dual-mode embeddings (`sentence-transformers/all-MiniLM-L6-v2` dense semantic vectors + `hash-384-offline-nonsemantic` fallback), and Reciprocal Rank Fusion (RRF).
- **Normalized Relational Schema**: 13 SQLAlchemy 2.0 tables with Alembic migrations, foreign keys, indexes, and user data isolation.
- **Production Authentication & Security**: JWT access tokens, refresh token rotation, Bcrypt password hashing with legacy scrypt support, sliding window rate limiting, and security headers.
- **Assisted Code Enhancement**: Unified Git diffs, side-by-side diff viewer, exact patch-hash approval verification (`sha256([sha, path, replacement])`), and rollback support.
- **Isolated Docker Sandbox**: Hardened non-root disposable containers with disabled networking, read-only mounts, and CPU/memory quotas for baseline and regression testing.
- **Modern React 19 Frontend**: Full-stack multi-page UI including Landing, Dashboard, Discovery, Repository Analysis, AI Enhancement, Validation, Export, and Settings with dark/light themes. Configured Vite dev server with explicit localhost binding and launched live in Google Chrome.
- **Export & Compliance Center**: Git patch export, revived ZIP packaging, JSON reports, and human-readable HTML reports with license validation.
- **Empirical Benchmark Suite**: Automated evaluation across 20 open-source repositories measuring import success (100%), precision (100%), and patch applicability (100%).
- **Docker Compose Stack**: Integrated PostgreSQL + pgvector, Redis, Celery worker, FastAPI backend, and Nginx frontend.

---

## [0.3.0]
- Added account isolation, persistent vectors, optional learned embeddings, background analysis, and heuristic adapters.

## [0.2.0]
- Added optional PostgreSQL, token gate, retrieval, risk heuristic, generic language checks, Docker regression adapter, rollback, report/archive exports, unit tests, and CI.
