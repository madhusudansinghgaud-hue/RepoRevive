# RepoRevive v1.0 — Implementation Plan

> Generated from v0.3 codebase audit on 2026-11-28

## Existing State (v0.3)

### What Works
- Account registration/login with scrypt hashing and expiring sessions
- Owner-scoped records (user isolation)
- Repository import via GitHub URL with snapshot archiving
- Basic Python AST analysis (bare-except, stub functions, syntax errors)
- Generic TODO/FIXME marker detection across all languages
- Heuristic regex-based language adapters (JS, TS, Java, Go, Rust, C, C++)
- Hashed lexical retrieval (256-dim vectors) with optional sentence-transformers
- Persistent vector storage (SQLite fallback + pgvector)
- Proposal → Review → Validate → Regression → Export workflow
- Docker regression testing (Python unittest, Node --test)
- Celery background analysis job endpoint
- 6 passing unit tests (SQLite, retrieval, account isolation)

### What's Missing / Incomplete
1. **Database**: Flat JSON-in-TEXT-column storage; no normalized schema, no Alembic migrations
2. **Auth**: No JWT tokens, no refresh rotation, no rate limiting, no session revocation API
3. **Discovery**: Basic single-query GitHub search; no pagination, no advanced filters, no metadata extraction
4. **Analysis**: Python-only AST; other languages are regex heuristics only. No complexity, dead code, unused imports, security vuln detection
5. **AI Pipeline**: OpenAI-only, no Gemini/Ollama; no structured prompt injection protection; no provider abstraction
6. **RAG**: Hash vectors as default; no genuine embedding evaluation; no hybrid retrieval
7. **Frontend**: Single-file monolith; no routing, no dashboard, no settings, no progress indicators, no diff viewer
8. **Docker/Deployment**: Backend Dockerfile only; no frontend Dockerfile; docker-compose only has db+redis
9. **Testing**: 6 basic tests; no API integration, no auth, no Celery, no frontend tests
10. **Docs**: Minimal; no API docs, architecture, schema, security, deployment docs

## Implementation Phases

### Phase 1: Backend Foundation (Priority: Critical)
- [ ] Restructure backend into proper Python package with modules
- [ ] Implement SQLAlchemy ORM models for all 13+ tables
- [ ] Set up Alembic migration infrastructure
- [ ] Create initial migration with full normalized schema
- [ ] Implement JWT auth with access/refresh tokens
- [ ] Add rate limiting middleware
- [ ] Create proper Pydantic request/response schemas
- [ ] Restructure FastAPI routes into routers

### Phase 2: Repository Discovery Engine
- [ ] GitHub search with pagination and advanced filters
- [ ] Repository metadata extraction (commits, issues, PRs, deps)
- [ ] Multi-indicator maintenance-risk scoring with evidence
- [ ] License identification and classification
- [ ] Rate-limit handling with retry logic
- [ ] Direct URL submission with validation

### Phase 3: Multi-Language Analysis Engine
- [ ] Create modular analyzer adapter architecture
- [ ] Deep Python analyzer (AST-based: complexity, dead code, unused imports, security)
- [ ] Deep JS/TS analyzer (via AST parsing or eslint integration)
- [ ] Java, Go, Rust, C/C++ analyzers (compiler/linter where available)
- [ ] PHP, Ruby generic analyzers
- [ ] Dependency analysis (requirements.txt, package.json, go.mod, Cargo.toml, etc.)
- [ ] Code complexity metrics (cyclomatic, cognitive)
- [ ] Security vulnerability detection patterns
- [ ] Structured findings with file, line, severity, evidence, recommendation

### Phase 4: AI & RAG Pipeline
- [ ] Configurable LLM provider abstraction (OpenAI, Gemini, Ollama)
- [ ] Pretrained embedding model integration (sentence-transformers default)
- [ ] Function/class-level code chunking
- [ ] Hybrid retrieval (semantic + keyword)
- [ ] Prompt injection protection for untrusted code
- [ ] Structured patch generation
- [ ] Deterministic mode without LLM key
- [ ] Embedding model versioning and dimension tracking

