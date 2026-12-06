import json
import re
from pathlib import Path
from typing import List, Dict, Any
from app.analyzers.base import BaseAnalyzer, FindingResult

class DependencyAnalyzer(BaseAnalyzer):
    name = "dependency_health"
    supported_extensions = [".txt", ".json", ".toml", ".mod", ".lock"]

    # Known abandoned / severely vulnerable packages or obsolete versions
    DEPRECATED_PACKAGES = {
        "urllib3": "1.26.5",
        "requests": "2.20.0",
        "pyyaml": "5.4",
        "pillow": "8.0.0",
        "lodash": "4.17.15",
        "moment": "2.29.0", # moment.js is in maintenance mode
        "express": "3.0.0"
    }

    def can_analyze(self, file_path: Path) -> bool:
        name = file_path.name.lower()
        return name in [
            "requirements.txt", "package.json", "go.mod", "cargo.toml",
            "pyproject.toml", "setup.py", "gemfile", "composer.json"
        ]

    def analyze(self, file_path: Path, root: Path, content: str) -> List[FindingResult]:
        rel_path = str(file_path.relative_to(root))
        findings: List[FindingResult] = []
        name = file_path.name.lower()

        # 1. Python requirements.txt
        if name == "requirements.txt":
            lines = content.splitlines()
            has_pinned = False
            has_unpinned = False
            for i, line in enumerate(lines, 1):
                clean = line.strip().split("#")[0].strip()
                if not clean or clean.startswith("-"):
                    continue
                # Match package name and specifier
                match = re.match(r'^([a-zA-Z0-9_\-]+)(.*)', clean)
                if match:
                    pkg, spec = match.group(1).lower(), match.group(2).strip()
                    if not spec:
                        has_unpinned = True
                        findings.append(FindingResult(
                            path=rel_path,
                            line=i,
                            end_line=i,
                            rule="unpinned-dependency",
                            severity="medium",
                            evidence=clean,
                            explanation=f"Dependency '{pkg}' has no version constraints; builds can break on upstream updates.",
                            recommendation="Pin version with ~= or == (e.g. 'pkg>=1.2,<2.0').",
                            analyzer_name=self.name,
                            is_heuristic=False
                        ))
                    elif "==" in spec:
                        has_pinned = True

                    if pkg in self.DEPRECATED_PACKAGES:
                        findings.append(FindingResult(
                            path=rel_path,
                            line=i,
                            end_line=i,
                            rule="known-deprecated-package",
                            severity="high",
                            evidence=clean,
                            explanation=f"Package '{pkg}' is known to have historical security advisories or maintenance changes.",
                            recommendation=f"Audit dependency '{pkg}' and upgrade to a secure maintained release.",
                            analyzer_name=self.name,
                            is_heuristic=True
                        ))

        # 2. JavaScript package.json
        elif name == "package.json":
            try:
                pkg_data = json.loads(content)
                deps = pkg_data.get("dependencies", {})
                dev_deps = pkg_data.get("devDependencies", {})
                all_deps = {**deps, **dev_deps}
                
                # Check for unpinned wildcard versions "*" or "latest"
                for dep, ver in all_deps.items():
                    if ver in ["*", "latest"]:
                        findings.append(FindingResult(
                            path=rel_path,
                            line=1,
                            end_line=1,
                            rule="wildcard-package-version",
                            severity="high",
                            evidence=f'"{dep}": "{ver}"',
                            explanation=f"Wildcard version '{ver}' for package '{dep}' causes non-deterministic deployments.",
                            recommendation="Specify a semver range (e.g., ^1.0.0).",
                            analyzer_name=self.name,
                            is_heuristic=False
                        ))
                    if dep in self.DEPRECATED_PACKAGES:
                        findings.append(FindingResult(
                            path=rel_path,
                            line=1,
                            end_line=1,
                            rule="deprecated-js-library",
                            severity="medium",
                            evidence=f'"{dep}": "{ver}"',
                            explanation=f"Package '{dep}' is in maintenance mode or deprecated (e.g. Moment.js recommends Luxon/date-fns).",
                            recommendation=f"Replace '{dep}' with a modern maintained alternative.",
                            analyzer_name=self.name,
                            is_heuristic=True
                        ))

                # Missing test script
                scripts = pkg_data.get("scripts", {})
                if "test" not in scripts or "no test specified" in scripts.get("test", "").lower():
                    findings.append(FindingResult(
                        path=rel_path,
                        line=1,
                        end_line=1,
                        rule="missing-npm-test-script",
                        severity="medium",
                        evidence="scripts.test is missing or placeholder",
                        explanation="No automated testing script configured in package.json.",
                        recommendation="Define 'npm test' using Jest, Vitest, or node:test.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))
            except json.JSONDecodeError:
                findings.append(FindingResult(
                    path=rel_path,
                    line=1,
                    end_line=1,
                    rule="invalid-package-json",
                    severity="critical",
                    evidence="Malformed JSON syntax",
                    explanation="package.json cannot be parsed as valid JSON.",
                    recommendation="Fix formatting to restore dependency resolution.",
                    analyzer_name=self.name,
                    is_heuristic=False
                ))

        return findings
