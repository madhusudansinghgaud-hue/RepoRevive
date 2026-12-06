from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional, Dict, Any

@dataclass
class FindingResult:
    path: Optional[str]
    line: Optional[int]
    end_line: Optional[int]
    rule: str
    severity: str # critical, high, medium, low, info
    evidence: str
    explanation: str
    recommendation: str
    analyzer_name: str
    is_heuristic: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class BaseAnalyzer:
    name: str = "base"
    supported_extensions: List[str] = []

    def can_analyze(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in self.supported_extensions

    def analyze(self, file_path: Path, root: Path, content: str) -> List[FindingResult]:
        raise NotImplementedError

class AnalyzerRegistry:
    def __init__(self):
        self._analyzers: List[BaseAnalyzer] = []

    def register(self, analyzer: BaseAnalyzer):
        self._analyzers.append(analyzer)

    def get_analyzers_for_file(self, file_path: Path) -> List[BaseAnalyzer]:
        return [a for a in self._analyzers if a.can_analyze(file_path)]

    def get_all_analyzers(self) -> List[BaseAnalyzer]:
        return self._analyzers

registry = AnalyzerRegistry()
