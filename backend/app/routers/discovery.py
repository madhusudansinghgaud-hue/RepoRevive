from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from app.schemas import RepositoryDiscoveryItem
from app.services.github import github_service
from app.auth import get_current_user
from app.models import User

router = APIRouter(prefix="/discovery", tags=["Discovery"])

@router.get("", response_model=List[RepositoryDiscoveryItem])
async def discover_repositories(
    q: str = Query(default="stars:>5", description="Search query string"),
    language: Optional[str] = Query(default="", description="Programming language filter"),
    sort: str = Query(default="updated", description="Sort field (updated, stars, forks)"),
    order: str = Query(default="asc", description="Sort order (asc, desc)"),
    page: int = Query(default=1, ge=1, le=100),
    per_page: int = Query(default=20, ge=1, le=50),
    current_user: User = Depends(get_current_user)
):
    results = await github_service.search_repositories(
        query=q,
        language=language,
        sort=sort,
        order=order,
        page=page,
        per_page=per_page
    )
    return results
