import io
import json
import logging
from typing import Optional
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import get_db
from app.models import User, Repository, EnhancementProposal, HumanReview, ValidationRun, AnalysisJob, AuditLog, Finding
from app.schemas import ProposalCreate, ProposalResponse, ReviewRequest, RollbackRequest, ManualVerificationRequest
from app.auth import get_current_user
from app.ai.retrieval import hybrid_search
from app.ai.enhancement import (
    compute_hash,
    compute_patch_hash,
    generate_unified_diff,
    generate_code_enhancement
)
from app.services.validation import run_syntax_validation, execute_regression_suite
from app.services.export import (
    verify_license_allows_export,
    build_json_report,
    build_html_report,
    build_enhanced_repository_zip
)

logger = logging.getLogger("reporevive.proposals")

router = APIRouter(prefix="/proposals", tags=["Proposals & Code Enhancement"])

# Automated regression cannot run for these outcomes. Manual human sign-off is
# permitted only here; a repository whose own tests fail (baseline_failed) stays
# locked so real breakage is never hidden.
MANUAL_VERIFICATION_OVERALL_STATUSES = {"verified_no_tests", "unsupported_language"}


def manual_verification_eligible(status: str, overall_status: str | None) -> bool:
    return (
        status == "verification_incomplete"
        and overall_status in MANUAL_VERIFICATION_OVERALL_STATUSES
    )

# Files that are metadata/binary rather than editable source. NUL-byte detection
# below catches most binaries; these lists give a clearer error for common cases.
NON_SOURCE_NAMES = {".ds_store", "thumbs.db", "desktop.ini"}
BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".tiff",
    ".pdf", ".zip", ".gz", ".tgz", ".tar", ".7z", ".rar", ".bz2", ".xz",
    ".exe", ".dll", ".so", ".dylib", ".bin", ".class", ".pyc", ".pyo",
    ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp3", ".mp4", ".mov", ".avi", ".mkv", ".wav", ".flac",
    ".db", ".sqlite", ".sqlite3", ".vhdx", ".iso",
}

@router.post("", response_model=ProposalResponse, status_code=status.HTTP_201_CREATED)
async def create_proposal(
    body: ProposalCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify repository ownership
    stmt = select(Repository).where(
        Repository.id == body.repository_id,
        Repository.owner_id == current_user.id
    )
    repo = (await db.execute(stmt)).scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    snapshot_path = settings.DATA_DIR / repo.id / "snapshot"
    target_file = (snapshot_path / body.path).resolve()
    
    # Path traversal protection
    if not target_file.is_relative_to(snapshot_path.resolve()) or not target_file.is_file():
        raise HTTPException(status_code=400, detail="Target file does not exist in repository.")

    if target_file.stat().st_size > 200_000:
        raise HTTPException(status_code=400, detail="File size exceeds safe modification threshold (200KB).")

    # Reject binary and metadata files. Enhancing these produces meaningless
    # patches and breaks syntax/regression validation downstream.
    if target_file.name.lower() in NON_SOURCE_NAMES or target_file.suffix.lower() in BINARY_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail="Target is a binary or metadata file, not source code. Choose a source file such as .py, .js, .ts, .go, or .java.",
        )
    raw_bytes = target_file.read_bytes()
    if b"\x00" in raw_bytes:
        raise HTTPException(
            status_code=400,
            detail="Target file appears to be binary (contains NUL bytes), not editable source code.",
        )

    old_content = target_file.read_text(encoding="utf-8", errors="replace")
    old_hash = compute_hash(old_content)

    replacement = body.replacement
    ai_provider = body.ai_provider or "manual"

    # If no manual replacement given, run AI enhancement with RAG
    if replacement is None:
        if (body.ai_provider or "").lower() == "manual":
            raise HTTPException(
                status_code=400,
                detail="Manual provider selected, but no replacement code was provided. Paste the complete updated file content or choose an AI provider."
            )
        try:
            query_context = f"{body.instruction} {body.path}"
            retrieved_chunks = await hybrid_search(db, repo.id, query_context, k=4)
            replacement = await generate_code_enhancement(
                path=body.path,
                old_content=old_content,
                instruction=body.instruction,
                retrieved_contexts=retrieved_chunks,
                provider_name=body.ai_provider
            )
        except HTTPException:
            raise
        except ValueError as exc:
            message = str(exc)
            if "not configured" in message:
                raise HTTPException(
                    status_code=400,
                    detail=f"{message} Add the key to backend/.env, or select 'Manual Code Replacement Only'."
                ) from exc
            logger.exception("Invalid AI enhancement request for %s", body.path)
            raise HTTPException(
                status_code=400,
                detail="The AI provider rejected this request. Check the provider configuration and try again."
            ) from exc
        except Exception:
            logger.exception("AI enhancement failed for repo=%s path=%s", repo.id, body.path)
            raise HTTPException(
                status_code=502,
                detail="AI provider request failed. Check your provider credentials, quota, and network connection."
            )
        ai_provider = body.ai_provider or "ai_model"

    if not replacement or replacement == old_content:
        raise HTTPException(status_code=400, detail="Generated or provided replacement produces no changes to the file.")

    diff = generate_unified_diff(old_content, replacement, body.path)
    patch_hash = compute_patch_hash(repo.sha, body.path, replacement)

    proposal = EnhancementProposal(
        repository_id=repo.id,
        user_id=current_user.id,
        path=body.path,
        instruction=body.instruction,
        old_content=old_content,
        replacement=replacement,
        diff=diff,
        old_hash=old_hash,
        patch_hash=patch_hash,
        status="pending_review",
        ai_provider=ai_provider
    )
    db.add(proposal)
    await db.commit()
    await db.refresh(proposal)

    return proposal

