import os,json,math
from storage import connection,execute,owner,URL
from services import chunks,vector
MODEL=os.getenv('EMBEDDING_MODEL','hash-384')
_encoder=None
def embed(text):
    global _encoder
    if MODEL=='hash-384': return vector(text)+[0.0]*128
    if _encoder is None:
        from sentence_transformers import SentenceTransformer
        _encoder=SentenceTransformer(MODEL,trust_remote_code=False)
    result=_encoder.encode(text,normalize_embeddings=True).tolist()
    if len(result)!=384: raise ValueError('Embedding model must have 384 dimensions')
    return result
def index(root,repo_id):
    with connection() as c:
        execute(c,'DELETE FROM code_chunks WHERE owner=? AND repo_id=? AND model=?',(owner.get(),repo_id,MODEL))
        for i,item in enumerate(chunks(root)):
            if i>=3000: break
            v=json.dumps(embed(item['text']))
            execute(c,'INSERT INTO code_chunks VALUES (?,?,?,?,?,?,'+('?::vector' if URL else '?')+')',(owner.get(),repo_id,item['path'],item['line'],item['text'],MODEL,v))
def search(repo_id,query,k=5):
    q=embed(query)
    with connection() as c:
        if URL:
            rows=execute(c,'SELECT path,line,content FROM code_chunks WHERE owner=? AND repo_id=? AND model=? ORDER BY embedding <=> ?::vector LIMIT ?',(owner.get(),repo_id,MODEL,json.dumps(q),k)).fetchall()
        else:
            rows=execute(c,'SELECT path,line,content,embedding FROM code_chunks WHERE owner=? AND repo_id=? AND model=?',(owner.get(),repo_id,MODEL)).fetchall()
            rows=sorted(rows,key=lambda r:sum(a*b for a,b in zip(q,json.loads(r[3]))),reverse=True)[:k]
    return [dict(path=r[0],line=r[1],text=r[2]) for r in rows]
