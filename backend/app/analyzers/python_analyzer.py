import ast
import re
from pathlib import Path
from typing import List, Set, Dict
from app.analyzers.base import BaseAnalyzer, FindingResult

class PythonASTAnalyzer(BaseAnalyzer):
    name = "python_ast"
    supported_extensions = [".py"]

    def analyze(self, file_path: Path, root: Path, content: str) -> List[FindingResult]:
        rel_path = str(file_path.relative_to(root))
        findings: List[FindingResult] = []
        lines = content.splitlines()

        # 1. Parse AST for compiler-grade analysis
        try:
            tree = ast.parse(content, filename=rel_path)
        except SyntaxError as e:
            findings.append(FindingResult(
                path=rel_path,
                line=e.lineno or 1,
                end_line=e.end_lineno,
                rule="syntax-error",
                severity="critical",
                evidence=e.text.strip() if e.text else str(e),
                explanation=f"Python syntax error encountered: {e.msg}",
                recommendation="Fix the syntax error so code can execute properly.",
                analyzer_name=self.name,
                is_heuristic=False
            ))
            return findings

        # 2. Collect imports and names for Unused Imports detection
        imported_names: Dict[str, int] = {} # name -> lineno
        used_names: Set[str] = set()

        for node in ast.walk(tree):
            # Imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name_to_check = alias.asname if alias.asname else alias.name.split('.')[0]
                    imported_names[name_to_check] = node.lineno
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "*":
                        findings.append(FindingResult(
                            path=rel_path,
                            line=node.lineno,
                            end_line=node.end_lineno,
                            rule="star-import",
                            severity="medium",
                            evidence=f"from {node.module or ''} import *",
                            explanation="Wildcard imports pollute the local namespace and obscure dependencies.",
                            recommendation="Explicitly list the required imported symbols.",
                            analyzer_name=self.name,
                            is_heuristic=False
                        ))
                    else:
                        name_to_check = alias.asname if alias.asname else alias.name
                        imported_names[name_to_check] = node.lineno

            # Name references (usage)
            elif isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Load):
                    used_names.add(node.id)

            # Bare & Broad Exception Handlers
            elif isinstance(node, ast.ExceptHandler):
                line_content = lines[node.lineno - 1] if 0 <= node.lineno - 1 < len(lines) else ""
                if node.type is None:
                    findings.append(FindingResult(
                        path=rel_path,
                        line=node.lineno,
                        end_line=node.end_lineno,
                        rule="bare-except",
                        severity="high",
                        evidence=line_content.strip(),
                        explanation="Bare except clause catches system-exiting exceptions like KeyboardInterrupt and SystemExit.",
                        recommendation="Catch specific exceptions, or at least 'except Exception:'.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))
                elif isinstance(node.type, ast.Name) and node.type.id == "Exception":
                    # Check if body is just pass
                    if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                        findings.append(FindingResult(
                            path=rel_path,
                            line=node.lineno,
                            end_line=node.end_lineno,
                            rule="suppressed-exception",
                            severity="medium",
                            evidence=line_content.strip(),
                            explanation="Caught Exception is silenced completely with 'pass'.",
                            recommendation="Log the exception or handle the error condition cleanly.",
                            analyzer_name=self.name,
                            is_heuristic=False
                        ))

            # Stub and incomplete functions
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                line_content = lines[node.lineno - 1] if 0 <= node.lineno - 1 < len(lines) else ""
                # Check pass-only body
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    findings.append(FindingResult(
                        path=rel_path,
                        line=node.lineno,
                        end_line=node.end_lineno,
                        rule="stub-function",
                        severity="low",
                        evidence=f"def {node.name}(...): pass",
                        explanation="Function body contains only 'pass', indicating unimplemented placeholder logic.",
                        recommendation="Implement function body or raise NotImplementedError.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))

                # Mutable default arguments (def f(a=[]):)
                for default in node.args.defaults + node.args.kw_defaults:
                    if default and isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        findings.append(FindingResult(
                            path=rel_path,
                            line=node.lineno,
                            end_line=node.end_lineno,
                            rule="mutable-default-argument",
                            severity="medium",
                            evidence=line_content.strip(),
                            explanation="Mutable default argument is retained across repeated calls, leading to subtle bugs.",
                            recommendation="Default to None and initialize mutable structures inside the function.",
                            analyzer_name=self.name,
                            is_heuristic=False
                        ))

                # Function Cyclomatic Complexity
                complexity = 1
                for child in ast.walk(node):
                    if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler, ast.With, ast.AsyncWith)):
                        complexity += 1
                    elif isinstance(child, ast.BoolOp):
                        complexity += len(child.values) - 1
                if complexity > 10:
                    findings.append(FindingResult(
                        path=rel_path,
                        line=node.lineno,
                        end_line=node.end_lineno,
                        rule="high-cyclomatic-complexity",
                        severity="medium",
                        evidence=f"Function '{node.name}' has cyclomatic complexity of {complexity}",
                        explanation="High complexity makes code difficult to test, maintain, and reason about.",
                        recommendation="Refactor into smaller helper functions.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))

                # Length check (> 80 lines)
                if node.end_lineno and (node.end_lineno - node.lineno > 80):
                    findings.append(FindingResult(
                        path=rel_path,
                        line=node.lineno,
                        end_line=node.end_lineno,
                        rule="long-function",
                        severity="low",
                        evidence=f"Function '{node.name}' spans {node.end_lineno - node.lineno} lines",
                        explanation="Functions exceeding 80 lines typically violate single responsibility.",
                        recommendation="Break down into focused subroutines.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))

            # Security: eval, exec, subprocess shell=True, pickle
            elif isinstance(node, ast.Call):
                func = node.func
                func_name = None
                if isinstance(func, ast.Name):
                    func_name = func.id
                elif isinstance(func, ast.Attribute):
                    func_name = func.attr

                line_content = lines[node.lineno - 1] if 0 <= node.lineno - 1 < len(lines) else ""

                if func_name in ("eval", "exec"):
                    findings.append(FindingResult(
                        path=rel_path,
                        line=node.lineno,
                        end_line=node.end_lineno,
                        rule="insecure-eval-exec",
                        severity="critical",
                        evidence=line_content.strip(),
                        explanation=f"Use of {func_name}() can allow arbitrary remote code execution on untrusted input.",
                        recommendation="Replace dynamic evaluation with ast.literal_eval or structured parsers.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))
                elif func_name in ("Popen", "run", "call", "check_call", "check_output"):
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            findings.append(FindingResult(
                                path=rel_path,
                                line=node.lineno,
                                end_line=node.end_lineno,
                                rule="subprocess-shell-true",
                                severity="critical",
                                evidence=line_content.strip(),
                                explanation="Executing system commands with shell=True invites shell injection.",
                                recommendation="Pass argument lists directly with shell=False.",
                                analyzer_name=self.name,
                                is_heuristic=False
                            ))

            # Dead code detection: statements following Return or Raise in same block
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.If, ast.For, ast.While)):
                body = getattr(node, 'body', [])
                found_terminator = False

                def _terminates(s):
                    if isinstance(s, (ast.Return, ast.Raise)):
                        return True
                    if isinstance(s, ast.If) and s.body and s.orelse:
                        return _terminates(s.body[-1]) and _terminates(s.orelse[-1])
                    return False

                for stmt in body:
                    if found_terminator:
                        stmt_line = lines[stmt.lineno - 1] if 0 <= stmt.lineno - 1 < len(lines) else ""
                        findings.append(FindingResult(
                            path=rel_path,
                            line=stmt.lineno,
                            end_line=stmt.end_lineno,
                            rule="dead-code-after-return",
                            severity="medium",
                            evidence=stmt_line.strip(),
                            explanation="Unreachable statement detected following return or raise.",
                            recommendation="Remove unreachable code.",
                            analyzer_name=self.name,
                            is_heuristic=False
                        ))
                    if _terminates(stmt):
                        found_terminator = True

        # Check Unused Imports (excluding special __all__, dunder files)
        if not file_path.name.startswith("__"):
            for name, lineno in imported_names.items():
                if name not in used_names and not name.startswith("_"):
                    line_content = lines[lineno - 1] if 0 <= lineno - 1 < len(lines) else ""
                    findings.append(FindingResult(
                        path=rel_path,
                        line=lineno,
                        end_line=lineno,
                        rule="unused-import",
                        severity="low",
                        evidence=line_content.strip(),
                        explanation=f"Imported symbol '{name}' is never referenced in this module.",
                        recommendation=f"Remove '{name}' to keep dependencies and namespace clean.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))

        return findings
