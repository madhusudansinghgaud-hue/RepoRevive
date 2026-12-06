# RepoRevive Database Schema Documentation

## Relational Schema Architecture

RepoRevive uses a normalized relational schema managed with **SQLAlchemy 2.0** and versioned migrations via **Alembic**. Persistent vectors are stored in PostgreSQL with the `pgvector` extension (with SQLite JSON text storage fallback for single-node development).

```mermaid
erDiagram
    users ||--o{ sessions : "has"
    users ||--o{ repositories : "owns"
    users ||--o{ analysis_jobs : "triggers"
    users ||--o{ enhancement_proposals : "creates"
    users ||--o{ audit_logs : "records"

    repositories ||--o{ repository_snapshots : "captures"
    repositories ||--o{ repository_files : "contains"
    repositories ||--o{ analysis_jobs : "undergoes"
    repositories ||--o{ code_chunks : "chunked_into"
    repositories ||--o{ enhancement_proposals : "targeted_by"
    repositories ||--o{ exported_artifacts : "yields"

    analysis_jobs ||--o{ findings : "detects"
    repository_files ||--o{ findings : "located_in"

    enhancement_proposals ||--o{ human_reviews : "reviewed_by"
    enhancement_proposals ||--o{ validation_runs : "tested_in"
    enhancement_proposals ||--o{ exported_artifacts : "exported_as"
```

---

## Table Definitions

### 1. `users`
Stores user credentials and authentication states.
- `id` (VARCHAR 36, PK): Unique UUID.
- `email` (VARCHAR 255, UNIQUE, NOT NULL): User email address.
- `password_hash` (VARCHAR 255, NOT NULL): Bcrypt password hash.
- `is_active` (BOOLEAN, NOT NULL): User account active status.
- `created_at` (TIMESTAMP WITH TIME ZONE): Account creation timestamp.
- `updated_at` (TIMESTAMP WITH TIME ZONE): Account update timestamp.

### 2. `sessions`
Tracks active user sessions and refresh token rotation.
- `id` (VARCHAR 36, PK): Session UUID.
- `user_id` (VARCHAR 36, FK users.id, CASCADE): Owning user ID.
- `refresh_token_hash` (VARCHAR 64, UNIQUE, NOT NULL): SHA-256 hash of refresh token.
- `is_revoked` (BOOLEAN, NOT NULL): Token revocation status.
- `expires_at` (TIMESTAMP WITH TIME ZONE): Token expiration timestamp.
- `created_at` (TIMESTAMP WITH TIME ZONE): Session creation timestamp.

### 3. `repositories`
Tracks imported GitHub repositories and maintenance risk evaluations.
- `id` (VARCHAR 36, PK): Unique UUID.
- `owner_id` (VARCHAR 36, FK users.id, CASCADE): Owning user ID (data isolation).
- `name` (VARCHAR 255, NOT NULL): Full repository name (`owner/repo`).
- `url` (VARCHAR 512, NOT NULL): Public GitHub URL.
- `default_branch` (VARCHAR 100, NOT NULL): Default Git branch (e.g. `main`).
- `sha` (VARCHAR 64, NOT NULL): Exact commit SHA imported.
- `license` (VARCHAR 100): SPDX license identifier (e.g. `MIT`).
- `is_archived` (BOOLEAN, NOT NULL): GitHub archive flag.
- `pushed_at` (TIMESTAMP WITH TIME ZONE): Timestamp of latest commit push.
- `primary_language` (VARCHAR 100): Primary detected language.
- `stars_count` (INTEGER): Number of GitHub stargazers.
- `forks_count` (INTEGER): Number of forks.
- `open_issues_count` (INTEGER): Open issue backlog.
- `risk_score` (INTEGER, NOT NULL): Composite maintenance risk (0-100).
- `risk_details` (JSON): Multi-factor score breakdown and evidence.
- `meta_info` (JSON): Raw GitHub metadata payload.
- `created_at`, `updated_at`: Timestamps.

