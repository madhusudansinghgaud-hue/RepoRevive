# RepoRevive v1.0 — How It Works and What It Does

**Document version:** 1.0  
**Last updated:** 2026-12-05  
**Audience:** reviewers, maintainers, and anyone receiving the project archive

---

## 1. What RepoRevive is

RepoRevive is a full-stack web application for **recovering abandoned GitHub projects**.

It finds dormant repositories, takes an immutable snapshot of their code, analyzes that code for real defects, proposes a focused patch with an AI assistant (or a manual replacement), requires a human to approve that patch, verifies the change inside a disposable Docker sandbox, and then exports a patch or a revived ZIP with license attribution intact.

The core idea is simple:

> RepoRevive does the tedious diagnosis and patch preparation, but **a human makes every decision and no imported code ever runs on the host machine**.

It is not an autonomous coding agent. It never pushes to GitHub, never rewrites a repository behind the user's back, and never treats a generated patch as safe until it has been reviewed and validated.

---

## 2. The problem it solves

Old open-source projects are often:

- abandoned but still useful;
- hard to evaluate because nobody knows where the problems are;
- risky to modernize because a small change can break behaviour;
- unpleasant to update because the code style, dependencies, and tests are outdated.

RepoRevive shortens the loop from *"this repo looks abandoned"* to *"here is a reviewed, tested patch I can apply"* while keeping the risk visible at every step.

---

## 3. What it does

### Discovery and ingestion

- Searches GitHub for inactive repositories by query, language, stars, and sort order.
- Accepts a direct public repository URL.
- Computes a 0–100 **maintenance risk score** from push recency, archive status, issue backlog, license clarity, and community activity.
- Downloads the repository at an exact commit SHA and stores it as an **immutable snapshot**.
- Defends the download against Zip-Slip paths, symlinks, decompression bombs, oversized archives, and excessive file counts.

### Static analysis

- **Python:** compiler-grade AST analysis for syntax errors, bare `except`, `pass` stubs, unused imports, dead code, mutable default arguments, high cyclomatic complexity, `eval()`/`exec()`, and `subprocess(shell=True)`.
- **JavaScript / TypeScript:** legacy `var`, `debugger`, `console.log`, `eval()`, `innerHTML` XSS, loose equality, and `: any`.
- **Java, Go, Rust, C, C++, PHP, Ruby:** language-aware heuristics.
- **Dependencies:** audits `requirements.txt`, `package.json`, `go.mod`, and `Cargo.toml` for unpinned or wildcard versions and deprecated libraries.
- **Config and secrets:** flags committed API keys, private keys, cloud tokens, and malformed JSON.

### AI-assisted enhancement

- Chunks code by function/class (Python AST) or sliding window (other languages).
- Retrieves relevant context with hybrid search: dense embeddings plus keyword overlap, merged with Reciprocal Rank Fusion (RRF).
- Supports OpenAI, Google Gemini, Ollama, and a deterministic offline mode.
- Treats repository content as untrusted data and frames it with prompt-injection defenses.
- Produces a **complete replacement file** and a unified diff — never a blind search-and-replace.

### Human review

- Side-by-side and unified diff views.
- Approval is bound to an exact patch hash: `sha256(commit_sha, path, replacement)`.
- Editing the replacement invalidates the previous approval.
- Rejection, revision, and rollback are first-class actions.
- Every review decision is written to an audit log.

### Sandbox validation

- Syntax validation runs first (Python AST, JSON parser, or a language-specific skip).
- Regression validation compares the **baseline** repository with the **changed** repository:
  - both are copied to temporary directories;
  - the change is applied only to the "after" copy;
  - both copies run the repository's test suite in separate hardened containers.
- Only a passing baseline **and** a passing changed run produce `verified`.
- If the repository has no tests or no supported runner, export stays locked unless a human explicitly signs off (see below).
- If the repository's own tests already fail, the proposal can never be unlocked — the failure is not attributable to the patch, but it is still real breakage.

### Export and compliance

- Exports a Git-compatible `.patch`.
- Exports a revived repository `.zip` that contains the enhanced file, the original snapshot content, the patch, and an audit report.
- Exports JSON and HTML audit reports.
- Checks the repository license against an allowlist before distributing code.
- Records whether verification was automated or a manual human sign-off:
  - downloads carry `X-RepoRevive-Verification: automated` or `manual_human_signoff`;
  - reports record `enhancement_proposal.verification_mode`.

