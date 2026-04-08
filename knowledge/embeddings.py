"""Embedding and FAISS index management for clinical knowledge RAG."""

import json
import logging
from pathlib import Path

import faiss
import numpy as np

logger = logging.getLogger("auscultai.rag")

INDEX_DIR = Path(__file__).parent / "faiss_index"
INDEX_PATH = INDEX_DIR / "index.faiss"
DOCSTORE_PATH = INDEX_DIR / "docstore.json"

# Module-level singleton — loaded once on first call
_index: faiss.IndexFlatIP | None = None
_documents: list[dict] | None = None


_client = None


def _get_client():
    """Get Google GenAI client for embeddings."""
    global _client
    if _client is not None:
        return _client

    import os
    from dotenv import load_dotenv
    from google import genai

    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in .env or environment")

    _client = genai.Client(api_key=api_key)
    return _client


def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> np.ndarray:
    """Embed a list of texts using Gemini gemini-embedding-001.

    Args:
        texts: list of strings to embed
        task_type: "RETRIEVAL_DOCUMENT" for indexing, "RETRIEVAL_QUERY" for search

    Returns:
        numpy array of shape (len(texts), 768)
    """
    client = _get_client()

    all_embeddings = []
    batch_size = 100

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        result = client.models.embed_content(
            model="gemini-embedding-001",
            contents=batch,
            config={"task_type": task_type},
        )
        for emb in result.embeddings:
            all_embeddings.append(emb.values)
        logger.info("Embedded batch %d-%d of %d", i, i + len(batch), len(texts))

    return np.array(all_embeddings, dtype=np.float32)


def embed_query(text: str) -> np.ndarray:
    """Embed a single query text for retrieval."""
    return embed_texts([text], task_type="RETRIEVAL_QUERY")


def build_index(documents: list[dict]) -> tuple[faiss.IndexFlatIP, list[dict]]:
    """Build a FAISS index from clinical knowledge documents.

    Each document must have 'id', 'title', 'content', and 'source' keys.
    The 'content' field is what gets embedded.

    Returns (faiss_index, documents_list)
    """
    texts = [doc["content"] for doc in documents]
    logger.info("Embedding %d documents...", len(texts))

    embeddings = embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")

    # Normalize for cosine similarity via inner product
    faiss.normalize_L2(embeddings)

    # Build flat inner-product index (exact search, fine for <1000 docs)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    logger.info(
        "Built FAISS index: %d vectors, %d dimensions, %.1f KB",
        index.ntotal, dimension, embeddings.nbytes / 1024,
    )

    return index, documents


def save_index(index: faiss.IndexFlatIP, documents: list[dict]) -> None:
    """Save FAISS index and document metadata to disk."""
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    faiss.write_index(index, str(INDEX_PATH))

    with open(DOCSTORE_PATH, "w") as f:
        json.dump(documents, f, indent=2)

    logger.info("Saved index to %s (%d docs)", INDEX_DIR, len(documents))


def load_index() -> tuple[faiss.IndexFlatIP, list[dict]]:
    """Load FAISS index and document metadata from disk.

    Returns cached singleton after first load.
    """
    global _index, _documents

    if _index is not None and _documents is not None:
        return _index, _documents

    if not INDEX_PATH.exists() or not DOCSTORE_PATH.exists():
        raise FileNotFoundError(
            f"FAISS index not found at {INDEX_DIR}. "
            "Run 'python -m knowledge.build_index' to build it."
        )

    _index = faiss.read_index(str(INDEX_PATH))

    with open(DOCSTORE_PATH) as f:
        _documents = json.load(f)

    logger.info("Loaded FAISS index: %d vectors, %d documents", _index.ntotal, len(_documents))
    return _index, _documents


def search(query: str, top_k: int = 8, threshold: float = 0.3) -> list[dict]:
    """Search the FAISS index for documents relevant to a query.

    Returns list of documents with added 'score' field, sorted by relevance.
    """
    index, documents = load_index()

    query_embedding = embed_query(query)
    faiss.normalize_L2(query_embedding)

    scores, indices = index.search(query_embedding, min(top_k, index.ntotal))

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or score < threshold:
            continue
        doc = {**documents[idx], "score": float(score)}
        results.append(doc)

    return results