@router.get("/{proposal_id}", response_model=ProposalResponse)
async def get_proposal(
    proposal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    return proposal

@router.post("/{proposal_id}/reviews", response_model=ProposalResponse)
async def review_proposal(
    proposal_id: str,
    body: ReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    # Concurrency and patch integrity check: exact patch hash approval
    if proposal.patch_hash != body.patch_hash:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Stale review: proposal content was modified since it was loaded. Refresh before approving."
        )

    if proposal.status not in ["pending_review", "rejected"]:
        raise HTTPException(status_code=400, detail=f"Cannot review proposal in '{proposal.status}' state.")

    action = "approve" if body.approve else "reject"
    proposal.status = "approved" if body.approve else "rejected"

    review_record = HumanReview(
        proposal_id=proposal.id,
        reviewer_id=current_user.id,
        action=action,
        patch_hash=body.patch_hash,
        feedback=body.feedback
    )
    db.add(review_record)
    await db.commit()
    await db.refresh(proposal)
    return proposal

@router.post("/{proposal_id}/validate", response_model=ProposalResponse)
async def validate_syntax(
    proposal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    # Allow re-checking after a failed syntax run, but never before human approval.
    if proposal.status not in ["approved", "failed"]:
        raise HTTPException(status_code=409, detail="Proposal must be approved by human reviewer before validation.")

    res = run_syntax_validation(proposal.path, proposal.replacement)
    proposal.validation_output = res["message"]
    proposal.status = "syntax_checked" if res["status"] in ["passed", "skipped"] else "failed"

    val_run = ValidationRun(
        proposal_id=proposal.id,
        validation_type="syntax",
        status=res["status"],
        logs=res["details"]
    )
    db.add(val_run)
    await db.commit()
    await db.refresh(proposal)
    return proposal

@router.post("/{proposal_id}/regression", response_model=ProposalResponse)
async def run_regression(
    proposal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    # Require the syntax step first. Failed/unavailable runs may be retried once
    # the environment is fixed.
    if proposal.status not in [
        "syntax_checked",
        "regression_failed",
        "verification_unavailable",
        "verification_incomplete",
    ]:
        raise HTTPException(status_code=409, detail="Run the approved syntax validation step before regression tests.")

    repo = (await db.execute(select(Repository).where(Repository.id == proposal.repository_id))).scalar_one()
    snapshot_path = settings.DATA_DIR / repo.id / "snapshot"

    suite_res = execute_regression_suite(
        repo_root=snapshot_path,
        target_path=proposal.path,
        replacement=proposal.replacement,
        primary_language=repo.primary_language or "python"
    )

    proposal.regression_data = suite_res
    overall = suite_res["overall_status"]

    # Fail closed: only an actual passing baseline + changed test run may unlock
    # export. Docker being unavailable or a repository having no tests is not
    # proof that the enhancement is safe.
    if overall == "verified":
        proposal.status = "verified"
    elif overall == "verified_no_tests":
        proposal.status = "verification_incomplete"
    elif overall == "docker_unavailable":
        proposal.status = "verification_unavailable"
    elif overall in ["baseline_failed", "unsupported_language"]:
        # The repository cannot be verified in the current sandbox (its own
        # tests fail, or there is no runner for its language). Keep export locked.
        proposal.status = "verification_incomplete"
    else:
        proposal.status = "regression_failed"

    val_run = ValidationRun(
        proposal_id=proposal.id,
        validation_type="docker_regression",
        status=overall,
        logs=json.dumps(suite_res, indent=2)
    )
    db.add(val_run)
    await db.commit()
    await db.refresh(proposal)
    return proposal

@router.post("/{proposal_id}/rollback", response_model=ProposalResponse)
async def rollback_proposal(
    proposal_id: str,
    body: Optional[RollbackRequest] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    proposal.status = "rolled_back"
    audit = AuditLog(
        user_id=current_user.id,
        action="rollback_proposal",
        resource_type="proposal",
        resource_id=proposal.id,
        details={"reason": body.reason if body else "User rollback"}
    )
    db.add(audit)
    await db.commit()
    await db.refresh(proposal)
    return proposal

@router.post("/{proposal_id}/manual-verify", response_model=ProposalResponse)
async def manual_verify_proposal(
    proposal_id: str,
    body: ManualVerificationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Human sign-off for repositories that cannot run automated regression tests.

    This is deliberately narrow: it only applies when the sandbox proved the
    repository has no runnable tests (``verified_no_tests``) or the language has
    no runner (``unsupported_language``). A repository whose own tests *fail*
    (``baseline_failed``) still cannot be manually unlocked, because that would
    hide real breakage. The acknowledgement and reason are audit-logged.
    """
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    if not body.acknowledge:
        raise HTTPException(
            status_code=400,
            detail="Explicit acknowledgement is required to export without automated regression."
        )

    regression = proposal.regression_data or {}
    overall = regression.get("overall_status")
    if not manual_verification_eligible(proposal.status, overall):
        raise HTTPException(
            status_code=409,
            detail=(
                "Manual verification is only available when no automated tests could run "
                "(no tests discovered or unsupported language)."
            ),
        )

    proposal.status = "verified_manual"
    audit = AuditLog(
        user_id=current_user.id,
        action="manual_verification_approved",
        resource_type="proposal",
        resource_id=proposal.id,
        details={
            "overall_status": overall,
            "reason": body.reason or "No automated tests available; human sign-off",
            "baseline_status": (regression.get("baseline") or {}).get("status"),
            "changed_status": (regression.get("changed") or {}).get("status"),
        }
    )
    db.add(audit)
    await db.commit()
    await db.refresh(proposal)
    return proposal

@router.get("/{proposal_id}/export")
async def export_patch(
    proposal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    if proposal.status not in ("verified", "verified_manual"):
        raise HTTPException(status_code=409, detail="Export requires passing verified regression checks or an explicit human sign-off.")

    repo = (await db.execute(select(Repository).where(Repository.id == proposal.repository_id))).scalar_one()
    if not verify_license_allows_export(repo):
        raise HTTPException(
            status_code=403,
            detail=f"License '{repo.license or 'Unspecified'}' is not allowlisted for distribution without manual legal clearance."
        )

    verification = "manual_human_signoff" if proposal.status == "verified_manual" else "automated"
    return StreamingResponse(
        io.BytesIO(proposal.diff.encode("utf-8")),
        media_type="text/x-patch",
        headers={
            "Content-Disposition": f'attachment; filename="reporevive_{repo.name.replace("/", "_")}.patch"',
            "X-RepoRevive-Verification": verification,
        }
    )

@router.get("/{proposal_id}/archive")
async def export_archive(
    proposal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    if proposal.status not in ("verified", "verified_manual"):
        raise HTTPException(status_code=409, detail="Verified validation checks or an explicit human sign-off are required for full enhanced archive export.")

    repo = (await db.execute(select(Repository).where(Repository.id == proposal.repository_id))).scalar_one()
    if not verify_license_allows_export(repo):
        raise HTTPException(status_code=403, detail="License review required before software re-distribution.")

    analysis_stmt = select(AnalysisJob).where(
        AnalysisJob.repository_id == repo.id,
        AnalysisJob.user_id == current_user.id
    ).order_by(AnalysisJob.created_at.desc())
    analysis = (await db.execute(analysis_stmt)).scalars().first()
    findings = []
    if analysis:
        findings_stmt = select(Finding).where(Finding.analysis_job_id == analysis.id)
        findings = (await db.execute(findings_stmt)).scalars().all()

    json_report = build_json_report(repo, proposal, analysis or AnalysisJob(), findings=findings)
    snapshot_path = settings.DATA_DIR / repo.id / "snapshot"
    archive_buf = build_enhanced_repository_zip(snapshot_path, proposal, json_report)

    return StreamingResponse(
        archive_buf,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="revived_{repo.name.replace("/", "_")}.zip"',
            "X-RepoRevive-Verification": "manual_human_signoff" if proposal.status == "verified_manual" else "automated",
        }
    )

@router.get("/{proposal_id}/report")
async def get_report(
    proposal_id: str,
    format: str = Query(default="json", pattern="^(json|html)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(EnhancementProposal).where(
        EnhancementProposal.id == proposal_id,
        EnhancementProposal.user_id == current_user.id
    )
    proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    repo = (await db.execute(select(Repository).where(Repository.id == proposal.repository_id))).scalar_one()
    analysis_stmt = select(AnalysisJob).where(
        AnalysisJob.repository_id == repo.id,
        AnalysisJob.user_id == current_user.id
    ).order_by(AnalysisJob.created_at.desc())
    analysis = (await db.execute(analysis_stmt)).scalars().first()
    findings = []
    if analysis:
        findings_stmt = select(Finding).where(Finding.analysis_job_id == analysis.id)
        findings = (await db.execute(findings_stmt)).scalars().all()

    if format == "html":
        html_content = build_html_report(repo, proposal, analysis or AnalysisJob(), findings=findings)
        return Response(content=html_content, media_type="text/html")
    else:
        json_report = build_json_report(repo, proposal, analysis or AnalysisJob(), findings=findings)
        return json_report