---

## 4. The end-to-end workflow

```text
1. Discover or paste a GitHub URL
        ↓
2. Snapshot the repository at a commit SHA
        ↓
3. Run static analysis and store findings
        ↓
4. Generate a patch (AI or manual) for one file
        ↓
5. Human reviews the diff and approves / rejects
        ↓
6. Syntax check → Docker regression (baseline vs changed)
        ↓
7. Export patch / archive / report, or roll back
```

At every point the current state is explicit. The UI and API share the same state machine, so a button is only enabled when the backend would accept the action.

---

## 5. How it works internally

### 5.1 Architecture

```mermaid
flowchart TD
    User([Developer]) <--> FE[React 19 + Vite SPA]
    FE <-->|REST + JWT| API[FastAPI backend]

    subgraph Backend
        AUTH[Auth, sessions, rate limiting]
        ING[GitHub discovery + snapshot]
        AN[Multi-language analyzers]
        RAG[Chunking + hybrid retrieval]
        LLM[OpenAI / Gemini / Ollama / offline]
        VAL[Docker sandbox runner]
        EXP[Export + license checks]
    end

    API --> AUTH
    API --> ING
    API --> AN
    API --> RAG
    RAG --> LLM
    API --> VAL
    API --> EXP

    ING --> GH[GitHub API]
    API --> DB[(SQLite dev / PostgreSQL prod)]
    VAL --> DOCKER[Docker Engine]
    API -.optional.-> REDIS[(Redis)]
    REDIS -.optional.-> WORKER[Celery worker]
```

The application is deliberately modular:

| Layer | Location | Responsibility |
|---|---|---|
| HTTP API | `backend/app/routers/` | Auth, repositories, discovery, analysis, proposals, validation, export, dashboard, settings |
| Domain services | `backend/app/services/` | GitHub ingestion, validation, export/reporting |
| Analyzers | `backend/app/analyzers/` | Language-specific static analysis |
| AI pipeline | `backend/app/ai/` | Chunking, embeddings, retrieval, prompting, providers |
| Data model | `backend/app/models/__init__.py` | 13 SQLAlchemy tables and relationships |
| Frontend | `frontend/src/` | Hash-routed SPA with eight main views |
| Operations | `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml` | Containerized deployment |

### 5.2 Ingestion and immutable snapshots

`backend/app/services/github.py` talks to the GitHub API and codeload endpoints. When a repository is imported:

1. Metadata is fetched: name, URL, default branch, commit SHA, license, language, stars, issues, archived flag, and last push.
2. A risk score and an evidence list are computed and stored in `repositories.risk_details`.
3. The archive for the exact commit is downloaded (maximum 25 MB compressed).
4. Every archive member is validated before writing:
   - absolute paths and `..` components are rejected;
   - symlink entries are ignored;
   - total decompressed size is capped at 80 MB;
   - total file count is capped at 15,000.
5. Files are written under `backend/data/<repository_id>/snapshot/` and indexed in `repository_files`.
6. The snapshot is never modified in place. Every later proposal reads from it, and rollback simply leaves it untouched.

### 5.3 Static analysis

`POST /api/v1/repositories/{id}/analyses` walks the snapshot, chooses an analyzer by file type, and stores:

- `analysis_jobs`: status, progress, file paths, language distribution, dependencies;
- `findings`: rule, severity, file, line range, evidence, explanation, recommendation, and whether the finding is heuristic.

Findings are deterministic and explain themselves. This matters because the AI is used to *write a patch*, not to invent the diagnosis.

### 5.4 Hybrid RAG and AI proposals

When the user asks for an enhancement:

1. The target file is read from the immutable snapshot and checked for binary content and size (200 KB limit).
2. The repository is chunked (function/class level for Python, sliding window elsewhere).
3. A query is built from the file, the instruction, and relevant findings.
4. Hybrid retrieval ranks chunks with vector similarity and keyword overlap using RRF.
5. The selected provider receives a system prompt that explicitly treats repository text as untrusted data.
6. The response is cleaned, compared with the original, and stored as a complete replacement plus a unified diff.

Supported providers:

| Provider | Requirement |
|---|---|
| OpenAI | `OPENAI_API_KEY` |
| Google Gemini | `GEMINI_API_KEY` |
| Ollama | local server at `OLLAMA_URL` |
| Deterministic offline | no key; returns an instruction to use manual mode |

