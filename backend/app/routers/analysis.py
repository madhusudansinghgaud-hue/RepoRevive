import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import get_db
from app.models import User, Repository, AnalysisJob, Finding, RepositoryFile, AuditLog
from app.schemas import AnalysisResponse, FindingSchema
from app.auth import get_current_user
from app.analyzers import scan_repository
from app.ai.retrieval import index_repository_chunks

router = APIRouter(tags=["Analysis"])

@router.post("/repositories/{repo_id}/analyses", response_model=AnalysisResponse)
async def trigger_analysis(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Repository).where(
        Repository.id == repo_id,
        Repository.owner_id == current_user.id
    )
    repo = (await db.execute(stmt)).scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")

    snapshot_path = settings.DATA_DIR / repo.id / "snapshot"
    if not snapshot_path.exists():
        raise HTTPException(status_code=400, detail="Repository snapshot files are missing on disk.")

    # Create Analysis Job record
    job = AnalysisJob(
        repository_id=repo.id,
        user_id=current_user.id,
        status="running",
        progress=20,
        coverage="Static analyzers running..."
    )
    db.add(job)
    await db.flush()

    # 1. Run multi-language static & architectural analysis
    scan_result = scan_repository(snapshot_path)
    job.paths = scan_result["paths"]
    job.languages = scan_result["languages"]
    job.coverage = scan_result["coverage"]
    job.progress = 60

    # Save findings
    findings_to_save = []
    for f in scan_result["findings"]:
        finding = Finding(
            analysis_job_id=job.id,
            path=f.get("path"),
            line=f.get("line"),
            end_line=f.get("end_line"),
            rule=f.get("rule"),
            severity=f.get("severity"),
            evidence=f.get("evidence"),
            explanation=f.get("explanation", ""),
            recommendation=f.get("recommendation", ""),
            analyzer_name=f.get("analyzer_name", "generic"),
            is_heuristic=f.get("is_heuristic", False)
        )
        findings_to_save.append(finding)
    db.add_all(findings_to_save)

    # 2. Chunk source files and generate embeddings for hybrid RAG search
    job.progress = 80
    await index_repository_chunks(db, repo.id, snapshot_path)

    job.status = "completed"
    job.progress = 100
    job.completed_at = datetime.now(timezone.utc)

    audit = AuditLog(
        user_id=current_user.id,
        action="analyzed_repository",
        resource_type="analysis",
        resource_id=job.id,
        details={
            "repo_id": repo.id,
            "findings_count": len(findings_to_save),
            "files_count": len(scan_result["paths"])
        }
    )
    db.add(audit)
    await db.commit()

    return AnalysisResponse(
        id=job.id,
        repository_id=repo.id,
        status=job.status,
        progress=job.progress,
        coverage=job.coverage,
        paths=job.paths,
        languages=job.languages,
        dependencies=job.dependencies,
        findings=[
            FindingSchema(
                path=f.path,
                line=f.line,
                end_line=f.end_line,
                rule=f.rule,
                severity=f.severity,
                evidence=f.evidence,
                explanation=f.explanation,
                recommendation=f.recommendation,
                analyzer_name=f.analyzer_name,
                is_heuristic=f.is_heuristic
            )
            for f in findings_to_save
        ],
        created_at=job.created_at,
        completed_at=job.completed_at
    )

@router.get("/repositories/{repo_id}/analyses/latest", response_model=AnalysisResponse)
async def get_latest_analysis(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AnalysisJob).where(
        AnalysisJob.repository_id == repo_id,
        AnalysisJob.user_id == current_user.id
    ).order_by(AnalysisJob.created_at.desc())
    job = (await db.execute(stmt)).scalars().first()
    if not job:
        raise HTTPException(status_code=404, detail="No analysis found for this repository.")

    findings_stmt = select(Finding).where(Finding.analysis_job_id == job.id)
    findings = (await db.execute(findings_stmt)).scalars().all()

    return AnalysisResponse(
        id=job.id,
        repository_id=job.repository_id,
        status=job.status,
        progress=job.progress,
        coverage=job.coverage,
        paths=job.paths or [],
        languages=job.languages or {},
        dependencies=job.dependencies or {},
        findings=[
            FindingSchema(
                path=f.path,
                line=f.line,
                end_line=f.end_line,
                rule=f.rule,
                severity=f.severity,
                evidence=f.evidence,
                explanation=f.explanation,
                recommendation=f.recommendation,
                analyzer_name=f.analyzer_name,
                is_heuristic=f.is_heuristic
            )
            for f in findings
        ],
        created_at=job.created_at,
        completed_at=job.completed_at
    )
