# RepoRevive API Documentation

**Base URL**: `/api/v1`  
**Authentication**: Bearer Token (`Authorization: Bearer <JWT_ACCESS_TOKEN>`)

---

## 1. Authentication Endpoints (`/auth`)

### `POST /auth/register`
Creates a new developer account.
- **Request Body**:
  ```json
  {
    "email": "developer@example.com",
    "password": "secure-password-12-chars-min"
  }
  ```
- **Response `201 Created`**:
  ```json
  {
    "id": "uuid-string",
    "email": "developer@example.com",
    "is_active": true,
    "created_at": "2026-11-28T12:00:00Z"
  }
  ```

### `POST /auth/login`
Authenticates user and returns JWT access and refresh token pair.
- **Request Body**:
  ```json
  {
    "email": "developer@example.com",
    "password": "secure-password-12-chars-min"
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "random_secure_refresh_token_...",
    "token_type": "bearer",
    "expires_in": 7200
  }
  ```

### `POST /auth/refresh`
Rotates refresh token and generates fresh access token.
- **Request Body**:
  ```json
  {
    "refresh_token": "current_refresh_token"
  }
  ```
- **Response `200 OK`**: Returns new `TokenResponse`.

### `POST /auth/logout`
Revokes active user refresh sessions. Requires Bearer Token.

### `GET /auth/me`
Retrieves authenticated user profile. Requires Bearer Token.

---

## 2. Repository & Discovery Endpoints (`/repositories`, `/discovery`)

### `GET /discovery`
Searches GitHub for repositories matching maintenance criteria.
- **Query Parameters**:
  - `q` (string): Search query string (default `stars:>5`).
  - `language` (string): Language filter (e.g. `Python`, `JavaScript`).
  - `sort` (string): `updated`, `stars`, `forks` (default `updated`).
  - `order` (string): `asc` (oldest/dormant first), `desc`.
  - `page` (int): Page number (default `1`).
  - `per_page` (int): Items per page (default `20`).
- **Response `200 OK`**: Array of `RepositoryDiscoveryItem` with `risk` scoring.

### `POST /repositories`
Imports a public GitHub repository at its exact default branch commit SHA.
- **Request Body**:
  ```json
  {
    "url": "https://github.com/owner/repository"
  }
  ```
- **Response `201 Created`**: Returns `RepositoryResponse` object.

### `GET /repositories`
Lists all repositories imported by the authenticated user.

### `GET /repositories/{id}`
Retrieves details for a specific repository.

---

## 3. Analysis Endpoints (`/repositories/{id}/analyses`)

### `POST /repositories/{id}/analyses`
Executes synchronous multi-language static analysis and RAG embedding indexing.
- **Response `200 OK`**: Returns `AnalysisResponse` containing:
  - `paths`: List of all discovered file paths.
  - `languages`: Language breakdown dictionary.
  - `coverage`: Analyzers applied.
  - `findings`: Array of `FindingSchema` objects with path, line, severity, evidence, explanation, recommendation.

### `GET /repositories/{id}/analyses/latest`
Retrieves the most recent analysis report for a repository.

---

## 4. Enhancement & Proposal Endpoints (`/proposals`)

### `POST /proposals`
Generates a code improvement proposal using hybrid RAG context or manual replacement.
- **Request Body**:
  ```json
  {
    "repository_id": "repo-uuid",
    "path": "src/utils.py",
    "instruction": "Fix bare except clauses and add type annotations",
    "ai_provider": "openai",
    "replacement": null
  }
  ```
- **Response `201 Created`**: Returns `ProposalResponse` with `diff` and `patch_hash`.

### `GET /proposals/{id}`
Retrieves proposal details and status.

### `POST /proposals/{id}/reviews`
Submits a human approval or rejection decision.
- **Request Body**:
  ```json
  {
    "approve": true,
    "patch_hash": "exact_sha256_hash_of_patch",
    "feedback": "LGTM, verified type annotations."
  }
  ```
- **Response `200 OK`**: Updates proposal status to `approved` or `rejected`.

### `POST /proposals/{id}/validate`
Runs AST and compiler syntax validation on approved proposals.
- **Response `200 OK`**: Status updated to `syntax_checked`.

### `POST /proposals/{id}/regression`
Runs isolated Docker regression suite comparing before and after tests.
- **Response `200 OK`**: Updates status to `verified` if tests pass.

### `POST /proposals/{id}/rollback`
Rolls back proposal status to `rolled_back`.

---

## 5. Export & Reporting Endpoints (`/proposals/{id}/...`)

### `GET /proposals/{id}/export`
Downloads standard Git-compatible unified `.patch` file. Blocked if license is non-permissive or status is unverified.

### `GET /proposals/{id}/archive`
Downloads the revived repository as a `.zip` archive containing modified source files and audit logs.

### `GET /proposals/{id}/report?format=json|html`
Downloads either the machine-readable JSON audit report or the standalone HTML executive report.

---

## 6. Dashboard, Jobs & Settings

### `GET /dashboard`
Aggregates user-specific metrics: total repositories, total detected findings, approved enhancements, and average risk score.

### `POST /repositories/{id}/jobs`
Dispatches long-running analysis to background Celery queue. Returns `202 Accepted`.

### `GET /jobs/{id}`
Returns background job status (`queued`, `running`, `completed`, `failed`).

### `GET /worker/health`
Worker connectivity and Redis broker health check.

### `GET /settings` and `POST /settings`
Reads and updates runtime AI provider keys, Ollama URL, and embedding models.