Gemini responses are concatenated across all parts. A response truncated by `MAX_TOKENS` is rejected rather than stored as a partial file.

### 5.5 Human review and patch-hash approval

A proposal starts in `pending_review`.

To approve it, the client submits the proposal's `patch_hash`. The backend recomputes:

```text
sha256(base_commit_sha + file_path + replacement_code)
```

If the hash does not match, approval fails. If the replacement is edited afterwards, the hash changes and the old approval no longer applies.

This gives a simple guarantee: **the code the human saw is the code that was approved**.

### 5.6 Sandbox validation and the verification state machine

Syntax validation runs on the host but only *parses* content; it does not execute it.

Regression validation runs in Docker with these flags:

```text
--rm
--pull=never
--network=none
--read-only
--cap-drop=ALL
--security-opt=no-new-privileges
--pids-limit=64
--memory=256m
--cpus=0.5
--user=65534:65534
--tmpfs=/tmp:rw,noexec,nosuid,size=32m
-v <repo>:/work:ro
```

Test runners:

| Language | Image | Command |
|---|---|---|
| Python | `python:3.12-slim` | `python -m unittest discover -v` |
| JavaScript / TypeScript / Node | `node:22-slim` | `node --test` |
| Ruby | `ruby:3.3-slim` | discovered `test/**/*_test.rb` / `test/**/test_*.rb` |

The result is classified fail-closed:

| Outcome | Meaning | Proposal state | Export |
|---|---|---|---|
| Baseline passes, changed passes | Patch did not break the suite | `verified` | Unlocked |
| Baseline passes, changed fails | Patch caused a regression | `regression_failed` | Locked |
| Baseline fails | Repository's own tests already fail | `verification_incomplete` (`baseline_failed`) | Locked permanently |
| No tests discovered | Nothing to regress against | `verification_incomplete` (`verified_no_tests`) | Manual sign-off only |
| No runner for the language | Cannot execute the suite | `verification_incomplete` (`unsupported_language`) | Manual sign-off only |
| Docker unavailable | Environment problem | `verification_unavailable` | Locked |

**Manual sign-off** is deliberately narrow:

```http
POST /api/v1/proposals/{id}/manual-verify
{ "acknowledge": true, "reason": "Repository ships no automated tests." }
```

It is accepted only when the proposal is `verification_incomplete` **and** the sandbox reported `verified_no_tests` or `unsupported_language`. It sets `verified_manual`, records the acknowledgement and reason in the audit log, and unlocks export. A `baseline_failed` proposal returns `409` and can never be unlocked this way.

### 5.7 Export and license compliance

Patch and archive exports require:

1. proposal state `verified` or `verified_manual`; and
2. an allowlisted license.

Allowlisted licenses:

```text
MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, CC0-1.0,
Unlicense, 0BSD, MPL-2.0, LGPL-3.0, GPL-3.0
```

Unknown, missing, or proprietary licenses are rejected with `403` so a human can review the legal terms first.

The audit report can be generated at any time (including for rejected proposals) because it is a record, not a distribution artifact. It contains the repository metadata, risk score, findings, proposal status, diff, validation output, regression data, and license attribution.

---

## 6. Security invariants

These are the rules the implementation is built around:

1. **No host execution of imported code.**
   - Host-side work is limited to reading, hashing, AST parsing, regex scanning, and chunking.
   - Anything that executes code runs in the hardened Docker sandbox.

2. **Immutable snapshots.**
   - A repository is pinned to a commit SHA.
   - Proposals read from the snapshot; validation copies it to temporary directories.
   - Rollback does not rewrite history.

3. **Human approval is required.**
   - No patch is merged, pushed, or exported without an explicit human decision.
   - Approval is bound to the patch hash.
   - Manual sign-off requires an explicit acknowledgement and is audit-logged.

4. **Fail closed.**
   - Missing Docker, missing tests, or an unsupported runner never count as "safe".
   - Only a real passing baseline plus a real passing changed run unlocks automated export.

5. **No secrets in source.**
   - `.env` is excluded from the shared archive.
   - `.env.example` documents the available variables without values.
   - The analyzer flags secrets found inside imported repositories.

6. **Per-user isolation.**
   - Every repository, analysis, proposal, and artifact query is scoped to the authenticated user.
   - JWT access tokens are short-lived; refresh tokens rotate and can be revoked.

