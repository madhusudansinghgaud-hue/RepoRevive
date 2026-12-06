from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User, Repository, Finding, EnhancementProposal, AnalysisJob, AuditLog
from app.schemas import DashboardStats, RepositoryResponse
from app.auth import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Total repositories
    repo_stmt = select(Repository).where(Repository.owner_id == current_user.id).order_by(Repository.created_at.desc())
    repos = (await db.execute(repo_stmt)).scalars().all()
    total_repos = len(repos)

    # Average risk score
    avg_risk = sum(r.risk_score for r in repos) / total_repos if total_repos > 0 else 0.0

    # Total findings
    finding_stmt = (
        select(func.count(Finding.id))
        .join(AnalysisJob, Finding.analysis_job_id == AnalysisJob.id)
        .where(AnalysisJob.user_id == current_user.id)
    )
    total_findings = (await db.execute(finding_stmt)).scalar() or 0

    # Approved enhancements
    approved_stmt = select(func.count(EnhancementProposal.id)).where(
        EnhancementProposal.user_id == current_user.id,
        EnhancementProposal.status.in_(["approved", "syntax_checked", "verified"])
    )
    approved_enhancements = (await db.execute(approved_stmt)).scalar() or 0

    # Recent activity from audit logs
    audit_stmt = (
        select(AuditLog)
        .where(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
    )
    audits = (await db.execute(audit_stmt)).scalars().all()
    recent_activity = [
        {
            "id": a.id,
            "action": a.action,
            "resource_type": a.resource_type,
            "resource_id": a.resource_id,
            "details": a.details,
            "created_at": a.created_at.isoformat()
        }
        for a in audits
    ]

    return DashboardStats(
        total_repositories=total_repos,
        total_findings=total_findings,
        approved_enhancements=approved_enhancements,
        average_risk_score=round(avg_risk, 1),
        recent_activity=recent_activity,
        repositories=[RepositoryResponse.model_validate(r) for r in repos]
    )
