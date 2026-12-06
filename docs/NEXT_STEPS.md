# RepoRevive — Next Steps & Roadmap

## Immediate Operational Steps
1. **Docker Container Deployment**:
   Execute `docker compose up -d --build` to run the full containerized stack locally or on staging.
2. **Configure API Keys (Optional)**:
   Set `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env` if cloud-based LLM enhancement is desired. The framework runs 100% offline out-of-the-box using the deterministic manual enhancement engine.
3. **Download Docker Test Images**:
   Run `docker pull python:3.12-slim` and `docker pull node:22-slim` to enable containerized regression testing.

---

## Future Feature Roadmap (v1.1+)
1. **Tree-sitter WASM Integration**:
   Expand compiler-grade AST parsing for C++, Rust, and Go using Tree-sitter bindings.
2. **Automated Dependency Vulnerability Scanning**:
   Integrate local OSV (Open Source Vulnerabilities) database lookups for CVE checking without sending package lists to external services.
3. **Multi-File Batch Proposals**:
   Support atomic cross-file refactoring (e.g., renaming a module across both its declaration and imports).
4. **GitLab and Bitbucket Discovery Adapters**:
   Extend discovery engine beyond GitHub to support self-hosted GitLab and Bitbucket instances.