### 4. `repository_snapshots`
Immutable snapshots of downloaded repository code.
- `id` (VARCHAR 36, PK): Snapshot UUID.
- `repository_id` (VARCHAR 36, FK repositories.id, CASCADE): Repository ID.
- `commit_sha` (VARCHAR 64, NOT NULL): Exact commit SHA.
- `storage_path` (VARCHAR 512, NOT NULL): Local disk directory of snapshot.
- `total_files` (INTEGER): Total files extracted.
- `total_size_bytes` (INTEGER): Total decompressed size.
- `created_at`: Timestamp.

### 5. `repository_files`
Metadata for individual files in the repository.
- `id` (VARCHAR 36, PK): File UUID.
- `repository_id` (VARCHAR 36, FK repositories.id, CASCADE): Repository ID.
- `path` (VARCHAR 512, NOT NULL): Relative file path.
- `language` (VARCHAR 50): File programming language.
- `size_bytes` (INTEGER): File size.
- `line_count` (INTEGER): Number of lines.
- `content_hash` (VARCHAR 64): SHA-256 of file content.
- `created_at`: Timestamp.

### 6. `analysis_jobs`
Static analysis runs and progress tracking.
- `id` (VARCHAR 36, PK): Analysis Job UUID.
- `repository_id` (VARCHAR 36, FK repositories.id, CASCADE): Target repo ID.
- `user_id` (VARCHAR 36, FK users.id, CASCADE): User ID.
- `status` (VARCHAR 50): Status (`queued`, `running`, `completed`, `failed`).
- `progress` (INTEGER): Percentage completion (0-100).
- `coverage` (TEXT): Description of analyzer coverage.
- `paths` (JSON): List of scanned file paths.
- `languages` (JSON): Language distribution counts.
- `dependencies` (JSON): Dependency audit data.
- `error_message` (TEXT): Failure error message if applicable.
- `created_at`, `completed_at`: Timestamps.

### 7. `findings`
Individual code defects and architectural issues detected by analyzers.
- `id` (VARCHAR 36, PK): Finding UUID.
- `analysis_job_id` (VARCHAR 36, FK analysis_jobs.id, CASCADE): Job ID.
- `file_id` (VARCHAR 36, FK repository_files.id, SET NULL): File reference.
- `path` (VARCHAR 512): Relative file path.
- `line` (INTEGER): Starting line number.
- `end_line` (INTEGER): Ending line number.
- `rule` (VARCHAR 100, NOT NULL): Finding rule identifier (e.g. `bare-except`).
- `severity` (VARCHAR 20, NOT NULL): `critical`, `high`, `medium`, `low`, `info`.
- `evidence` (TEXT, NOT NULL): Actual line code or snippet.
- `explanation` (TEXT): Detailed defect explanation.
- `recommendation` (TEXT): Suggested remediation action.
- `analyzer_name` (VARCHAR 50): Analyzer that identified finding.
- `is_heuristic` (BOOLEAN): Distinction between compiler AST vs heuristic match.
- `created_at`: Timestamp.

### 8. `code_chunks`
Vectorized code chunks for semantic and keyword hybrid RAG retrieval.
- `id` (VARCHAR 36, PK): Chunk UUID.
- `repository_id` (VARCHAR 36, FK repositories.id, CASCADE): Repository ID.
- `path` (VARCHAR 512, NOT NULL): File path.
- `line` (INTEGER): Starting line number.
- `end_line` (INTEGER): Ending line number.
- `chunk_type` (VARCHAR 50): `function`, `class`, or `block`.
- `chunk_name` (VARCHAR 255): Symbol name (e.g. function name).
- `content` (TEXT, NOT NULL): Raw chunk code content.
- `model` (VARCHAR 100, NOT NULL): Embedding model used.
- `embedding_json` (TEXT): Serialized vector array (for SQLite).
- In PostgreSQL: Vector column `vector(384)` indexed with HNSW or IVFFlat.
- `created_at`: Timestamp.

