
"""
Retrieval Evaluation Metrics for ITResolve.

Metrics:
- Precision@K
- Recall@K
- Mean Reciprocal Rank (MRR)
- Normalized Discounted Cumulative Gain (nDCG)

Relevance grades:
0 = Not relevant
1 = Slightly relevant
2 = Relevant
3 = Highly relevant
"""

import math
import logging


logger = logging.getLogger(__name__)


def validate_inputs(retrieved_ids, relevance_labels, k):
    """Validate evaluation inputs."""

    if not isinstance(retrieved_ids, list):
        raise TypeError("retrieved_ids must be a list.")

    if not isinstance(relevance_labels, dict):
        raise TypeError("relevance_labels must be a dictionary.")

    if (
        not isinstance(k, int)
        or isinstance(k, bool)
        or k < 1
    ):
        raise ValueError("k must be a positive integer.")

    for chunk_id in retrieved_ids:
        if not isinstance(chunk_id, str) or not chunk_id.strip():
            raise ValueError("Every retrieved chunk ID must be a non-empty string.")

    for chunk_id, grade in relevance_labels.items():

        if not isinstance(chunk_id, str) or not chunk_id.strip():
            raise ValueError("Every labelled chunk ID must be a non-empty string.")

        if (
            not isinstance(grade, int)
            or isinstance(grade, bool)
            or grade not in [0, 1, 2, 3]
        ):
            raise ValueError(
                "Relevance grades must be integers from 0 to 3."
            )


def precision_at_k(retrieved_ids, relevance_labels, k=5):
    """
    Calculate Precision@K.

    Relevant means relevance grade greater than zero.
    Missing labels are treated as non-relevant.

    Precision@K = Relevant retrieved chunks / K
    """

    validate_inputs(retrieved_ids, relevance_labels, k)

    top_k = retrieved_ids[:k]

    if not top_k:
        return 0.0

    relevant_count = sum(
        1
        for chunk_id in top_k
        if relevance_labels.get(chunk_id, 0) > 0
    )

    return relevant_count / k


def recall_at_k(retrieved_ids, relevance_labels, k=5):
    """
    Calculate Recall@K.

    Recall@K = Relevant retrieved chunks /
               Total relevant labelled chunks
    """

    validate_inputs(retrieved_ids, relevance_labels, k)

    total_relevant = sum(
        1
        for grade in relevance_labels.values()
        if grade > 0
    )

    if total_relevant == 0:
        return 0.0

    top_k = retrieved_ids[:k]

    retrieved_relevant = sum(
        1
        for chunk_id in top_k
        if relevance_labels.get(chunk_id, 0) > 0
    )

    return retrieved_relevant / total_relevant


def reciprocal_rank(retrieved_ids, relevance_labels):
    """
    Calculate Reciprocal Rank for one query.

    Returns the reciprocal of the rank of the
    first relevant retrieved chunk.
    """

    validate_inputs(retrieved_ids, relevance_labels, 1)

    for rank, chunk_id in enumerate(retrieved_ids, start=1):

        if relevance_labels.get(chunk_id, 0) > 0:
            return 1.0 / rank

    return 0.0


def dcg_at_k(retrieved_ids, relevance_labels, k=5):
    """
    Calculate Discounted Cumulative Gain.

    Uses graded relevance with exponential gain:

    gain = (2^relevance - 1)
    """

    validate_inputs(retrieved_ids, relevance_labels, k)

    dcg = 0.0

    for rank, chunk_id in enumerate(retrieved_ids[:k], start=1):

        relevance = relevance_labels.get(chunk_id, 0)

        gain = (2 ** relevance) - 1

        discount = math.log2(rank + 1)

        dcg += gain / discount

    return dcg


def ndcg_at_k(retrieved_ids, relevance_labels, k=5):
    """
    Calculate Normalized Discounted Cumulative Gain.

    nDCG = Actual DCG / Ideal DCG
    """

    validate_inputs(retrieved_ids, relevance_labels, k)

    actual_dcg = dcg_at_k(
        retrieved_ids,
        relevance_labels,
        k
    )

    ideal_ids = sorted(
        relevance_labels,
        key=lambda chunk_id: relevance_labels[chunk_id],
        reverse=True
    )

    ideal_dcg = dcg_at_k(
        ideal_ids,
        relevance_labels,
        k
    )

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


def evaluate_retrieval(retrieved_ids, relevance_labels, k=5):
    """
    Calculate all retrieval metrics for one query.

    Returns a dictionary containing evaluation metrics.
    """

    validate_inputs(retrieved_ids, relevance_labels, k)

    metrics = {
        f"precision@{k}": precision_at_k(
            retrieved_ids,
            relevance_labels,
            k
        ),

        f"recall@{k}": recall_at_k(
            retrieved_ids,
            relevance_labels,
            k
        ),

        "mrr": reciprocal_rank(
            retrieved_ids,
            relevance_labels
        ),

        f"ndcg@{k}": ndcg_at_k(
            retrieved_ids,
            relevance_labels,
            k
        ),
    }

    logger.info(
        "Retrieval evaluation completed: %s",
        metrics
    )

    return metrics
