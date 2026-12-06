import os,json,uuid,sqlite3,contextvars,hashlib,secrets,hmac
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(os.getenv('DATA_DIR','data')).resolve(); ROOT.mkdir(parents=True,exist_ok=True)
URL=os.getenv('DATABASE_URL'); owner=contextvars.ContextVar('owner',default='local')
@contextmanager
def connection():
    if URL:
        import psycopg
        with psycopg.connect(URL) as c: yield c
    else:
        with sqlite3.connect(ROOT/'state-v3.db',timeout=30) as c: yield c
def execute(c,sql,args=()): return c.execute(sql.replace('?','%s') if URL else sql,args)
def init():
    with connection() as c:
        for table in ('repo','analysis','proposal','job'):
            c.execute(f'CREATE TABLE IF NOT EXISTS {table} (id TEXT PRIMARY KEY, owner TEXT NOT NULL, parent_id TEXT, body TEXT NOT NULL)')
            c.execute(f'CREATE INDEX IF NOT EXISTS {table}_owner ON {table}(owner,parent_id)')
        c.execute('CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires BIGINT NOT NULL)')
        if URL: c.execute('CREATE EXTENSION IF NOT EXISTS vector')
        c.execute('CREATE TABLE IF NOT EXISTS code_chunks (owner TEXT NOT NULL, repo_id TEXT NOT NULL, path TEXT NOT NULL, line INTEGER NOT NULL, content TEXT NOT NULL, model TEXT NOT NULL, embedding '+('vector(384)' if URL else 'TEXT')+', PRIMARY KEY(owner,repo_id,path,line,model))')
def table(kind):
    if kind not in ('repo','analysis','proposal','job'): raise ValueError('Unknown record kind')
    return kind
def save(kind,body):
    t=table(kind); body.setdefault('id',uuid.uuid4().hex)
    with connection() as c:
        execute(c,f'INSERT INTO {t} (id,owner,parent_id,body) VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body WHERE {t}.owner=excluded.owner',(body['id'],owner.get(),body.get('repository_id'),json.dumps(body)))
    return body
def load(kind,id):
    with connection() as c: row=execute(c,f'SELECT body FROM {table(kind)} WHERE id=? AND owner=?',(id,owner.get())).fetchone()
    return json.loads(row[0]) if row else None
def listing(kind):
    with connection() as c: return [json.loads(r[0]) for r in execute(c,f'SELECT body FROM {table(kind)} WHERE owner=?',(owner.get(),)).fetchall()]
def password_hash(password,salt): return hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def register(email,password):
    salt=secrets.token_hex(16); uid=uuid.uuid4().hex
    with connection() as c: execute(c,'INSERT INTO users VALUES (?,?,?)',(uid,email.lower(),salt+':'+password_hash(password,salt)))
def login(email,password):
    import time
    with connection() as c:
        row=execute(c,'SELECT id,password FROM users WHERE email=?',(email.lower(),)).fetchone()
        if not row: return None
        salt,expected=row[1].split(':'); actual=password_hash(password,salt)
        if not hmac.compare_digest(actual,expected): return None
        token=secrets.token_urlsafe(32); execute(c,'INSERT INTO sessions VALUES (?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),row[0],int(time.time())+86400)); return token
def session(token):
    import time
    with connection() as c: row=execute(c,'SELECT user_id FROM sessions WHERE token=? AND expires>?',(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
    return row[0] if row else None
