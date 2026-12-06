# RepoRevive v1.0 — Test Report

## Test Execution Summary

- **Test Suite Status**: 50 / 50 PASSED (100% pass rate)
- **Execution Environment**: macOS Apple Silicon M1 (Darwin 24.6.0), Python 3.13.9, pytest 9.2.0
- **Duration**: ~13.4 seconds
- **Failures**: 0
- **Errors**: 0
- **Warnings**: 0 (Clean Pydantic V2 ConfigDict migration)

---

## Test Suites Matrix

| Suite Module | Tests Count | Scope & Verifications | Result |
| :--- | :--- | :--- | :--- |
| `tests/test_analyzers.py` | 8 | Compiler-grade Python AST rules, JS/TS vulnerabilities, Java/Go/Rust/C heuristics, dependencies, secrets. | **PASSED** |
| `tests/test_ai_rag.py` | 6 | 384-dim embeddings, AST code chunking, cosine similarity, keyword overlap, unified diffs, prompt injection safety. | **PASSED** |
| `tests/test_api_v1.py` | 4 | API health check, user registration, JWT authentication flow, user isolation, system settings. | **PASSED** |
| `tests/test_auth_jwt.py` | 5 | Bcrypt hashing, scrypt backward compatibility, JWT claims verification, refresh token rotation, rate limiter. | **PASSED** |
| `tests/test_benchmark_synthetic.py` | 7 | End-to-end synthetic repository analysis across Python, JS, Go, Rust, retrieval recall, patch hashes, syntax matrix. | **PASSED** |
| `tests/test_celery_worker.py` | 2 | Celery task configurations, Redis serialization, worker health check endpoint. | **PASSED** |
| `tests/test_database_integration.py` | 1 | Async SQLAlchemy models, table relationships, foreign keys, cascade deletes, query execution. | **PASSED** |
| `tests/test_github_service.py` | 3 | GitHub service headers, maintenance risk scoring (recent healthy vs abandoned projects). | **PASSED** |
| `tests/test_security.py` | 4 | Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`), unauthorized blocks, path traversal defenses. | **PASSED** |
| `tests/test_services.py` | 4 | Original v0.3 test suite preservation (vector norm, lexical retrieval, TODO markers, risk heuristic). | **PASSED** |
| `tests/test_api.py` | 2 | Original v0.3 API and persistent retrieval tests preservation. | **PASSED** |
| `tests/test_validation_export.py` | 4 | Syntax parser validation, license allowlisting, JSON & HTML report generation, enhanced ZIP archive creation. | **PASSED** |

---

## Frontend Build & Verification

- **Frontend Framework**: React 19, Vite 6
- **Build Status**: **PASSED** (`vite build` completed in 834ms)
- **Module Count**: 38 modules transformed
- **Output Artifacts**:
  - `dist/index.html` (0.34 kB)
  - `dist/assets/index-*.css` (24.41 kB)
  - `dist/assets/index-*.js` (283.80 kB)
- **Dependencies**: 0 vulnerabilities (`npm audit`)
- **Compatibility**: Tested for macOS Apple Silicon M1 and standard modern browsers.
