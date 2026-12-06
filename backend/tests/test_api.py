import os,tempfile
os.environ['DATA_DIR']=tempfile.mkdtemp()
from fastapi.testclient import TestClient
from main import app
from storage import owner,save
from semantic import index,search
from pathlib import Path

def test_auth_and_isolation():
 c=TestClient(app); assert c.get('/api/v1/repositories').status_code==401
 headers=[]
 for email in ('one@example.com','two@example.com'):
  body={'email':email,'password':'long-test-password'}
  assert c.post('/api/v1/auth/register',json=body).status_code==200
  headers.append({'Authorization':'Bearer '+c.post('/api/v1/auth/login',json=body).json()['token']})
 from storage import session
 marker=owner.set(session(headers[0]['Authorization'][7:]))
 try: repo=save('repo',{'name':'fixture'})
 finally: owner.reset(marker)
 assert c.get('/api/v1/repositories/'+repo['id'],headers=headers[0]).status_code==200
 assert c.get('/api/v1/repositories/'+repo['id'],headers=headers[1]).status_code==404

def test_persistent_retrieval(tmp_path):
 (tmp_path/'sample.py').write_text('def calculate_total(): return 42')
 index(tmp_path,'fixture'); assert search('fixture','calculate_total')[0]['path']=='sample.py'
