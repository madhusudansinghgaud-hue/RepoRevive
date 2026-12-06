import os
from celery import Celery
from storage import owner,save,load
celery=Celery('reporevive',broker=os.getenv('REDIS_URL','redis://localhost:6379/0'))
@celery.task
def analyze_job(uid,job_id,repo_id):
    marker=owner.set(uid)
    try:
        from main import analyze
        job=load('job',job_id); job['status']='running'; save('job',job)
        try: job.update(status='succeeded',result=analyze(repo_id))
        except Exception as exc: job.update(status='failed',error=str(exc))
        save('job',job)
    finally: owner.reset(marker)