### 9. `enhancement_proposals`
Human-reviewed proposed code modernizations.
- `id` (VARCHAR 36, PK): Proposal UUID.
- `repository_id` (VARCHAR 36, FK repositories.id, CASCADE): Repository ID.
- `user_id` (VARCHAR 36, FK users.id, CASCADE): Owning user ID.
- `path` (VARCHAR 512, NOT NULL): Target file path.
- `instruction` (TEXT, NOT NULL): User improvement task prompt.
- `old_content` (TEXT, NOT NULL): Original code content before change.
- `replacement` (TEXT, NOT NULL): Proposed updated code content.
- `diff` (TEXT, NOT NULL): Unified Git diff.
- `old_hash` (VARCHAR 64, NOT NULL): SHA-256 of old content.
- `patch_hash` (VARCHAR 64, NOT NULL): SHA-256 of `[commit_sha, path, replacement]`.
- `status` (VARCHAR 50): `pending_review`, `approved`, `rejected`, `syntax_checked`, `verified`, `regression_failed`, `rolled_back`.
- `ai_provider` (VARCHAR 50): AI provider used (`openai`, `gemini`, `ollama`, `manual`).
- `validation_output` (TEXT): Output from compiler syntax check.
- `regression_data` (JSON): Baseline vs changed Docker regression results.
- `created_at`, `updated_at`: Timestamps.

### 10. `human_reviews`
Audit log of individual human review decisions.
- `id` (VARCHAR 36, PK): Review UUID.
- `proposal_id` (VARCHAR 36, FK enhancement_proposals.id, CASCADE): Proposal ID.
- `reviewer_id` (VARCHAR 36, FK users.id, CASCADE): Reviewer user ID.
- `action` (VARCHAR 20, NOT NULL): `approve`, `reject`, `revise`.
- `patch_hash` (VARCHAR 64, NOT NULL): Exact hash confirmed by reviewer.
- `feedback` (TEXT): Reviewer comment or feedback.
- `created_at`: Timestamp.

### 11. `validation_runs`
Log of isolated sandbox and syntax verification runs.
- `id` (VARCHAR 36, PK): Run UUID.
- `proposal_id` (VARCHAR 36, FK enhancement_proposals.id, CASCADE): Proposal ID.
- `validation_type` (VARCHAR 50): `syntax`, `docker_regression`, `security_scan`.
- `status` (VARCHAR 20): `passed`, `failed`, `skipped`, `unavailable`.
- `exit_code` (INTEGER): Process exit code.
- `logs` (TEXT): Execution stdout/stderr.
- `executed_environment` (VARCHAR 100): E.g. `isolated_container`.
- `duration_seconds` (FLOAT): Duration of execution.
- `created_at`: Timestamp.

### 12. `exported_artifacts`
Tracks exported patches, zip archives, and reports.
- `id` (VARCHAR 36, PK): Artifact UUID.
- `repository_id` (VARCHAR 36, FK repositories.id, CASCADE): Repository ID.
- `proposal_id` (VARCHAR 36, FK enhancement_proposals.id, SET NULL): Associated proposal.
- `artifact_type` (VARCHAR 50): `zip`, `patch`, `json_report`, `html_report`.
- `filename` (VARCHAR 255): File name.
- `storage_path` (VARCHAR 512): Path on disk or object store.
- `size_bytes` (INTEGER): Artifact size.
- `sha256_checksum` (VARCHAR 64): Cryptographic checksum.
- `created_at`: Timestamp.

### 13. `audit_logs`
System-wide security and user action audit trail.
- `id` (VARCHAR 36, PK): Log UUID.
- `user_id` (VARCHAR 36, FK users.id, SET NULL): User triggering action.
- `action` (VARCHAR 100): Action identifier (e.g. `imported_repository`).
- `resource_type` (VARCHAR 50): Type of resource impacted.
- `resource_id` (VARCHAR 36): Resource ID.
- `details` (JSON): Metadata payload.
- `ip_address` (VARCHAR 45): Client IP address.
- `created_at`: Timestamp.
