import os, json, re, math, hashlib, shutil, tempfile, subprocess
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

def risk(meta):
    try: days=(datetime.now(timezone.utc)-datetime.fromisoformat(meta['pushed_at'].replace('Z','+00:00'))).days
    except (KeyError,ValueError,TypeError): days=0
    return {'score':round(75*min(max(days,0)/365,1)+25*bool(meta.get('archived'))),'days_since_push':days,'note':'Heuristic, not proof of abandonment'}

LANG={'.py':'Python','.js':'JavaScript','.jsx':'JavaScript','.ts':'TypeScript','.tsx':'TypeScript','.java':'Java','.go':'Go','.rs':'Rust','.c':'C','.cpp':'C++','.cs':'C#','.rb':'Ruby','.php':'PHP','.swift':'Swift','.kt':'Kotlin'}
EXCLUDED={'node_modules','vendor','.git','.venv','dist','build'}
def safe_source(p,root):
    return p.suffix in LANG and not EXCLUDED.intersection(p.relative_to(root).parts) and p.stat().st_size<=50000 and not p.is_symlink()
def vector(text):
    v=[0.0]*256
    for token,n in Counter(re.findall(r'[A-Za-z_][A-Za-z_0-9]*',text.lower())).items():
        h=int(hashlib.sha256(token.encode()).hexdigest(),16); v[h%256]+= (1 if h&256 else -1)*math.log1p(n)
    norm=math.sqrt(sum(x*x for x in v)) or 1
    return [x/norm for x in v]
def chunks(root):
    for p in sorted(root.rglob('*')):
        if not p.is_file() or not safe_source(p,root): continue
        try: lines=p.read_text().splitlines()
        except UnicodeError: continue
        for i in range(0,len(lines),60):
            s='\n'.join(lines[i:i+60]); yield {'path':str(p.relative_to(root)),'line':i+1,'text':s,'vector':vector(s)}
def retrieve(root,query,k=5):
    q=vector(query); ranked=[]
    for c in chunks(root):
        score=sum(a*b for a,b in zip(q,c.pop('vector'))); ranked.append((score,c))
    return [c for _,c in sorted(ranked,key=lambda x:x[0],reverse=True)[:k]]
def generic_findings(p,root):
    if not safe_source(p,root): return []
    try: lines=p.read_text().splitlines()
    except UnicodeError: return []
    out=[]
    for i,line in enumerate(lines,1):
        if re.match(r'^\s*(#|//|/\*|\*)\s*(TODO|FIXME)\b',line,re.I): out.append({'path':str(p.relative_to(root)),'line':i,'rule':'unfinished-marker','severity':'low','evidence':line.strip()[:200]})
    return out

def docker_check(root,language):
    image=os.getenv('PYTHON_TEST_IMAGE','python:3.12-slim') if language=='Python' else os.getenv('NODE_TEST_IMAGE','node:22-slim')
    if not shutil.which('docker'): return {'status':'unavailable','log':'Docker not installed'}
    if language=='Python': command=['python','-m','unittest','discover','-v']
    else: command=['node','--test']
    name='reporevive-'+os.urandom(8).hex()
    args=['docker','run','--name',name,'--rm','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=64','--memory=256m','--cpus=0.5','--user=65534:65534','--tmpfs=/tmp:rw,noexec,nosuid,size=32m','-e','PYTHONDONTWRITEBYTECODE=1','-v',str(root)+':/work:ro','-w','/work',image,*command]
    try:
        with tempfile.TemporaryFile() as log:
            p=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=60); log.seek(0); output=log.read(16000).decode(errors='replace')
        return {'status':'passed' if p.returncode==0 and not re.search(r'Ran 0 tests|# tests 0',output) else 'failed','log':output,'exit_code':p.returncode}
    except (OSError,subprocess.TimeoutExpired): return {'status':'unavailable','log':'Docker execution failed or timed out'}
    finally:
        try: subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=10)
        except (OSError,subprocess.TimeoutExpired): pass