---

## 7. Data model

The database has 13 tables:

| Table | Purpose |
|---|---|
| `users` | Accounts and password hashes |
| `sessions` | Refresh-token sessions |
| `repositories` | Imported repository metadata and risk score |
| `repository_snapshots` | Snapshot path, commit SHA, file count, size |
| `repository_files` | Indexed files, language, size, line count, content hash |
| `analysis_jobs` | Analysis status, progress, languages, dependencies |
| `findings` | Rule, severity, evidence, explanation, recommendation |
| `code_chunks` | Retrieval chunks and embeddings |
| `enhancement_proposals` | Target file, replacement, diff, hashes, state, regression data |
| `human_reviews` | Approve / reject / revise decisions and patch hashes |
| `validation_runs` | Syntax and Docker validation results and logs |
| `exported_artifacts` | Export records and checksums |
| `audit_logs` | Security-relevant actions such as manual sign-off |

Development uses SQLite by default (`backend/data/reporevive.db`). Docker Compose uses PostgreSQL with the `pgvector` extension.

---

## 8. API surface

All routes are under `/api/v1`.

### Authentication

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/login` | Obtain access and refresh tokens |
| `POST` | `/auth/refresh` | Rotate tokens |
| `POST` | `/auth/logout` | Revoke the refresh session |
| `GET` | `/auth/me` | Current user |

### Repositories and discovery

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/repositories` | List the user's repositories |
| `POST` | `/repositories` | Import a public GitHub repository |
| `GET` | `/repositories/{id}` | Repository details |
| `GET` | `/discovery` | Search GitHub for dormant repositories |
| `POST` | `/repositories/{id}/analyses` | Run static analysis |
| `GET` | `/repositories/{id}/analyses/latest` | Latest analysis and findings |

### Proposals and validation

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/proposals` | Generate or submit a proposal |
| `GET` | `/proposals/{id}` | Proposal details |
| `POST` | `/proposals/{id}/reviews` | Approve or reject with patch hash |
| `POST` | `/proposals/{id}/validate` | Syntax validation |
| `POST` | `/proposals/{id}/regression` | Docker baseline vs changed |
| `POST` | `/proposals/{id}/manual-verify` | Human sign-off when tests cannot run |
| `POST` | `/proposals/{id}/rollback` | Abandon the proposal |
| `GET` | `/proposals/{id}/export` | Download `.patch` |
| `GET` | `/proposals/{id}/archive` | Download revived `.zip` |
| `GET` | `/proposals/{id}/report?format=json\|html` | Audit report |

### Dashboard, settings, and jobs

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/dashboard` | Repository, finding, and approval statistics |
| `GET` | `/settings` | Effective provider configuration |
| `POST` | `/settings` | Update provider preferences |
| `POST` | `/repositories/{id}/jobs` | Queue an analysis job |
| `GET` | `/jobs/{id}` | Job status |
| `GET` | `/worker/health` | Background worker health |

Interactive OpenAPI documentation is available at `http://localhost:8000/docs` while the backend is running.

---

## 9. Frontend

The SPA uses hash routing:

| Route | View |
|---|---|
| `#landing` | Product overview and workflow explanation |
| `#auth` | Sign in / create account |
| `#dashboard` | Recovery metrics and imported repositories |
| `#discovery` | GitHub search and direct import |
| `#repository` | Risk summary, findings, languages, file explorer |
| `#enhancement` | Provider selection, instruction, diff review, approval |
| `#validation` | Syntax check, Docker regression, manual sign-off |
| `#export` | License notice, patch/archive/report downloads |
| `#settings` | Provider and sandbox configuration |

Design notes:

- archival restoration theme: graphite surfaces, brass accent, IBM Plex Sans/Mono;
- line icons only, no emoji;
- dark and light themes;
- design direction adapted from `unslop` by Damir Sokolovsky (@heydamir), CC BY 4.0, credited in the footer.

The frontend talks to the API through a small same-origin wrapper (`frontend/src/api.js`) and stores the access token in browser storage.

---

## 10. Running the project

### Docker Compose (recommended)

```bash
cp .env.example .env
# edit .env and set at least SECRET_KEY; provider keys are optional
docker compose up -d --build
```

Services:

