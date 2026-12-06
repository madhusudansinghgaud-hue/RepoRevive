import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.tasks.celery_app import celery_app

client = TestClient(app)

def test_celery_app_configuration():
    assert celery_app.conf.task_time_limit == 600
    assert celery_app.conf.task_serializer == "json"
    assert celery_app.conf.timezone == "UTC"

def test_worker_health_endpoint():
    res = client.get("/api/v1/worker/health")
    assert res.status_code == 200
    data = res.json()
    assert "worker_available" in data
    assert "celery_broker" in data
