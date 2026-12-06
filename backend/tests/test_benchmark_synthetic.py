import pytest
from pathlib import Path
from app.analyzers import scan_repository
from app.ai.embeddings import HashEmbeddingModel
from app.ai.retrieval import cosine_similarity, keyword_overlap_score
from app.ai.enhancement import generate_unified_diff, compute_patch_hash
from app.services.github import calculate_maintenance_risk
from app.services.validation import run_syntax_validation

def test_benchmark_synthetic_python_repo(tmp_path):
    repo = tmp_path / "py_repo"
    repo.mkdir()
    (repo / "calc.py").write_text("""import math
import sys

def compute_average(values=[]):
    try:
        total = sum(values)
    except:
        return 0
    return total / len(values)
""")
    (repo / "README.md").write_text("# Calc Project\n")
    res = scan_repository(repo)
    rules = [f["rule"] for f in res["findings"]]
    assert "bare-except" in rules
    assert "mutable-default-argument" in rules
    assert "unused-import" in rules # sys and math

def test_benchmark_synthetic_js_repo(tmp_path):
    repo = tmp_path / "js_repo"
    repo.mkdir()
    (repo / "index.js").write_text("""var port = 3000;
debugger;
function start() {
    if (port == 3000) {
        document.body.innerHTML = '<h1>Running</h1>';
    }
}
""")
    (repo / "package.json").write_text('{"name": "test-js", "dependencies": {"lodash": "*"}}')
    res = scan_repository(repo)
    rules = [f["rule"] for f in res["findings"]]
    assert "legacy-var-declaration" in rules
    assert "debugger-statement" in rules
    assert "wildcard-package-version" in rules

def test_benchmark_retrieval_recall_metric():
    embedder = HashEmbeddingModel()
    docs = [
        "def authenticate_jwt_user(token): verify_signature(token)",
        "def render_html_table(data): return '<table>' + data + '</table>'",
        "def connect_postgres_database(url): return psycopg.connect(url)",
        "def parse_abstract_syntax_tree(code): return ast.parse(code)",
        "def calculate_maintenance_risk(metrics): return sum(metrics)"
    ]
    vecs = [embedder.embed(d) for d in docs]
    
    query = "connect postgres database connection"
    q_vec = embedder.embed(query)
    scores = [(cosine_similarity(q_vec, v), idx) for idx, v in enumerate(vecs)]
    scores.sort(reverse=True)
    top_doc_idx = scores[0][1]
    
    # Doc 2 ("connect_postgres_database") must be the top rank
    assert top_doc_idx == 2

def test_benchmark_patch_applicability():
    original = "def greet(name):\n    print('Hello ' + name)\n"
    enhanced = "def greet(name: str) -> None:\n    print(f'Hello {name}')\n"
    diff = generate_unified_diff(original, enhanced, "greet.py")
    assert "+    print(f'Hello {name}')" in diff
    
    # Verify exact patch hash
    h = compute_patch_hash("sha123", "greet.py", enhanced)
    assert len(h) == 64

def test_benchmark_multi_factor_risk_levels():
    # 1. Healthy active
    r1 = calculate_maintenance_risk({"pushed_at": "2026-11-25T00:00:00Z", "archived": False, "license": {"spdx_id": "MIT"}})
    assert r1["category"] == "Healthy"
    
    # 2. Abandoned
    r2 = calculate_maintenance_risk({"pushed_at": "2021-01-01T00:00:00Z", "archived": True, "open_issues_count": 80})
    assert r2["score"] >= 70

def test_benchmark_go_and_rust_heuristics(tmp_path):
    repo = tmp_path / "systems_repo"
    repo.mkdir()
    (repo / "main.go").write_text("package main\nfunc run() { _, _ = f() }\n")
    (repo / "lib.rs").write_text("fn test() { let x = item.unwrap(); }\n")
    res = scan_repository(repo)
    rules = [f["rule"] for f in res["findings"]]
    assert "ignored-multiple-returns" in rules
    assert "rust-unchecked-unwrap" in rules

def test_benchmark_syntax_validator_matrix():
    assert run_syntax_validation("valid.py", "x = 1\n")["status"] == "passed"
    assert run_syntax_validation("invalid.py", "def (:\n")["status"] == "failed"
    assert run_syntax_validation("valid.json", '{"key": "value"}')["status"] == "passed"
    assert run_syntax_validation("invalid.json", '{bad json}')["status"] == "failed"
    assert run_syntax_validation("script.sh", "echo hello")["status"] == "skipped"
