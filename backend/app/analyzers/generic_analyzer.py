import re
from pathlib import Path
from typing import List
from app.analyzers.base import BaseAnalyzer, FindingResult

class GenericCodeAnalyzer(BaseAnalyzer):
    name = "generic_quality"
    # Matches all text files
    supported_extensions = []

    def can_analyze(self, file_path: Path) -> bool:
        # Accept text/code files
        return file_path.suffix.lower() not in [".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".tar", ".gz", ".lock"]

    def analyze(self, file_path: Path, root: Path, content: str) -> List[FindingResult]:
        rel_path = str(file_path.relative_to(root))
        findings: List[FindingResult] = []
        lines = content.splitlines()

        # Check file length
        if len(lines) > 1500:
            findings.append(FindingResult(
                path=rel_path,
                line=1,
                end_line=len(lines),
                rule="excessive-file-length",
                severity="low",
                evidence=f"File contains {len(lines)} lines",
                explanation="Files with over 1500 lines are harder to maintain and test.",
                recommendation="Decompose into cohesive smaller modules.",
                analyzer_name=self.name,
                is_heuristic=True
            ))

        for i, line in enumerate(lines, 1):
            # 1. Unfinished markers: TODO, FIXME, XXX, HACK, BUG
            marker_match = re.search(r'\b(TODO|FIXME|XXX|HACK|BUG)\b[:\s]*(.*)', line, re.IGNORECASE)
            if marker_match and re.search(r'^\s*(#|//|/\*|\*|--|<!--)', line):
                marker = marker_match.group(1).upper()
                detail = marker_match.group(2).strip()[:100]
                findings.append(FindingResult(
                    path=rel_path,
                    line=i,
                    end_line=i,
                    rule=f"unfinished-marker-{marker.lower()}",
                    severity="low",
                    evidence=line.strip()[:150],
                    explanation=f"Unresolved {marker} comment found indicating incomplete or temporary code: '{detail}'",
                    recommendation="Resolve the underlying issue or document in issue tracker.",
                    analyzer_name=self.name,
                    is_heuristic=False
                ))

            # 2. Line length (> 200 chars, excluding minified files or long URLs/base64)
            if len(line) > 200 and not any(k in rel_path.lower() for k in ["min.", ".min.", "dist", "bundle", "vendor"]):
                if not ("http://" in line or "https://" in line or "data:image" in line):
                    findings.append(FindingResult(
                        path=rel_path,
                        line=i,
                        end_line=i,
                        rule="excessive-line-length",
                        severity="info",
                        evidence=line[:120] + "... (total " + str(len(line)) + " chars)",
                        explanation="Lines exceeding 200 characters degrade readability across standard editors.",
                        recommendation="Wrap line to 100-120 characters.",
                        analyzer_name=self.name,
                        is_heuristic=True
                    ))

        return findings
