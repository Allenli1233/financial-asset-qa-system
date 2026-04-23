"""
RAG (Retrieval-Augmented Generation) service.
Loads documents from knowledge_base/, chunks and embeds them,
then retrieves relevant chunks for any knowledge-type query.
"""
import os
import pickle
from pathlib import Path
from typing import Optional

import numpy as np
from sentence_transformers import SentenceTransformer
import faiss

from app.config import get_settings

KB_DIR = Path(__file__).parent.parent / "knowledge_base"
INDEX_CACHE = Path(__file__).parent.parent / ".rag_cache"

_model: Optional[SentenceTransformer] = None
_index: Optional[faiss.IndexFlatL2] = None
_chunks: list[dict] = []  # [{text, source, chunk_id}]


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        settings = get_settings()
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def _chunk_text(text: str, source: str, chunk_size: int = 400, overlap: int = 80) -> list[dict]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    i = 0
    chunk_id = 0
    while i < len(words):
        chunk_words = words[i: i + chunk_size]
        chunks.append({
            "text": " ".join(chunk_words),
            "source": source,
            "chunk_id": chunk_id,
        })
        i += chunk_size - overlap
        chunk_id += 1
    return chunks


def build_index(force_rebuild: bool = False) -> None:
    """Load all .txt/.md files from knowledge_base and build FAISS index."""
    global _index, _chunks

    # parents=True handles any missing intermediate dirs; exist_ok avoids races
    INDEX_CACHE.mkdir(parents=True, exist_ok=True)
    index_path = INDEX_CACHE / "index.faiss"
    chunks_path = INDEX_CACHE / "chunks.pkl"

    if not force_rebuild and index_path.exists() and chunks_path.exists():
        # Use serialize/deserialize so Python handles file I/O — avoids FAISS
        # C++ layer choking on Unicode paths (e.g. Chinese directory names on Windows).
        raw = np.frombuffer(index_path.read_bytes(), dtype=np.uint8)
        _index = faiss.deserialize_index(raw)
        with open(chunks_path, "rb") as f:
            _chunks = pickle.load(f)
        return

    docs = []
    for ext in ("*.txt", "*.md"):
        for fp in KB_DIR.glob(ext):
            text = fp.read_text(encoding="utf-8")
            docs.append((fp.name, text))

    all_chunks = []
    for source, text in docs:
        all_chunks.extend(_chunk_text(text, source))

    if not all_chunks:
        _chunks = []
        _index = None
        return

    model = _get_model()
    texts = [c["text"] for c in all_chunks]
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    embeddings = np.array(embeddings, dtype="float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  # inner product == cosine similarity on normalized vecs
    index.add(embeddings)

    # Write via Python file I/O (not faiss.write_index) to support Unicode paths on Windows
    index_path.write_bytes(faiss.serialize_index(index).tobytes())
    with open(chunks_path, "wb") as f:
        pickle.dump(all_chunks, f)

    _index = index
    _chunks = all_chunks


def retrieve(query: str, top_k: int = 4) -> list[dict]:
    """Return top_k most relevant chunks for a query."""
    global _index, _chunks

    if _index is None or not _chunks:
        build_index()

    if _index is None:
        return []

    model = _get_model()
    q_emb = model.encode([query], normalize_embeddings=True)
    q_emb = np.array(q_emb, dtype="float32")

    scores, indices = _index.search(q_emb, top_k)
    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < len(_chunks):
            chunk = dict(_chunks[idx])
            chunk["score"] = float(score)
            results.append(chunk)
    return results


def format_context(chunks: list[dict]) -> str:
    """Format retrieved chunks into a context string for the LLM."""
    parts = []
    for i, c in enumerate(chunks, 1):
        parts.append(f"[来源 {i}: {c['source']}]\n{c['text']}")
    return "\n\n---\n\n".join(parts)
