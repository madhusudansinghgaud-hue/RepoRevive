import re
from pathlib import Path
from typing import List
from app.analyzers.base import BaseAnalyzer, FindingResult

class MultiLanguageHeuristicAnalyzer(BaseAnalyzer):
    name = "multilang_heuristics"
    supported_extensions = [
        ".java", ".c", ".cpp", ".cc", ".h", ".hpp",
        ".go", ".rs", ".php", ".rb", ".cs"
    ]

    RULES = {
        ".java": [
            (r'catch\s*\([^)]*Exception[^)]*\)\s*\{\s*\}', "empty-catch-block", "medium", "Empty catch block silently drops exceptions."),
            (r'System\.(out|err)\.print', "system-out-logging", "low", "Raw console output used instead of structured logging framework."),
            (r'executeQuery\s*\(\s*["\'].*\+', "sql-string-concatenation", "critical", "Potential SQL injection vulnerability via string concatenation."),
            (r'@Deprecated\b', "deprecated-api-usage", "low", "Use of deprecated Java API.")
        ],
        ".c": [
            (r'\bgets\s*\(', "unsafe-gets-function", "critical", "Function 'gets()' is vulnerable to buffer overflow and obsolete."),
            (r'\b(strcpy|strcat)\s*\(', "unsafe-string-function", "high", "Unbounded string operations (strcpy/strcat) risk buffer overflows."),
            (r'printf\s*\(\s*[a-zA-Z_0-9]+\s*\)', "format-string-vulnerability", "high", "Format string vulnerability: string passed directly without format specifier.")
        ],
        ".cpp": [
            (r'\bgets\s*\(', "unsafe-gets-function", "critical", "Function 'gets()' is vulnerable to buffer overflow and obsolete."),
            (r'\b(strcpy|strcat)\s*\(', "unsafe-string-function", "high", "Unbounded string operations risk buffer overflows."),
            (r'\bauto_ptr\b', "deprecated-auto-ptr", "medium", "std::auto_ptr is deprecated in C++11 and removed in C++17. Use std::unique_ptr.")
        ],
        ".go": [
            (r'_\s*,\s*_\s*=\s*', "ignored-multiple-returns", "low", "Ignored error return values in Go can lead to undetected failures."),
            (r'\bpanic\s*\(', "library-panic", "medium", "Calling panic() terminates process; prefer returning error values in libraries."),
            (r'\bfmt\.Print', "fmt-print-logging", "low", "fmt.Print used instead of structured logger.")
        ],
        ".rs": [
            (r'\.unwrap\s*\(', "rust-unchecked-unwrap", "medium", "Calling .unwrap() panics on None or Err. Consider using '?' or match/unwrap_or."),
            (r'\bunsafe\s*\{', "rust-unsafe-block", "medium", "Unsafe Rust block bypasses compiler safety guarantees; review carefully."),
            (r'\bpanic!\s*\(', "rust-explicit-panic", "low", "Explicit panic! macro used.")
        ],
        ".php": [
            (r'\bmysql_query\s*\(', "obsolete-mysql-extension", "critical", "Obsolete mysql_* extension removed in PHP 7. Use PDO or MySQLi with prepared statements."),
            (r'\beval\s*\(', "php-eval-injection", "critical", "eval() execution on PHP server allows remote code execution."),
            (r'\bextract\s*\(\s*\$_(GET|POST|REQUEST)', "insecure-extract-globals", "high", "extract() on user request arrays overrides local variables.")
        ],
        ".rb": [
            (r'\beval\s*\(', "ruby-eval-injection", "critical", "eval() allows arbitrary Ruby code execution."),
            (r'rescue\s*=>\s*nil', "suppressed-ruby-rescue", "medium", "Blank rescue => nil suppresses all exceptions including syntax errors.")
        ]
    }

    def analyze(self, file_path: Path, root: Path, content: str) -> List[FindingResult]:
        rel_path = str(file_path.relative_to(root))
        findings: List[FindingResult] = []
        ext = file_path.suffix.lower()
        if ext in [".cc", ".h", ".hpp"]:
            ext = ".cpp"
        
        rules = self.RULES.get(ext, [])
        lines = content.splitlines()

        for i, line in enumerate(lines, 1):
            s = line.strip()
            if not s or s.startswith(("//", "#", "/*", "*")):
                continue

            for pattern, rule, severity, explanation in rules:
                if re.search(pattern, s):
                    findings.append(FindingResult(
                        path=rel_path,
                        line=i,
                        end_line=i,
                        rule=rule,
                        severity=severity,
                        evidence=s[:150],
                        explanation=explanation,
                        recommendation="Refactor using modern safe language constructs.",
                        analyzer_name=self.name,
                        is_heuristic=True
                    ))

        return findings
