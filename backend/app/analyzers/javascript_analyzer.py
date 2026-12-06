import re
from pathlib import Path
from typing import List
from app.analyzers.base import BaseAnalyzer, FindingResult

class JavaScriptAnalyzer(BaseAnalyzer):
    name = "javascript_typescript"
    supported_extensions = [".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"]

    def analyze(self, file_path: Path, root: Path, content: str) -> List[FindingResult]:
        rel_path = str(file_path.relative_to(root))
        findings: List[FindingResult] = []
        lines = content.splitlines()
        is_ts = file_path.suffix.lower() in [".ts", ".tsx"]

        for i, line in enumerate(lines, 1):
            s = line.strip()
            # Skip single-line comments
            if s.startswith("//") or s.startswith("/*") or s.startswith("*"):
                continue

            # 1. Legacy var
            if re.search(r'\bvar\s+[a-zA-Z_$][a-zA-Z0-9_$]*', s):
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule="legacy-var-declaration",
                    severity="medium",
                    evidence=s[:150],
                    explanation="The 'var' keyword lacks block scoping and causes hoisting issues.",
                    recommendation="Refactor 'var' to 'let' or 'const'.",
                    analyzer_name=self.name,
                    is_heuristic=True
                ))

            # 2. Debugger statements
            if re.search(r'\bdebugger\s*;?', s):
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule="debugger-statement",
                    severity="high",
                    evidence=s[:150],
                    explanation="Debugger statement left in codebase pauses execution in production environments.",
                    recommendation="Remove debugger statement before deployment.",
                    analyzer_name=self.name,
                    is_heuristic=False
                ))

            # 3. Security: eval or new Function
            if re.search(r'\b(eval|Function)\s*\(', s):
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule="insecure-eval",
                    severity="critical",
                    evidence=s[:150],
                    explanation="Dynamic code evaluation via eval() or new Function() opens critical XSS / RCE vulnerabilities.",
                    recommendation="Parse data using JSON.parse or safe domain parsers.",
                    analyzer_name=self.name,
                    is_heuristic=True
                ))

            # 4. Security: innerHTML / document.write
            if re.search(r'\.(innerHTML|outerHTML)\s*=', s) or "document.write(" in s:
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule="xss-inner-html",
                    severity="high",
                    evidence=s[:150],
                    explanation="Assigning unescaped content to innerHTML or using document.write allows cross-site scripting (XSS).",
                    recommendation="Use textContent, DOM methods, or sanitization libraries like DOMPurify.",
                    analyzer_name=self.name,
                    is_heuristic=True
                ))

            # 5. Loose equality (== or != instead of === or !==)
            if re.search(r'[^\!=<>]={2}[^=]', s) or re.search(r'\!=[^=]', s):
                if not ("==" in s and "===" in s): # basic safety
                    findings.append(FindingResult(
                        path=rel_path,
                        line=i,
                        end_line=i,
                        rule="loose-equality",
                        severity="low",
                        evidence=s[:150],
                        explanation="Type-coercing equality (==, !=) can introduce unexpected type conversion bugs.",
                        recommendation="Use strict equality (===, !==).",
                        analyzer_name=self.name,
                        is_heuristic=True
                    ))

            # 6. TypeScript 'any' type
            if is_ts and re.search(r':\s*any\b', s):
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule="typescript-any-type",
                    severity="low",
                    evidence=s[:150],
                    explanation="Using 'any' disables TypeScript's static type safety.",
                    recommendation="Replace 'any' with specific interfaces, generics, or 'unknown'.",
                    analyzer_name=self.name,
                    is_heuristic=True
                ))

            # 7. Prototype pollution risk
            if "__proto__" in s or "constructor.prototype" in s:
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule="prototype-pollution-risk",
                    severity="high",
                    evidence=s[:150],
                    explanation="Modifying __proto__ can lead to prototype pollution vulnerabilities.",
                    recommendation="Use Object.create(null) or Map data structures.",
                    analyzer_name=self.name,
                    is_heuristic=True
                ))

            # 8. Empty catch block
            if re.search(r'catch\s*\([^)]*\)\s*\{\s*\}', s):
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule="empty-catch-block",
                    severity="medium",
                    evidence=s[:150],
                    explanation="Empty catch block silences runtime exceptions, masking defects.",
                    recommendation="Log error details or propagate to an error handler.",
                    analyzer_name=self.name,
                    is_heuristic=True
                ))

        return findings
