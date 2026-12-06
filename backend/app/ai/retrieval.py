import json
import math
from pathlib import Path
from typing import List, Dict, Any, Optional
from sqlalchemy import select, delete, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import CodeChunk, Repository
from app.ai.embeddings import get_embedding_model, BaseEmbeddingModel
from app.ai.chunking import chunk_code_file
from app.analyzers import EXCLUDED_DIRS

SAFE_CODE_EXTS = {
    '.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.go', '.rs',
    '.c', '.cpp', '.h', '.hpp', '.cs', '.rb', '.php', '.sql', '.sh'
}

async def index_repository_chunks(
    db: AsyncSession,
    repository_id: str,
    root_path: Path,
    model_name: Optional[str] = None
) -> int:
    """Chunks all safe source code files in repository and stores vectors persistently."""
    embedder = get_embedding_model(model_name)
    
    # Clean previous chunks for this repo and model
    await db.execute(
        delete(CodeChunk).where(
            CodeChunk.repository_id == repository_id,
            CodeChunk.model == embedder.model_name
        )
    )

    total_chunks = 0
    new_chunks = []

    for file_path in sorted(root_path.rglob('*')):
        if not file_path.is_file() or file_path.is_symlink():
            continue
        rel = file_path.relative_to(root_path)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if file_path.suffix.lower() not in SAFE_CODE_EXTS:
            continue
        try:
            if file_path.stat().st_size > 150_000:
                continue
            content = file_path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        file_chunks = chunk_code_file(file_path, root_path, content)
        for c in file_chunks:
            if total_chunks >= 2000:
                break
            vec = embedder.embed(c.content)
            new_chunks.append(CodeChunk(
                repository_id=repository_id,
                path=c.path,
                line=c.line,
                end_line=c.end_line,
                chunk_type=c.chunk_type,
                chunk_name=c.chunk_name,
                content=c.content,
                model=embedder.model_name,
                embedding_json=json.dumps(vec)
            ))
            total_chunks += 1
        if total_chunks >= 2000:
            break

    if new_chunks:
        db.add_all(new_chunks)
        await db.commit()

    return total_chunks

def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1)) or 1.0
    norm2 = math.sqrt(sum(b * b for b in v2)) or 1.0
    return dot / (norm1 * norm2)

def keyword_overlap_score(query: str, text: str) -> float:
    import re
    q_tokens = set(re.findall(r'[a-zA-Z0-9_]{3,}', query.lower()))
    if not q_tokens:
        return 0.0
    doc_tokens = set(re.findall(r'[a-zA-Z0-9_]{3,}', text.lower()))
    overlap = len(q_tokens.intersection(doc_tokens))
    return overlap / len(q_tokens)

async def hybrid_search(
    db: AsyncSession,
    repository_id: str,
    query: str,
    k: int = 5,
    model_name: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Combines semantic vector search and keyword token matching using Reciprocal Rank Fusion (RRF)."""
    embedder = get_embedding_model(model_name)
    q_vec = embedder.embed(query)

    # Fetch stored chunks for this repository
    stmt = select(CodeChunk).where(
        CodeChunk.repository_id == repository_id,
        CodeChunk.model == embedder.model_name
    )
    result = await db.execute(stmt)
    chunks = result.scalars().all()
    if not chunks:
        return []

    # 1. Semantic ranking
    semantic_ranked = []
    for c in chunks:
        if c.embedding_json:
            c_vec = json.loads(c.embedding_json)
            sim = cosine_similarity(q_vec, c_vec)
            semantic_ranked.append((sim, c))
    semantic_ranked.sort(key=lambda x: x[0], reverse=True)

    # 2. Keyword ranking
    keyword_ranked = []
    for c in chunks:
        kw_score = keyword_overlap_score(query, c.content)
        keyword_ranked.append((kw_score, c))
    keyword_ranked.sort(key=lambda x: x[0], reverse=True)

    # 3. Reciprocal Rank Fusion (RRF)
    # RRF score = 1 / (60 + rank_sem) + 1 / (60 + rank_kw)
    rrf_scores: Dict[str, float] = {}
    chunk_map: Dict[str, CodeChunk] = {}

    for rank, (_, c) in enumerate(semantic_ranked[:50]):
        chunk_map[c.id] = c
        rrf_scores[c.id] = rrf_scores.get(c.id, 0.0) + (1.0 / (60.0 + rank))

    for rank, (_, c) in enumerate(keyword_ranked[:50]):
        chunk_map[c.id] = c
        rrf_scores[c.id] = rrf_scores.get(c.id, 0.0) + (1.0 / (60.0 + rank))

    sorted_by_rrf = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:k]

    return [
        {
            "path": chunk_map[cid].path,
            "line": chunk_map[cid].line,
            "end_line": chunk_map[cid].end_line,
            "chunk_type": chunk_map[cid].chunk_type,
            "chunk_name": chunk_map[cid].chunk_name,
            "content": chunk_map[cid].content,
            "score": score
        }
        for cid, score in sorted_by_rrf
    ]
