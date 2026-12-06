import pytest
from pathlib import Path
from app.analyzers.python_analyzer import PythonASTAnalyzer
from app.analyzers.javascript_analyzer import JavaScriptAnalyzer
from app.analyzers.other_languages import MultiLanguageHeuristicAnalyzer
from app.analyzers.generic_analyzer import GenericCodeAnalyzer
from app.analyzers.dependency_analyzer import DependencyAnalyzer
from app.analyzers.config_analyzer import ConfigAndSecretsAnalyzer
from app.analyzers import scan_repository

def test_python_analyzer_syntax_error(tmp_path):
    f = tmp_path / "broken.py"
    content = "def invalid_syntax(:\n    pass\n"
    f.write_text(content)
    analyzer = PythonASTAnalyzer()
    findings = analyzer.analyze(f, tmp_path, content)
    rules = [x.rule for x in findings]
    assert "syntax-error" in rules

def test_python_analyzer_ast_rules(tmp_path):
    f = tmp_path / "sample.py"
    content = """import os
import sys

def complex_routine(a, b, items=[]):
    try:
        x = 1
    except:
        pass
    
    if a > 0:
        if b > 0:
            return 10
        else:
            return 20
        print("unreachable dead code")
    return sys.version
"""
    f.write_text(content)
    analyzer = PythonASTAnalyzer()
    findings = analyzer.analyze(f, tmp_path, content)
    rules = [x.rule for x in findings]

    assert "unused-import" in rules # 'os' is unused
    assert "bare-except" in rules
    assert "mutable-default-argument" in rules
    assert "dead-code-after-return" in rules

def test_python_analyzer_security(tmp_path):
    f = tmp_path / "vuln.py"
    content = """import subprocess
def execute(user_cmd):
    eval("2 + 2")
    subprocess.Popen(user_cmd, shell=True)
"""
    f.write_text(content)
    analyzer = PythonASTAnalyzer()
    findings = analyzer.analyze(f, tmp_path, content)
    rules = [x.rule for x in findings]
    assert "insecure-eval-exec" in rules
    assert "subprocess-shell-true" in rules

def test_javascript_analyzer(tmp_path):
    f = tmp_path / "app.ts"
    content = """var oldVar = 10;
debugger;
let untyped: any = "unsafe";
if (oldVar == 10) {
    document.getElementById("out").innerHTML = "<p>XSS</p>";
}
try {
    eval("alert(1)");
} catch(e) {}
"""
    f.write_text(content)
    analyzer = JavaScriptAnalyzer()
    findings = analyzer.analyze(f, tmp_path, content)
    rules = [x.rule for x in findings]

    assert "legacy-var-declaration" in rules
    assert "debugger-statement" in rules
    assert "typescript-any-type" in rules
    assert "loose-equality" in rules
    assert "xss-inner-html" in rules
    assert "insecure-eval" in rules
    assert "empty-catch-block" in rules

def test_other_languages_heuristics(tmp_path):
    analyzer = MultiLanguageHeuristicAnalyzer()

    # Java
    jf = tmp_path / "App.java"
    j_content = 'class App { void run() { try {} catch(Exception e) {} System.out.println("log"); } }'
    j_findings = [f.rule for f in analyzer.analyze(jf, tmp_path, j_content)]
    assert "empty-catch-block" in j_findings
    assert "system-out-logging" in j_findings

    # C
    cf = tmp_path / "main.c"
    c_content = 'void f() { char buf[10]; gets(buf); }'
    c_findings = [f.rule for f in analyzer.analyze(cf, tmp_path, c_content)]
    assert "unsafe-gets-function" in c_findings

    # Rust
    rf = tmp_path / "lib.rs"
    r_content = 'fn test() { let x = Some(1).unwrap(); }'
    r_findings = [f.rule for f in analyzer.analyze(rf, tmp_path, r_content)]
    assert "rust-unchecked-unwrap" in r_findings

def test_generic_analyzer(tmp_path):
    f = tmp_path / "notes.txt"
    content = "# TODO: Refactor this ancient script\n# FIXME: Memory leak\n"
    f.write_text(content)
    analyzer = GenericCodeAnalyzer()
    findings = analyzer.analyze(f, tmp_path, content)
    rules = [x.rule for x in findings]
    assert "unfinished-marker-todo" in rules
    assert "unfinished-marker-fixme" in rules

def test_dependency_analyzer(tmp_path):
    req_file = tmp_path / "requirements.txt"
    req_content = "requests\nurllib3==1.26.5\nflask>=2.0\n"
    req_file.write_text(req_content)
    analyzer = DependencyAnalyzer()
    findings = analyzer.analyze(req_file, tmp_path, req_content)
    rules = [x.rule for x in findings]
    assert "unpinned-dependency" in rules
    assert "known-deprecated-package" in rules

def test_secrets_analyzer(tmp_path):
    cfg_file = tmp_path / "config.ini"
    cfg_content = 'api_key = "AKIA1234567890ABCDEF"\nghp_abcdefghijklmnopqrstuvwxyz0123456789\n'
    cfg_file.write_text(cfg_content)
    analyzer = ConfigAndSecretsAnalyzer()
    findings = analyzer.analyze(cfg_file, tmp_path, cfg_content)
    rules = [x.rule for x in findings]
    assert "exposed-secret-token" in rules or "exposed-github-token" in rules
