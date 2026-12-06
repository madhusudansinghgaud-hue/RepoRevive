from pathlib import Path
from typing import List, Dict, Any
from app.analyzers.base import registry, FindingResult, BaseAnalyzer
from app.analyzers.python_analyzer import PythonASTAnalyzer
from app.analyzers.javascript_analyzer import JavaScriptAnalyzer
from app.analyzers.other_languages import MultiLanguageHeuristicAnalyzer
from app.analyzers.generic_analyzer import GenericCodeAnalyzer
from app.analyzers.dependency_analyzer import DependencyAnalyzer
from app.analyzers.config_analyzer import ConfigAndSecretsAnalyzer

# Register all built-in analyzers
python_analyzer = PythonASTAnalyzer()
js_analyzer = JavaScriptAnalyzer()
multilang_analyzer = MultiLanguageHeuristicAnalyzer()
generic_analyzer = GenericCodeAnalyzer()
dep_analyzer = DependencyAnalyzer()
config_analyzer = ConfigAndSecretsAnalyzer()

registry.register(python_analyzer)
registry.register(js_analyzer)
registry.register(multilang_analyzer)
registry.register(dep_analyzer)
registry.register(config_analyzer)
registry.register(generic_analyzer)

EXCLUDED_DIRS = {
    'node_modules', 'vendor', '.git', '.venv', 'venv', 'dist', 'build',
    '__pycache__', '.pytest_cache', '.next', 'coverage', '.idea', '.vscode'
}

def analyze_file(file_path: Path, root: Path) -> List[FindingResult]:
    # Security: check size limits (avoid freezing on multi-megabyte minified dumps)
    try:
        stat = file_path.stat()
        if stat.st_size > 500_000:
            return []
        content = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []

    findings: List[FindingResult] = []
    analyzers = registry.get_analyzers_for_file(file_path)
    for analyzer in analyzers:
        try:
            results = analyzer.analyze(file_path, root, content)
            findings.extend(results)
        except Exception:
            continue
    return findings

def scan_repository(root: Path) -> Dict[str, Any]:
    """Scans all repository files and aggregates language distribution, paths, and findings."""
    all_findings: List[FindingResult] = []
    paths: List[str] = []
    languages: Dict[str, int] = {}

    LANG_MAP = {
        '.py': 'Python', '.js': 'JavaScript', '.jsx': 'JavaScript',
        '.ts': 'TypeScript', '.tsx': 'TypeScript', '.java': 'Java',
        '.go': 'Go', '.rs': 'Rust', '.c': 'C', '.cpp': 'C++',
        '.cc': 'C++', '.h': 'C/C++ Header', '.hpp': 'C++ Header',
        '.cs': 'C#', '.rb': 'Ruby', '.php': 'PHP', '.swift': 'Swift',
        '.kt': 'Kotlin', '.html': 'HTML', '.css': 'CSS', '.json': 'JSON',
        '.yaml': 'YAML', '.yml': 'YAML', '.md': 'Markdown'
    }

    has_readme = False
    has_tests = False

    for p in root.rglob('*'):
        if not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue

        rel_str = str(rel)
        paths.append(rel_str)
        ext = p.suffix.lower()
        lang = LANG_MAP.get(ext, ext or "(none)")
        languages[lang] = languages.get(lang, 0) + 1

        if p.name.lower().startswith("readme"):
            has_readme = True
        if "test" in rel_str.lower():
            has_tests = True

        file_findings = analyze_file(p, root)
        all_findings.extend(file_findings)

    # Repository-level architectural findings
    if not has_readme:
        all_findings.append(FindingResult(
            path=None,
            line=None,
            end_line=None,
            rule="missing-readme",
            severity="medium",
            evidence="Repository root lacks README documentation",
            explanation="README files provide critical onboarding, build, and architecture documentation.",
            recommendation="Create a README.md describing the project, installation, and usage.",
            analyzer_name="repository_architecture",
            is_heuristic=False
        ))

    if not has_tests:
        all_findings.append(FindingResult(
            path=None,
            line=None,
            end_line=None,
            rule="missing-test-suite",
            severity="high",
            evidence="No test files or directories detected in repository",
            explanation="Software without regression tests is prone to breaking changes during maintenance.",
            recommendation="Introduce a basic unit test harness (pytest, jest, etc.).",
            analyzer_name="repository_architecture",
            is_heuristic=False
        ))

    return {
        "paths": paths,
        "languages": languages,
        "findings": [f.to_dict() for f in all_findings],
        "coverage": "Python AST compiler-grade; JS/TS AST-aware patterns; Multi-language heuristics (Java, C, C++, Go, Rust, PHP, Ruby); Dependency & Secret audits."
    }
