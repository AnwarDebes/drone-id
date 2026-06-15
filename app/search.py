"""ChromaDB integration for semantic search.

Design goals:
  * Production default is a MULTILINGUAL embedding model (sentence-transformers),
    so descriptions and queries in other languages still embed sensibly.
  * The whole feature degrades gracefully: if ``chromadb`` (or the chosen
    embedding backend) is not installed or the server is unreachable, the rest
    of the API keeps working and /search/describe returns 503 with a reason.
  * An offline, dependency-free ``hash`` backend exists for CI/tests so the
    index+query path can be exercised without downloading a model.
"""

from __future__ import annotations

import hashlib
import math
from functools import lru_cache

from app.config import settings
from app.text import build_document, build_metadata


# --------------------------------------------------------------------------- #
# Offline deterministic embedding (token hashing). Not for production quality,
# but real cosine geometry: documents sharing tokens land close together.
# --------------------------------------------------------------------------- #
def _hash_embed(text: str, dim: int = 384) -> list[float]:
    vec = [0.0] * dim
    for token in "".join(c.lower() if c.isalnum() else " " for c in text).split():
        h = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


def _build_embedding_function(backend: str, model_name: str):
    """Return a Chroma-compatible embedding function for the chosen backend."""
    from chromadb import Documents, EmbeddingFunction, Embeddings  # type: ignore

    if backend == "hash":
        class HashEmbeddingFunction(EmbeddingFunction):
            def __call__(self, input: Documents) -> Embeddings:  # noqa: A002 (chroma's name)
                return [_hash_embed(t) for t in input]

            @staticmethod
            def name() -> str:
                return "hash-md5-384"

        return HashEmbeddingFunction()

    from chromadb.utils import embedding_functions as ef

    if backend == "default":
        return ef.DefaultEmbeddingFunction()
    if backend == "sentence_transformers":
        return ef.SentenceTransformerEmbeddingFunction(model_name=model_name)
    raise ValueError(f"Unknown embedding backend: {backend}")


class SemanticSearch:
    """Thin wrapper over a Chroma collection. Construct once and reuse."""

    def __init__(
        self,
        mode: str | None = None,
        path: str | None = None,
        host: str | None = None,
        port: int | None = None,
        collection: str | None = None,
        backend: str | None = None,
        model: str | None = None,
    ):
        self.mode = mode or settings.chroma_mode
        self.path = path or settings.chroma_path
        self.host = host or settings.chroma_host
        self.port = port or settings.chroma_port
        self.collection_name = collection or settings.chroma_collection
        self.backend = backend or settings.embedding_backend
        self.model = model or settings.embedding_model

        self.available = False
        self.reason = ""
        self._collection = None
        self._init()

    def _init(self) -> None:
        try:
            import chromadb
        except Exception as exc:  # pragma: no cover - import guard
            self.reason = f"chromadb not installed: {exc}. Install with: pip install -r requirements-semantic.txt"
            return
        try:
            if self.mode == "memory":
                client = chromadb.EphemeralClient()
            elif self.mode == "http":
                client = chromadb.HttpClient(host=self.host, port=self.port)
            else:
                client = chromadb.PersistentClient(path=self.path)

            embed_fn = _build_embedding_function(self.backend, self.model)
            try:
                self._collection = client.get_or_create_collection(
                    name=self.collection_name,
                    embedding_function=embed_fn,
                    metadata={"hnsw:space": "cosine"},
                )
            except Exception:
                # Older/newer servers may reject the metadata hint; retry without it.
                self._collection = client.get_or_create_collection(
                    name=self.collection_name, embedding_function=embed_fn
                )
            self.available = True
        except Exception as exc:
            self.reason = f"chroma init failed (backend={self.backend}, mode={self.mode}): {exc}"

    # -- indexing -------------------------------------------------------------
    def index(self, drone) -> None:
        if not self.available:
            return
        self._collection.upsert(
            ids=[drone.id],
            documents=[build_document(drone)],
            metadatas=[build_metadata(drone)],
        )

    def index_many(self, drones) -> int:
        if not self.available or not drones:
            return 0
        self._collection.upsert(
            ids=[d.id for d in drones],
            documents=[build_document(d) for d in drones],
            metadatas=[build_metadata(d) for d in drones],
        )
        return len(drones)

    def delete(self, drone_id: str) -> None:
        if not self.available:
            return
        self._collection.delete(ids=[drone_id])

    def count(self) -> int:
        return self._collection.count() if self.available else 0

    def reset(self) -> None:
        """Drop and recreate the collection (used by `seed --reset`)."""
        if not self.available:
            return
        ids = self._collection.get().get("ids") or []
        if ids:
            self._collection.delete(ids=ids)

    # -- querying -------------------------------------------------------------
    def query(self, text: str, n: int = 10, where: dict | None = None):
        """Return list of (id, distance, metadata) ordered closest first."""
        if not self.available:
            return []
        kwargs = {"query_texts": [text], "n_results": n}
        if where:
            kwargs["where"] = where if len(where) == 1 else {"$and": [{k: v} for k, v in where.items()]}
        res = self._collection.query(**kwargs)
        ids = (res.get("ids") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        out = []
        for i, _id in enumerate(ids):
            dist = dists[i] if i < len(dists) else None
            meta = metas[i] if i < len(metas) else {}
            out.append((_id, dist, meta))
        return out


@lru_cache
def get_semantic() -> SemanticSearch:
    return SemanticSearch()
