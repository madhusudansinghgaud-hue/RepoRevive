# RepoRevive Architecture Documentation

## System Architecture Overview

RepoRevive is an AI-powered framework designed to discover abandoned or inactive software repositories, analyze their codebase across multiple programming languages, generate human-reviewed code enhancements, and validate those changes within isolated Docker sandboxes.

```mermaid
flowchart TD
    User([Developer / User]) <--> Frontend[React 19 + Vite SPA]
    Frontend <-->|REST API + JWT Bearer| Backend[FastAPI Backend Application]

    subgraph Backend Engine
        Auth[JWT & Session Manager]
        GH[GitHub Discovery & Snapshot Engine]
        Analyzer[Multi-Language Analysis Registry]
        RAG[Hybrid RAG & Chunking Engine]
        Validation[Isolated Docker Sandbox Runner]
        Export[Export & License Compliance]
    end

    Backend --> Auth
    Backend --> GH
    Backend --> Analyzer
    Backend --> RAG
    Backend --> Validation
    Backend --> Export

    GH -->|REST API| GitHub[GitHub API / Codeload]
    RAG -->|Vectors & Chunks| DB[(PostgreSQL + pgvector / SQLite)]
    RAG -->|LLM Inference| AIProviders[OpenAI / Gemini / Ollama / Offline Fallback]
    Validation -->|Disposable Sandbox| Docker[Docker Engine --network=none]
    Backend -->|Background Tasks| Redis[(Redis Broker)]
    Redis --> Worker[Celery Worker Service]
    Worker --> Analyzer
    Worker --> RAG
```

---

## Core Subsystems

### 1. Ingestion & Discovery Engine (`app/services/github.py`)
- Discovers dormant repositories via GitHub Search API with pagination and rate-limit handling.
- Calculates multi-indicator maintenance risk scores (0-100) using:
  - Commit/push recency
  - Archived repository status
  - Open issues backlog and resolution ratio
  - License clarity and OSI compliance
  - Stargazer and community adoption dormancy
- Downloads immutable repository snapshots at exact commit SHAs with Zip-Slip, decompressed size limit, and symlink protection.

### 2. Multi-Language Static Analysis Engine (`app/analyzers/`)
- **Python Analyzer**: Compiler-grade AST parsing detecting syntax errors, bare exceptions, pass-only stubs, unused imports, dead code after return/raise, mutable default arguments, high cyclomatic complexity, insecure `eval()`/`exec()`, and `subprocess(shell=True)`.
- **JavaScript & TypeScript Analyzer**: Detects legacy `var`, `debugger` statements, `console.log`, `eval()`, prototype pollution, `innerHTML` XSS, loose equality, and TypeScript `: any`.
- **Systems & Multi-Language Heuristics**: Analyzers for Java, C, C++, Go, Rust, PHP, and Ruby.
- **Dependency Health**: Audits `requirements.txt`, `package.json`, `go.mod`, `Cargo.toml` for unpinned versions, wildcards, and known deprecated libraries.
- **Config & Secrets**: Detects committed API keys, private keys, AWS tokens, and malformed JSON.

### 3. Hybrid RAG & AI Pipeline (`app/ai/`)
- **Code Chunking**: AST function-level and class-level chunking for Python; sliding windows for other languages.
- **Embeddings**: Dual-mode support:
  - Dense semantic vectors: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions).
  - Deterministic offline fallback: `hash-384-offline-nonsemantic` (384 dimensions).
- **Hybrid Retrieval**: Combines cosine vector similarity and token keyword matching using Reciprocal Rank Fusion (RRF).
- **Prompt Injection Defense**: Strict system prompt framing treating all repository content as untrusted input data.
- **Provider Abstraction**: Pluggable interface supporting OpenAI, Gemini, Ollama, and offline manual modes.

### 4. Human-in-the-Loop Enhancement Workflow (`app/routers/proposals.py`)
- User remains in full control of all codebase modifications.
- Exact patch-hash approval verification: `sha256([commit_sha, path, replacement])`.
- Unified diff generation with side-by-side split view.
- Explicit approval, rejection, and revision cycles. Any edit invalidates previous approvals.
- Instant rollback preserving immutable baseline snapshots.

### 5. Disposable Docker Validation (`app/services/validation.py`)
- Hardened sandbox execution:
  - Non-root execution (`--user=65534:65534`)
  - Read-only root filesystem and read-only source volume (`-v root:/work:ro`)
  - Network access disabled (`--network=none`)
  - Capabilities dropped (`--cap-drop=ALL`, `--security-opt=no-new-privileges`)
  - Memory limit (256MB) and CPU limit (0.5 cores)
  - Process limits (`--pids-limit=64`)
  - Execution timeout (60 seconds)
- Side-by-side comparison between baseline and modified test runs.

### 6. Export & License Compliance (`app/services/export.py`)
- Blocks distribution if repository license is unreviewed or proprietary.
- Generates Git-compatible `.patch` files, revived `.zip` archives, and JSON/HTML audit reports with author attribution.
