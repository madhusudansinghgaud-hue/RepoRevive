import re
import uuid
import shutil
from datetime import datetime
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import get_db
from app.models import User, Repository, RepositorySnapshot, AuditLog
from app.schemas import RepositoryImport, RepositoryResponse
from app.auth import get_current_user
from app.services.github import github_service, calculate_maintenance_risk

router = APIRouter(prefix="/repositories", tags=["Repositories"])

@router.get("", response_model=List[RepositoryResponse])
async def list_user_repositories(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Repository).where(Repository.owner_id == current_user.id).order_by(Repository.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def import_repository(
    body: RepositoryImport,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Validate GitHub URL format
    match = re.fullmatch(r'https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/?', body.url.strip())
    if not match or any(x in ('.', '..') for x in match.groups()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid public GitHub repository URL (e.g. https://github.com/owner/repo)."
        )

    owner, repo_name = match.groups()
    full_name = f"{owner}/{repo_name}"

    # Fetch GitHub metadata
    meta = await github_service.get_repo_details(full_name)
    default_branch = meta.get("default_branch", "main")
    
    # Get exact commit SHA of default branch
    branch_data = await github_service.get(f"/repos/{full_name}/commits/{default_branch}")
    sha = branch_data.get("sha")
    if not sha:
        raise HTTPException(status_code=400, detail="Could not determine latest commit SHA for repository.")

    repo_id = uuid.uuid4().hex
    repo_data_dir = settings.DATA_DIR / repo_id / "snapshot"
    
    # Secure download & extraction
    try:
        total_files, total_size = await github_service.download_snapshot(full_name, sha, repo_data_dir)
    except Exception as e:
        shutil.rmtree(settings.DATA_DIR / repo_id, ignore_errors=True)
        raise HTTPException(status_code=400, detail=f"Repository snapshot download failed: {str(e)}")

    risk_info = calculate_maintenance_risk(meta)

    # Save Repository in DB
    repository = Repository(
        id=repo_id,
        owner_id=current_user.id,
        name=full_name,
        url=f"https://github.com/{full_name}",
        default_branch=default_branch,
        sha=sha,
        license=(meta.get("license") or {}).get("spdx_id"),
        is_archived=bool(meta.get("archived", False)),
        pushed_at=datetime.fromisoformat(meta["pushed_at"].replace("Z", "+00:00")) if meta.get("pushed_at") else None,
        primary_language=meta.get("language"),
        stars_count=meta.get("stargazers_count", 0),
        forks_count=meta.get("forks_count", 0),
        open_issues_count=meta.get("open_issues_count", 0),
        description=meta.get("description"),
        risk_score=risk_info["score"],
        risk_details=risk_info,
        meta_info=meta
    )
    db.add(repository)

    # Save Snapshot record
    snapshot = RepositorySnapshot(
        repository_id=repo_id,
        commit_sha=sha,
        storage_path=str(repo_data_dir),
        total_files=total_files,
        total_size_bytes=total_size
    )
    db.add(snapshot)

    audit = AuditLog(
        user_id=current_user.id,
        action="imported_repository",
        resource_type="repository",
        resource_id=repo_id,
        details={"name": full_name, "sha": sha, "risk_score": risk_info["score"]}
    )
    db.add(audit)

    await db.commit()
    await db.refresh(repository)
    return repository

@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Repository).where(
        Repository.id == repo_id,
        Repository.owner_id == current_user.id
    )
    result = await db.execute(stmt)
    repo = result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")
    return repo
