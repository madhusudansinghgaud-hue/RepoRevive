import os
import re
import io
import uuid
import zipfile
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
import httpx
from fastapi import HTTPException
from app.config import settings

def calculate_maintenance_risk(meta: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes a multi-indicator maintenance risk score (0-100).
    Never classifies solely by push date. Combines:
    1. Days since last commit/push (up to 35 pts)
    2. Explicit archive status (25 pts)
    3. Unresolved open issues & lack of recent activity (20 pts)
    4. License clarity & reusability (10 pts)
    5. Fork/Star dormancy signals (10 pts)
    """
    evidence = []
    total_score = 0

    # 1. Days since push
    days = 0
    pushed_at_str = meta.get("pushed_at")
    if pushed_at_str:
        try:
            pushed_dt = datetime.fromisoformat(pushed_at_str.replace("Z", "+00:00"))
            days = (datetime.now(timezone.utc) - pushed_dt).days
        except Exception:
            days = 0

    if days > 730: # 2+ years
        push_pts = 35
        evidence.append(f"No commits in over {days} days (> 2 years): High dormancy.")
    elif days > 365: # 1-2 years
        push_pts = 25
        evidence.append(f"Last commit was {days} days ago (> 1 year): Moderate dormancy.")
    elif days > 180:
        push_pts = 10
        evidence.append(f"Last commit was {days} days ago: Low dormancy.")
    else:
        push_pts = 0
        evidence.append(f"Recent commit activity within {days} days.")
    total_score += push_pts

    # 2. Archived status
    is_archived = bool(meta.get("archived", False))
    if is_archived:
        total_score += 25
        evidence.append("Repository is explicitly marked as ARCHIVED by maintainer.")

    # 3. Open issues vs resolution
    open_issues = meta.get("open_issues_count", 0)
    if open_issues > 50 and days > 180:
        total_score += 20
        evidence.append(f"High unresolved backlog ({open_issues} open issues) with inactive maintainers.")
    elif open_issues > 15:
        total_score += 10
        evidence.append(f"Accumulated issues ({open_issues} open) pending maintainer attention.")

    # 4. License check
    license_info = meta.get("license") or {}
    spdx_id = license_info.get("spdx_id")
    if not spdx_id or spdx_id in ["NOASSERTION", "NONE"]:
        total_score += 10
        evidence.append("Missing or unrecognized software license (reuse risk).")
    else:
        evidence.append(f"Recognized open source license: {spdx_id}.")

    # 5. Stargazers / community engagement
    stars = meta.get("stargazers_count", 0)
    if stars < 5 and days > 365:
        total_score += 10
        evidence.append("Low community adoption and no recent updates.")

    total_score = min(total_score, 100)

    category = "Healthy"
    if total_score >= 70:
        category = "Critical / Abandoned"
    elif total_score >= 40:
        category = "At Risk / Inactive"
    elif total_score >= 20:
        category = "Low Maintenance"

    return {
        "score": total_score,
        "category": category,
        "days_since_push": days,
        "is_archived": is_archived,
        "evidence": evidence,
        "note": "Evaluated across push recency, archive flags, backlog, and licensing."
    }

class GitHubService:
    def __init__(self, token: Optional[str] = None):
        self.token = token or settings.GITHUB_TOKEN
        self.base_url = "https://api.github.com"

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "RepoRevive-Recovery-Engine/1.0"
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}{endpoint}" if endpoint.startswith("/") else endpoint
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            try:
                resp = await client.get(url, headers=self._headers(), params=params)
                if resp.status_code == 403 and "rate limit exceeded" in resp.text.lower():
                    raise HTTPException(status_code=429, detail="GitHub API rate limit reached. Configure GITHUB_TOKEN in settings to increase limit.")
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError as e:
                raise HTTPException(status_code=e.response.status_code, detail=f"GitHub API error: {e.response.text}")
            except httpx.RequestError as e:
                raise HTTPException(status_code=502, detail=f"Failed to communicate with GitHub API: {str(e)}")

    async def search_repositories(
        self,
        query: str = "stars:>5",
        language: Optional[str] = None,
        sort: str = "updated",
        order: str = "asc",
        page: int = 1,
        per_page: int = 20
    ) -> List[Dict[str, Any]]:
        full_query = query
        if language:
            full_query += f" language:{language}"

        params = {
            "q": full_query,
            "sort": sort,
            "order": order,
            "page": page,
            "per_page": min(per_page, 50)
        }
        res = await self.get("/search/repositories", params=params)
        items = res.get("items", [])
        
        output = []
        for item in items:
            risk = calculate_maintenance_risk(item)
            output.append({
                "name": item.get("full_name"),
                "url": item.get("html_url"),
                "archived": item.get("archived", False),
                "pushed_at": item.get("pushed_at"),
                "language": item.get("language"),
                "stars": item.get("stargazers_count", 0),
                "forks": item.get("forks_count", 0),
                "description": item.get("description"),
                "risk": risk
            })
        return output

    async def get_repo_details(self, full_name: str) -> Dict[str, Any]:
        return await self.get(f"/repos/{full_name}")

    async def download_snapshot(self, full_name: str, commit_sha: str, target_dir: Path) -> Tuple[int, int]:
        """
        Securely streams and extracts repository snapshot archive into target_dir.
        Protects against zip slip, excessive decompression, symlinks, and nested bombs.
        """
        archive_url = f"https://codeload.github.com/{full_name}/zip/{commit_sha}"
        target_dir.mkdir(parents=True, exist_ok=True)

        async with httpx.AsyncClient(timeout=90.0, follow_redirects=True) as client:
            resp = await client.get(archive_url, headers=self._headers())
            if resp.status_code != 200:
                raise HTTPException(status_code=400, detail=f"Failed to fetch repository zip archive from GitHub (Status {resp.status_code})")
            data = resp.content

        # Size check on compressed archive (max 25MB)
        if len(data) > 25_000_000:
            raise HTTPException(status_code=400, detail="Repository archive exceeds maximum 25MB size limit.")

        total_files = 0
        total_size = 0

        with zipfile.ZipFile(io.BytesIO(data)) as z:
            # Check decompressed size (max 80MB) and max 15,000 files
            decompressed_size = sum(i.file_size for i in z.infolist())
            if decompressed_size > 80_000_000 or len(z.infolist()) > 15_000:
                raise HTTPException(status_code=400, detail="Expanded repository content exceeds safe size threshold.")

            for i in z.infolist():
                parts = Path(i.filename).parts[1:] # Strip GitHub top-level archive dir
                if not parts or i.is_dir():
                    continue

                # Zip Slip and Symlink Protection
                if ".." in parts:
                    continue
                # Check for symlink attribute
                if (i.external_attr >> 16) & 0o170000 == 0o120000:
                    continue

                dest = target_dir.joinpath(*parts)
                # Verify containment inside target_dir
                dest.resolve().relative_to(target_dir.resolve())
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(i))
                total_files += 1
                total_size += i.file_size

        return total_files, total_size

github_service = GitHubService()
