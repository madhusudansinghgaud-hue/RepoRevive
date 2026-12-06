import os
from celery import Celery
from app.config import settings

celery_app = Celery(
    "reporevive",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600, # 10 minutes max per task
    task_soft_time_limit=540,
    worker_prefetch_multiplier=1,
    task_acks_late=True
)
