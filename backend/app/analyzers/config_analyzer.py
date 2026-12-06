import json
import re
from pathlib import Path
from typing import List
from app.analyzers.base import BaseAnalyzer, FindingResult

class ConfigAndSecretsAnalyzer(BaseAnalyzer):
    name = "config_and_secrets"
    supported_extensions = [".json", ".yaml", ".yml", ".env", ".toml", ".ini", ".conf", ".cfg"]

    SECRET_PATTERNS = [
        (r'(?i)(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token)\s*[:=]\s*["\']([a-zA-Z0-9_\-]{16,})["\']', "exposed-secret-token", "critical"),
        (r'-----BEGIN (RSA|EC|DSA|OPENSSH|PRIVATE) KEY-----', "exposed-private-key", "critical"),
        (r'(?i)ghp_[a-zA-Z0-9]{36}', "exposed-github-token", "critical"),
        (r'(?i)xox[baprs]-[0-9a-zA-Z]{10,48}', "exposed-slack-token", "critical"),
        (r'(?i)aws_access_key_id\s*=\s*AKIA[0-9A-Z]{16}', "exposed-aws-key", "critical")
    ]

    def can_analyze(self, file_path: Path) -> bool:
        name = file_path.name.lower()
        if name in [".env", ".env.local", ".env.production", "dockerfile", ".gitignore"]:
            return True
        return file_path.suffix.lower() in self.supported_extensions

    def analyze(self, file_path: Path, root: Path, content: str) -> List[FindingResult]:
        rel_path = str(file_path.relative_to(root))
        findings: List[FindingResult] = []
        name = file_path.name.lower()
        lines = content.splitlines()

        # Check committed .env files
        if name in [".env", ".env.production", ".env.staging"] and not name.endswith(".example"):
            findings.append(FindingResult(
                path=rel_path,
                line=1,
                end_line=1,
                rule="committed-env-file",
                severity="high",
                evidence=f"File {name} is committed to the repository",
                explanation="Environment files often contain production credentials and should not be tracked by Git.",
                recommendation="Add .env to .gitignore and provide a sanitized .env.example instead.",
                analyzer_name=self.name,
                is_heuristic=False
            ))

        # Check secrets line by line
        for i, line in enumerate(lines, 1):
            for pattern, rule, severity in self.SECRET_PATTERNS:
                if re.search(pattern, line):
                    # Redact evidence for safety
                    findings.append(FindingResult(
                        path=rel_path,
                        line=i,
                        end_line=i,
                        rule=rule,
                        severity=severity,
                        evidence=re.sub(r'([a-zA-Z0-9_\-]{4})[a-zA-Z0-9_\-]+([a-zA-Z0-9_\-]{4})', r'\1****\2', line.strip()[:100]),
                        explanation="Hardcoded cryptographic secret or API token detected in configuration.",
                        recommendation="Revoke the credential immediately and inject it via environment variables.",
                        analyzer_name=self.name,
                        is_heuristic=False
                    ))

        # Check JSON validity for .json files
        if file_path.suffix.lower() == ".json":
            try:
                json.loads(content)
            except json.JSONDecodeError as e:
                findings.append(FindingResult(
                    path=rel_path,
                    line=e.lineno or 1,
                    end_line=e.lineno,
                    rule="malformed-json-config",
                    severity="high",
                    evidence=f"Line {e.lineno}: {e.msg}",
                    explanation="Configuration JSON file fails to parse.",
                    recommendation="Ensure JSON conforms to valid syntax specifications.",
                    analyzer_name=self.name,
                    is_heuristic=False
                ))

        return findings
