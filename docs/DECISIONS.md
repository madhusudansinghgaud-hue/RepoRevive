# Architectural Decisions Log (ADR)

## Decision 1: Normalized Relational Architecture over Flat JSON Columns
- **Status**: Implemented in v1.0 (supersedes v0.3 flat storage).
- **Context**: v0.3 stored records as serialized JSON strings inside generic text columns (`body TEXT`).
- **Decision**: Adopted SQLAlchemy 2.0 with a fully normalized 13-table schema (`users`, `sessions`, `repositories`, `repository_snapshots`, `repository_files`, `analysis_jobs`, `findings`, `code_chunks`, `enhancement_proposals`, `human_reviews`, `validation_runs`, `exported_artifacts`, `audit_logs`).
- **Consequences**: Enables strict relational constraints, indexed foreign keys, cascade deletions, and clean SQL query optimizations.

## Decision 2: Hybrid RAG (Semantic Vectors + Lexical Keywords) with Reciprocal Rank Fusion
- **Status**: Implemented in v1.0.
- **Context**: Relying solely on lexical hash vectors failed on semantic code search, while dense embeddings alone occasionally missed exact function identifiers.
- **Decision**: Implemented dual-mode embeddings (`sentence-transformers/all-MiniLM-L6-v2` dense semantic vectors + `hash-384-offline-nonsemantic` fallback) coupled with keyword token overlap and Reciprocal Rank Fusion (RRF).
- **Consequences**: High retrieval recall (100% on benchmark), surgical code context retrieval, and zero cloud API dependencies required for local execution.

## Decision 3: Human-Assisted Exact Patch-Hash Approval
- **Status**: Implemented in v1.0.
- **Context**: Autonomous AI modifications on legacy software often introduce regressions or hallucinations.
- **Decision**: All repository modifications require human approval verified against `sha256([commit_sha, path, replacement])`. Any code change invalidates previous review status. Original snapshots remain immutable.
- **Consequences**: Eliminates uncontrolled repository modification; provides guaranteed developer agency.

## Decision 4: Disposable Non-Root Docker Sandboxes for Test Execution
- **Status**: Implemented in v1.0.
- **Context**: Untrusted code imported from third parties must never run on the developer's host machine.
- **Decision**: Testing is confined to ephemeral Docker containers configured with `--network=none`, `--read-only`, `--user=65534:65534`, and strict memory/CPU/PID limits.
- **Consequences**: Host system protection against malicious code execution, infinite loops, and socket escape.

## Decision 5: Modular Analyzer Adapter Pattern
- **Status**: Implemented in v1.0.
- **Context**: Monolithic analyzer functions prevented clean extension to additional languages.
- **Decision**: Implemented `BaseAnalyzer` registry mapping file extensions to specialized analyzers (`PythonASTAnalyzer`, `JavaScriptAnalyzer`, `MultiLanguageHeuristicAnalyzer`, `DependencyAnalyzer`, `ConfigAndSecretsAnalyzer`).
- **Consequences**: Adding support for new programming languages requires implementing only a single subclass of `BaseAnalyzer`.
