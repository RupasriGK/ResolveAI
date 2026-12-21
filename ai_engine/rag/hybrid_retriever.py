
"""
Hybrid Retrieval Engine for ITResolve.

Combines semantic search and BM25 keyword search
using Reciprocal Rank Fusion (RRF).

Includes in-memory BM25 index caching.
"""

import logging
import re
import threading

from rank_bm25 import BM25Okapi

from ai_engine.config import (
    RETRIEVAL_TOP_K,
    RETRIEVAL_MAX_DISTANCE,
)

from knowledge.services.embedding_service import generate_embeddings
from knowledge.services.vector_store import collection


logger = logging.getLogger(__name__)


# Retrieval configuration.
BM25_TOP_K = 10
SEMANTIC_TOP_K = 10
RRF_K = 60


# BM25 cache.
_cache_lock = threading.Lock()

_bm25_cache = {
    "signature": None,
    "chunks": [],
    "index": None,
}

def invalidate_bm25_cache():
    """
    Mark the cached BM25 index as outdated.

    The index will be rebuilt during the next retrieval.
    """

    with _cache_lock:
        _bm25_cache["signature"] = None
        _bm25_cache["chunks"] = []
        _bm25_cache["index"] = None

    logger.info(
        "BM25 cache invalidated. It will rebuild on the next search."
    )


def tokenize_text(text):
    """Tokenize text while preserving technical identifiers."""

    if not isinstance(text, str):
        return []

    return re.findall(
        r"[a-zA-Z0-9_]+(?:[-.][a-zA-Z0-9_]+)*",
        text.lower()
    )


def get_collection_signature():
    """
    Return the current ChromaDB collection size.

    Explicit invalidation handles content updates where
    the total chunk count remains unchanged.
    """

    return collection.count()
def get_all_knowledge_chunks():
    """Retrieve existing knowledge chunks from ChromaDB."""

    results = collection.get(
        include=["documents", "metadatas"]
    )

    documents = results.get("documents") or []
    metadatas = results.get("metadatas") or []
    ids = results.get("ids") or []

    knowledge_chunks = []

    for index, content in enumerate(documents):

        if not isinstance(content, str) or not content.strip():
            continue

        knowledge_chunks.append({
            "id": ids[index],
            "content": content,
            "metadata": (
                metadatas[index]
                if index < len(metadatas)
                else {}
            )
        })

    return knowledge_chunks


def get_bm25_index():
    """
    Return a cached BM25 index.

    Rebuild the index when the ChromaDB collection
    signature changes.
    """

    signature = get_collection_signature()

    with _cache_lock:

        if (
            _bm25_cache["signature"] == signature
            and _bm25_cache["index"] is not None
        ):
            logger.debug("Using cached BM25 index.")
            return _bm25_cache["chunks"], _bm25_cache["index"]

        logger.info("Building or refreshing BM25 index.")

        chunks = get_all_knowledge_chunks()

        if not chunks:
            _bm25_cache.update({
                "signature": signature,
                "chunks": [],
                "index": None,
            })
            return [], None

        tokenized_documents = [
            tokenize_text(chunk["content"])
            for chunk in chunks
        ]

        bm25 = BM25Okapi(tokenized_documents)

        _bm25_cache.update({
            "signature": signature,
            "chunks": chunks,
            "index": bm25,
        })

        logger.info(
            "BM25 index created with %s knowledge chunks.",
            len(chunks)
        )

        return chunks, bm25


def semantic_search(query, top_k=SEMANTIC_TOP_K):
    """Perform semantic retrieval using Voyage and ChromaDB."""

    total_chunks = collection.count()

    if total_chunks == 0:
        return []

    query_embedding = generate_embeddings(
        [query],
        input_type="query"
    )[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_chunks),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    semantic_results = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    ids = results.get("ids", [[]])[0]

    for index, content in enumerate(documents):

        distance = distances[index]

        if distance > RETRIEVAL_MAX_DISTANCE:
            continue

        semantic_results.append({
            "id": ids[index],
            "content": content,
            "metadata": metadatas[index],
            "distance": distance
        })

    return semantic_results


def keyword_search(query, chunks=None, top_k=BM25_TOP_K):
    """Perform BM25 keyword retrieval."""

    if chunks is None:
        chunks, bm25 = get_bm25_index()
    else:
        tokenized_documents = [
            tokenize_text(chunk["content"])
            for chunk in chunks
        ]

        if not tokenized_documents:
            return []

        bm25 = BM25Okapi(tokenized_documents)

    if bm25 is None or not chunks:
        return []

    tokenized_query = tokenize_text(query)

    if not tokenized_query:
        return []

    scores = bm25.get_scores(tokenized_query)

    ranked_indices = sorted(
        range(len(scores)),
        key=lambda index: scores[index],
        reverse=True
    )

    keyword_results = []

    for index in ranked_indices[:top_k]:

        score = float(scores[index])

        if score <= 0:
            continue

        chunk = chunks[index]

        keyword_results.append({
            "id": chunk["id"],
            "content": chunk["content"],
            "metadata": chunk["metadata"],
            "bm25_score": score
        })

    return keyword_results


def reciprocal_rank_fusion(
    semantic_results,
    keyword_results,
    k=RRF_K
):
    """Combine semantic and keyword results using RRF."""

    combined_results = {}

    for result_group, rank_type in [
        (semantic_results, "semantic_rank"),
        (keyword_results, "keyword_rank"),
    ]:

        for rank, result in enumerate(result_group, start=1):

            chunk_id = result["id"]

            if chunk_id not in combined_results:

                combined_results[chunk_id] = {
                    **result,
                    "rrf_score": 0.0,
                    "semantic_rank": None,
                    "keyword_rank": None,
                }

            combined_results[chunk_id]["rrf_score"] += (
                1 / (k + rank)
            )

            combined_results[chunk_id][rank_type] = rank

    return sorted(
        combined_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )


def hybrid_retrieve(query, top_k=RETRIEVAL_TOP_K):
    """Perform cached hybrid retrieval."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError("top_k must be a positive integer.")

    query = query.strip()

    # Load cached BM25 index.
    chunks, bm25 = get_bm25_index()

    if not chunks:
        logger.warning("Knowledge Base contains no stored chunks.")
        return []

    logger.info(
        "Starting hybrid retrieval over %s knowledge chunks.",
        len(chunks)
    )

    # Semantic retrieval.
    semantic_results = semantic_search(query)

    # Keyword retrieval using cached BM25.
    keyword_results = keyword_search(
        query,
        chunks=chunks,
        top_k=BM25_TOP_K
    )

    # Combine rankings.
    combined_results = reciprocal_rank_fusion(
        semantic_results,
        keyword_results
    )

    final_results = combined_results[:top_k]

    logger.info(
        "Hybrid retrieval completed. "
        "Semantic: %s, Keyword: %s, Combined: %s",
        len(semantic_results),
        len(keyword_results),
        len(final_results)
    )

    return final_results