| Service | Port | Purpose |
|---|---|---|
| `frontend` | `80`, `5173` | Nginx-served React build |
| `backend` | `8000` | FastAPI API |
| `worker` | — | Celery worker |
| `db` | `5432` | PostgreSQL + pgvector |
| `redis` | `6379` | Celery broker |

### Local development

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python run.py                    # http://127.0.0.1:8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev                      # http://127.0.0.1:5173
```

### Configuration

Settings are read from `backend/.env` and then the project-root `.env`.

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | SQLite in `backend/data` | Use `postgresql://...` in production |
| `SECRET_KEY` | development placeholder | **Change before deploying** |
| `GITHUB_TOKEN` | unset | Raises GitHub rate limits |
| `OPENAI_API_KEY` | unset | Optional |
| `GEMINI_API_KEY` | unset | Optional |
| `OLLAMA_URL` | `http://localhost:11434` | Optional |
| `EMBEDDING_MODEL` | `hash-384` | Compose uses `sentence-transformers/all-MiniLM-L6-v2` |
| `PYTHON_TEST_IMAGE` | `python:3.12-slim` | Local image; sandbox uses `--pull=never` |
| `NODE_TEST_IMAGE` | `node:22-slim` | Local image |
| `RUBY_TEST_IMAGE` | `ruby:3.3-slim` | Local image |

Docker regression requires a running Docker daemon and the relevant images to be available locally.

---

## 11. Testing and current status

- Backend: **56/56 tests passing** (`pytest` from `backend/`).
- Frontend: `npm run build` succeeds (≈43.75 kB CSS, ≈312 kB JS before gzip).
- End-to-end smoke test completed:
  - automated path: import → analysis → Gemini proposal → approval → syntax → Docker regression → `verified` → patch/archive/report;
  - manual path: no-test repository → `verified_no_tests` → human sign-off → `verified_manual` → exports marked `manual_human_signoff`;
  - lock path: failing baseline → manual sign-off and export both rejected with `409`.

The archive also contains the empirical benchmark runner (`backend/benchmark_runner.py`) and the documented 20-repository benchmark results in `docs/BENCHMARK_RESULTS.md`.

---

## 12. Limits and non-goals

- **Docker is required for regression.** Without a daemon, proposals stop at `verification_unavailable`; they are not silently marked safe.
- **Automated tests need a supported runner.** Only Python, Node/JavaScript/TypeScript, and Ruby have sandbox runners. Other languages can still be analyzed and patched, but require manual sign-off.
- **No push upstream.** RepoRevive exports files; it does not create branches, commits, or pull requests on GitHub.
- **One account, one workspace.** Data is isolated per user, but there is no team/organization model.
- **GitHub rate limits apply.** Unauthenticated requests are limited; set `GITHUB_TOKEN` for heavier use.
- **AI quality varies.** Generated patches must pass syntax and regression checks, and a human must approve them. The offline provider is a fallback, not a code generator.
- **License allowlist is not legal advice.** The allowlist covers common OSI-approved licenses; anything else is blocked for manual legal review.
- **Production hardening is the operator's job.** Change `SECRET_KEY`, use PostgreSQL, terminate TLS at the proxy, and keep provider keys out of source control.

---

## 13. Glossary

| Term | Meaning |
|---|---|
| **Snapshot** | Immutable copy of a repository at one commit SHA |
| **Finding** | A static-analysis result with severity, evidence, and recommendation |
| **Proposal** | A complete replacement for one file, plus its diff and patch hash |
| **Patch hash** | `sha256(commit_sha + path + replacement)` binding approval to code |
| **Baseline** | Test run on the unmodified snapshot |
| **Changed** | Test run on a copy with the proposal applied |
| **`verified`** | Baseline and changed both passed; automated export allowed |
| **`verified_manual`** | No tests could run; a human explicitly signed off |
| **`baseline_failed`** | The repository's own tests fail; export stays locked |
| **Fail closed** | Unknown or unavailable verification is treated as unsafe |

---

## 14. Where to look next

| Topic | Document |
|---|---|
| Architecture detail | `docs/ARCHITECTURE.md` |
| Database schema | `docs/SCHEMA.md` |
| API reference | `docs/API_DOCUMENTATION.md` |
| Security model | `docs/SECURITY.md` |
| Deployment | `docs/DEPLOYMENT.md` |
| Design decisions | `docs/DECISIONS.md` |
| Project status | `docs/STATUS.md` |
| Change history | `CHANGELOG.md` |
