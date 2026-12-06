import re,json
from services import LANG,safe_source
RULES={'JavaScript':[(r'\bvar\s+\w+','legacy-var'),(r'\bdebugger\s*;','debugger')],'TypeScript':[(r':\s*any\b','explicit-any')],'Java':[(r'catch\s*\([^)]*Exception[^)]*\)\s*\{\s*\}','empty-catch')],'Go':[(r'\b_\s*,\s*_\s*:?=','ignored-results')],'Rust':[(r'\.unwrap\s*\(','unwrap-review')],'C':[(r'\bgets\s*\(','unsafe-gets')],'C++':[(r'\bgets\s*\(','unsafe-gets')]}
def inspect(p,root):
    if not safe_source(p,root): return []
    try: lines=p.read_text().splitlines()
    except UnicodeError: return []
    return [dict(path=str(p.relative_to(root)),line=i,rule=rule,severity='low',evidence='Heuristic match; review manually: '+line.strip()[:150]) for i,line in enumerate(lines,1) for pattern,rule in RULES.get(LANG.get(p.suffix),[]) if re.search(pattern,line)]
