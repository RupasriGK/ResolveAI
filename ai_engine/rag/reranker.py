
"""
Reranking Module for ITResolve.

Uses Voyage AI reranking to improve the ordering
of candidates retrieved by the hybrid search engine.
"""

import logging

import voyageai
from django.conf import settings

logger = logging.getLogger(__name__)

# Reranking configuration.
RERANK_MODEL = "rerank-3-lite"
DEFAULT_TOP_K = 5
MAX_CANDIDATES = 20

# Initialize Voyage client.
client = voyageai.Client(
    api_key=settings.VOYAGE_API_KEY
)


def rerank_candidates(query, candidates, top_k=DEFAULT_TOP_K):
    """
    Rerank hybrid retrieval candidates using Voyage AI.

    Args:
        query: Employee's search query.
        candidates: Results returned by hybrid retrieval.
        top_k: Number of final results to return.

    Returns:
        Candidates ordered by reranking relevance score.
        If the API fails, returns the original candidate order.
    """

    # Validate query.
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    # Validate candidates.
    if not isinstance(candidates, list):
        raise TypeError("Candidates must be a list.")

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError("top_k must be a positive integer.")

    if not candidates:
        return []

    # Limit the number of candidates sent to the API.
    candidates = candidates[:MAX_CANDIDATES]

    # Extract candidate content.
    documents = [
        candidate.get("content", "")
        for candidate in candidates
    ]

    # Validate candidate documents.
    valid_candidates = []
    valid_documents = []

    for candidate, document in zip(candidates, documents):

        if isinstance(document, str) and document.strip():
            valid_candidates.append(candidate)
            valid_documents.append(document)

    if not valid_documents:
        logger.warning(
            "No valid candidate documents available for reranking."
        )
        return []

    try:
        logger.info(
            "Starting Voyage reranking. Candidates: %s, Model: %s",
            len(valid_documents),
            RERANK_MODEL
        )

        # Call Voyage reranking API.
        response = client.rerank(
            query=query.strip(),
            documents=valid_documents,
            model=RERANK_MODEL,
            top_k=min(top_k, len(valid_documents))
        )

        reranked_results = []

        # Reorder candidates using returned ranking.
        for rank, result in enumerate(response.results, start=1):

            candidate = valid_candidates[result.index].copy()

            candidate["relevance_score"] = float(
                result.relevance_score
            )

            candidate["rerank_rank"] = rank

            reranked_results.append(candidate)

        logger.info(
            "Reranking completed successfully. "
            "Returned %s candidates.",
            len(reranked_results)
        )

        return reranked_results

    except Exception:

        logger.exception(
            "Voyage reranking failed. "
            "Returning original candidate order."
        )

        # Graceful fallback.
        return valid_candidates[:top_k]
