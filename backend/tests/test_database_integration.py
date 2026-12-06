import pytest
import asyncio
import os
from sqlalchemy import select
from app.database import AsyncSessionLocal, init_db
from app.models import User, Repository, EnhancementProposal, Finding, AnalysisJob, AuditLog

def test_database_models_and_relations():
    async def _run():
        await init_db()
        async with AsyncSessionLocal() as db:
            # Create unique user
            unique_email = f"db_test_{os.urandom(6).hex()}@reporevive.org"
            user = User(
                email=unique_email,
                password_hash="hashed_pw"
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)

            assert user.id is not None
            assert user.is_active is True

            # Create repository
            repo = Repository(
                owner_id=user.id,
                name="db_test_owner/repo",
                url="https://github.com/db_test_owner/repo",
                sha="sha_value_123456",
                risk_score=35,
                risk_details={"category": "Low"},
                meta_info={"test": True}
            )
            db.add(repo)
            await db.commit()
            await db.refresh(repo)

            assert repo.id is not None
            assert repo.owner_id == user.id

            # Create analysis job
            job = AnalysisJob(
                repository_id=repo.id,
                user_id=user.id,
                status="completed",
                progress=100
            )
            db.add(job)
            await db.commit()
            await db.refresh(job)

            # Create finding
            finding = Finding(
                analysis_job_id=job.id,
                path="main.py",
                line=10,
                rule="bare-except",
                severity="high",
                evidence="except:"
            )
            db.add(finding)
            await db.commit()

            # Query and verify
            res = await db.execute(select(Finding).where(Finding.analysis_job_id == job.id))
            stored_finding = res.scalar_one()
            assert stored_finding.rule == "bare-except"
            assert stored_finding.severity == "high"

    asyncio.run(_run())
