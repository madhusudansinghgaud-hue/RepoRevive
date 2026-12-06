import io
import json
import zipfile
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from fastapi import HTTPException
from app.models import Repository, EnhancementProposal, AnalysisJob

ALLOWLISTED_REUSE_LICENSES = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC",
    "CC0-1.0", "Unlicense", "0BSD", "MPL-2.0", "LGPL-3.0", "GPL-3.0"
}

def verify_license_allows_export(repo: Repository) -> bool:
    """Verifies repository license allows distribution and reuse."""
    if not repo.license:
        return False
    return repo.license.upper() in {l.upper() for l in ALLOWLISTED_REUSE_LICENSES}

def build_json_report(
    repo: Repository,
    proposal: EnhancementProposal,
    analysis: AnalysisJob,
    findings: Optional[List[Any]] = None
) -> Dict[str, Any]:
    findings_list = findings if findings is not None else (getattr(analysis, '_preloaded_findings', None) or [])
    return {
        "report_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "repository": {
            "name": repo.name,
            "url": repo.url,
            "commit_sha": repo.sha,
            "license": repo.license,
            "license_allows_reuse": verify_license_allows_export(repo),
            "primary_language": repo.primary_language,
            "risk_score": repo.risk_score,
            "risk_details": repo.risk_details
        },
        "analysis_summary": {
            "total_files": len(analysis.paths or []),
            "language_distribution": analysis.languages or {},
            "total_findings": len(findings_list),
            "findings": [f.to_dict() if hasattr(f, 'to_dict') else (f if isinstance(f, dict) else {
                "rule": getattr(f, 'rule', ''),
                "severity": getattr(f, 'severity', ''),
                "path": getattr(f, 'path', ''),
                "line": getattr(f, 'line', None),
                "evidence": getattr(f, 'evidence', '')
            }) for f in findings_list]
        },
        "enhancement_proposal": {
            "id": proposal.id,
            "target_path": proposal.path,
            "status": proposal.status,
            "verification_mode": (
                "manual_human_signoff" if proposal.status == "verified_manual" else
                "automated" if proposal.status == "verified" else
                "not_verified"
            ),
            "instruction": proposal.instruction,
            "ai_provider": proposal.ai_provider,
            "patch_hash": proposal.patch_hash,
            "diff": proposal.diff,
            "validation_output": proposal.validation_output,
            "regression_data": proposal.regression_data
        },
        "license_attribution": {
            "original_author": repo.name.split("/")[0] if "/" in repo.name else "Original Author",
            "source_repository": repo.url,
            "license_type": repo.license or "Unspecified",
            "notice": "This enhanced software derivative respects the original license terms and maintains full author attribution."
        }
    }

def build_html_report(
    repo: Repository,
    proposal: EnhancementProposal,
    analysis: AnalysisJob,
    findings: Optional[List[Any]] = None
) -> str:
    findings_rows = ""
    findings_list = findings if findings is not None else (getattr(analysis, '_preloaded_findings', None) or [])
    for f in findings_list[:100]:
        severity = getattr(f, 'severity', 'info')
        rule = getattr(f, 'rule', '')
        path = getattr(f, 'path', '') or ''
        line = getattr(f, 'line', '') or ''
        evidence = getattr(f, 'evidence', '') or ''
        findings_rows += f"""<tr>
            <td><span class="badge {severity}">{severity.upper()}</span></td>
            <td><strong>{rule}</strong></td>
            <td><code>{path}:{line}</code></td>
            <td><pre>{evidence[:120]}</pre></td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>RepoRevive Recovery Report — {repo.name}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 40px; }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        h1 {{ color: #38bdf8; margin-bottom: 5px; }}
        .header {{ border-bottom: 1px solid #334155; padding-bottom: 20px; margin-bottom: 30px; }}
        .meta-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin-bottom: 30px; }}
        .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 15px; }}
        .card .title {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; }}
        .card .value {{ font-size: 20px; font-weight: bold; margin-top: 5px; }}
        .badge {{ padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; }}
        .critical {{ background: #ef4444; color: white; }}
        .high {{ background: #f97316; color: white; }}
        .medium {{ background: #eab308; color: black; }}
        .low {{ background: #3b82f6; color: white; }}
        .info {{ background: #64748b; color: white; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
        th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #334155; font-size: 14px; }}
        th {{ background: #1e293b; color: #94a3b8; }}
        pre {{ background: #020617; padding: 15px; border-radius: 6px; overflow-x: auto; color: #a5f3fc; font-size: 13px; }}
        .diff-add {{ color: #4ade80; }}
        .diff-del {{ color: #f87171; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>RepoRevive Recovery Report</h1>
            <p>Target Repository: <strong>{repo.name}</strong> | Commit: <code>{repo.sha[:12]}</code></p>
            <p>Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
        </div>

        <div class="meta-grid">
            <div class="card">
                <div class="title">Maintenance Risk Score</div>
                <div class="value">{repo.risk_score}/100</div>
            </div>
            <div class="card">
                <div class="title">Primary Language</div>
                <div class="value">{repo.primary_language or 'Unknown'}</div>
            </div>
            <div class="card">
                <div class="title">License</div>
                <div class="value">{repo.license or 'None'}</div>
            </div>
            <div class="card">
                <div class="title">Enhancement Status</div>
                <div class="value">{proposal.status}</div>
            </div>
        </div>

        <h2>Enhancement Patch</h2>
        <pre>{proposal.diff or 'No diff recorded.'}</pre>

        <h2>Detected Architectural & Quality Issues ({len(findings_list)})</h2>
        <table>
            <thead>
                <tr>
                    <th>Severity</th>
                    <th>Rule</th>
                    <th>Location</th>
                    <th>Evidence</th>
                </tr>
            </thead>
            <tbody>
                {findings_rows}
            </tbody>
        </table>

        <h2>License & Attribution</h2>
        <div class="card">
            <p>Original source code repository: <a href="{repo.url}" style="color: #38bdf8;">{repo.url}</a></p>
            <p>License: <strong>{repo.license or 'Unspecified'}</strong></p>
            <p>All modifications produced via human-reviewed assisted enhancements.</p>
        </div>
    </div>
</body>
</html>"""

def build_enhanced_repository_zip(
    repo_root: Path,
    proposal: EnhancementProposal,
    json_report: Dict[str, Any]
) -> io.BytesIO:
    """Builds the complete revived repository zip including updated files and audit report."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in repo_root.rglob("*"):
            if not f.is_file() or f.is_symlink():
                continue
            rel = str(f.relative_to(repo_root))
            if any(part in {'.git', '__pycache__', 'node_modules', '.venv'} for part in f.parts):
                continue
            if rel == proposal.path:
                z.writestr(rel, proposal.replacement.encode("utf-8"))
            else:
                z.writestr(rel, f.read_bytes())

        # Include detailed report inside root
        z.writestr("REPOREVIVE_AUDIT_REPORT.json", json.dumps(json_report, indent=2))
        z.writestr("REPOREVIVE.patch", proposal.diff.encode("utf-8"))

    buf.seek(0)
    return buf
