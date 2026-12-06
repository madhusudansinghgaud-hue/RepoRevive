from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User, Repository, AnalysisJob
from app.schemas import JobResponse, JobStatusResponse
from app.auth import get_current_user
from app.tasks.analysis import async_analyze_repository
from app.tasks.celery_app import celery_app

router = APIRouter(tags=["Jobs"])

@router.post("/repositories/{repo_id}/jobs", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
async def queue_analysis_job(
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
        raise HTTPException(status_code=404, detail="Repository not found.")

    job = AnalysisJob(
        repository_id=repo.id,
        user_id=current_user.id,
        status="queued",
        progress=0
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Dispatch to Celery background task
    try:
        async_analyze_repository.delay(job.id, repo.id, current_user.id)
    except Exception:
        # If Celery worker/redis is unavailable, keep queued status or log note
        pass

    return JobResponse(
        id=job.id,
        repository_id=job.repository_id,
        status=job.status,
        progress=job.progress,
        created_at=job.created_at,
        error=job.error_message
    )

@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AnalysisJob).where(
        AnalysisJob.id == job_id,
        AnalysisJob.user_id == current_user.id
    )
    job = (await db.execute(stmt)).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    return JobResponse(
        id=job.id,
        repository_id=job.repository_id,
        status=job.status,
        progress=job.progress,
        created_at=job.created_at,
        error=job.error_message
    )

@router.get("/worker/health")
async def worker_health():
    """Worker and queue health check endpoint."""
    try:
        ping_res = celery_app.control.ping(timeout=1.0)
        is_alive = bool(ping_res)
    except Exception:
        is_alive = False
    return {
        "celery_broker": "redis",
        "worker_available": is_alive,
        "status": "healthy" if is_alive else "offline_or_queue_unreachable"
    }
