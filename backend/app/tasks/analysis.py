import asyncio
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import select, update
from app.tasks.celery_app import celery_app
from app.config import settings
from app.database import AsyncSessionLocal
from app.models import AnalysisJob, Finding, Repository
from app.analyzers import scan_repository
from app.ai.retrieval import index_repository_chunks

@celery_app.task(bind=True, max_retries=2, default_retry_delay=10)
def async_analyze_repository(self, job_id: str, repo_id: str, user_id: str):
    """Celery background worker task for repository analysis and embedding generation."""
    async def _run():
        async with AsyncSessionLocal() as db:
            try:
                # Update job to running
                await db.execute(
                    update(AnalysisJob)
                    .where(AnalysisJob.id == job_id)
                    .values(status="running", progress=25)
                )
                await db.commit()

                snapshot_path = settings.DATA_DIR / repo_id / "snapshot"
                scan_result = scan_repository(snapshot_path)

                # Save findings
                findings_to_save = [
                    Finding(
                        analysis_job_id=job_id,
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
                    for f in scan_result["findings"]
                ]
                db.add_all(findings_to_save)

                # Update progress
                await db.execute(
                    update(AnalysisJob)
                    .where(AnalysisJob.id == job_id)
                    .values(
                        paths=scan_result["paths"],
                        languages=scan_result["languages"],
                        coverage=scan_result["coverage"],
                        progress=75
                    )
                )
                await db.commit()

                # Index embeddings
                await index_repository_chunks(db, repo_id, snapshot_path)

                # Mark completed
                await db.execute(
                    update(AnalysisJob)
                    .where(AnalysisJob.id == job_id)
                    .values(
                        status="completed",
                        progress=100,
                        completed_at=datetime.now(timezone.utc)
                    )
                )
                await db.commit()
                return {"status": "completed", "job_id": job_id}
            except Exception as e:
                await db.execute(
                    update(AnalysisJob)
                    .where(AnalysisJob.id == job_id)
                    .values(status="failed", error_message=str(e))
                )
                await db.commit()
                raise e

    return asyncio.run(_run())
