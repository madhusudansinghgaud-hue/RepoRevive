import os
import re
import math
import hashlib
from abc import ABC, abstractmethod
from collections import Counter
from typing import List, Optional
from app.config import settings

class BaseEmbeddingModel(ABC):
    @property
    @abstractmethod
    def dimension(self) -> int:
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        pass

    @abstractmethod
    def embed(self, text: str) -> List[float]:
        pass

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(t) for t in texts]

class HashEmbeddingModel(BaseEmbeddingModel):
    """
    Offline deterministic token hash embedding model.
    Clearly labeled as non-semantic offline fallback.
    Produces a normalized 384-dimensional vector.
    """
    @property
    def dimension(self) -> int:
        return 384

    @property
    def model_name(self) -> str:
        return "hash-384-offline-nonsemantic"

    def embed(self, text: str) -> List[float]:
        v = [0.0] * 384
        tokens = Counter(re.findall(r'[A-Za-z_][A-Za-z0-9_]*', text.lower()))
        for token, count in tokens.items():
            h = int(hashlib.sha256(token.encode()).hexdigest(), 16)
            idx = h % 384
            sign = 1.0 if (h & 256) else -1.0
            v[idx] += sign * math.log1p(count)
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

class SentenceTransformerEmbeddingModel(BaseEmbeddingModel):
    """
    Pretrained semantic transformer embedding model (all-MiniLM-L6-v2 by default).
    Produces genuine 384-dimensional dense semantic vectors.
    """
    def __init__(self, model_identifier: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self._model_identifier = model_identifier
        self._encoder = None

    @property
    def dimension(self) -> int:
        return 384

    @property
    def model_name(self) -> str:
        return self._model_identifier

    def _get_encoder(self):
        if self._encoder is None:
            from sentence_transformers import SentenceTransformer
            self._encoder = SentenceTransformer(self._model_identifier, trust_remote_code=False)
        return self._encoder

    def embed(self, text: str) -> List[float]:
        encoder = self._get_encoder()
        res = encoder.encode(text, normalize_embeddings=True)
        return res.tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        encoder = self._get_encoder()
        res = encoder.encode(texts, normalize_embeddings=True)
        return res.tolist()

_embedding_instance: Optional[BaseEmbeddingModel] = None

def get_embedding_model(model_name: Optional[str] = None) -> BaseEmbeddingModel:
    global _embedding_instance
    target = model_name or settings.EMBEDDING_MODEL
    if _embedding_instance is not None and _embedding_instance.model_name == target:
        return _embedding_instance

    if target.startswith("sentence-transformers") or target == "semantic":
        model_id = target if target.startswith("sentence-transformers") else "sentence-transformers/all-MiniLM-L6-v2"
        _embedding_instance = SentenceTransformerEmbeddingModel(model_id)
    else:
        _embedding_instance = HashEmbeddingModel()
    return _embedding_instance