### Phase 5: Background Processing (Redis/Celery)
- [ ] Task queue for all long-running operations
- [ ] Progress tracking API
- [ ] Job status, retry, timeout, cancellation
- [ ] Worker health check endpoint
- [ ] Idempotency for expensive operations
- [ ] Frontend polling for progress updates

### Phase 6: Code Enhancement Workflow
- [ ] Side-by-side diff viewer component
- [ ] Individual change approve/reject/revise
- [ ] Batch approval support
- [ ] Patch applicability verification
- [ ] Exact patch-hash approval (exists, needs hardening)
- [ ] Change history tracking
- [ ] Rollback with audit trail
- [ ] Patch invalidation on revision

### Phase 7: Docker Validation
- [ ] Baseline + post-enhancement testing
- [ ] Syntax validation for all supported languages
- [ ] Dependency validation
- [ ] Linting in containers
- [ ] Security scanning
- [ ] Before/after comparison dashboard
- [ ] Non-root, resource-limited containers (exists, needs expansion)
- [ ] Block export on failed required checks

### Phase 8: Frontend Rebuild
- [ ] React Router with proper page navigation
- [ ] Landing page with features and how-it-works
- [ ] Login/Registration pages
- [ ] User dashboard with real statistics
- [ ] Repository discovery page with filters
- [ ] Repository analysis page with file explorer
- [ ] AI enhancement page with diff viewer
- [ ] Validation dashboard
- [ ] Export/reporting page
- [ ] Settings page (AI provider, GitHub, theme)
- [ ] Loading states, empty states, error handling
- [ ] Responsive design

### Phase 9: Reporting & Export
- [ ] Comprehensive JSON report generation
- [ ] HTML report generation
- [ ] Enhanced repository ZIP export
- [ ] Git patch export
- [ ] License compliance checks
- [ ] Attribution information

### Phase 10: Testing & Benchmarks
- [ ] Expand backend unit tests (target: 50+)
- [ ] API integration tests
- [ ] Auth/authorization tests
- [ ] Database integration tests
- [ ] RAG retrieval tests
- [ ] Celery worker tests
- [ ] Frontend component tests
- [ ] Benchmark dataset (20+ repos)
- [ ] Measurement: precision, recall, patch applicability
- [ ] Generate TEST_REPORT.md and BENCHMARK_RESULTS.md

### Phase 11: Deployment & DevOps
- [ ] Frontend Dockerfile
- [ ] Full docker-compose (backend, frontend, db, redis, worker)
- [ ] Health checks for all services
- [ ] Environment configuration
- [ ] GitHub Actions CI/CD (fix existing broken command)
- [ ] Deployment documentation
- [ ] .env.example

### Phase 12: Documentation
- [ ] Update all docs/ files
- [ ] API documentation
- [ ] Architecture diagram
- [ ] Security documentation
- [ ] Deployment guide
- [ ] Schema documentation
- [ ] Final README update

## File Structure (Target)

```
RepoRevive/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app factory
│   │   ├── config.py            # Settings/env management
│   │   ├── database.py          # SQLAlchemy engine/session
│   │   ├── models/              # SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── routers/             # API route modules
│   │   ├── services/            # Business logic
│   │   ├── analyzers/           # Language analyzers
│   │   ├── ai/                  # LLM provider abstraction
│   │   ├── tasks/               # Celery tasks
│   │   └── utils/               # Helpers
│   ├── alembic/                 # Database migrations
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── utils/
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
├── docs/
└── .github/workflows/
```

## Constraints
- Preserve existing working functionality
- No paid services without permission
- macOS Apple Silicon M1 compatible
- Human-assisted enhancement (never auto-modify original repos)
- Repository content treated as untrusted input
- No secrets in code or logs
