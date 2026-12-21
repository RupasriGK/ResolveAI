
"""
Compare hybrid retrieval with hybrid retrieval + Voyage reranking.
"""

import logging
import time
from ai_engine.evaluations.dataset import EVALUATION_DATASET
from ai_engine.evaluations.retrieval_metrics import evaluate_retrieval
from ai_engine.rag.hybrid_retriever import hybrid_retrieve
from ai_engine.rag.reranker import rerank_candidates


logger = logging.getLogger(__name__)


def compare_retrieval_methods(k=5):
    """Compare retrieval metrics before and after reranking."""

    comparisons = []

    for test_case in EVALUATION_DATASET:

        # Respect Voyage AI's reduced API rate limit.
        time.sleep(22)

        question_id = test_case["question_id"]
        question = test_case["question"]
        labels = test_case["expected_relevant_chunks"]

        print("\n" + "=" * 65)
        print("Question:", question_id)

        # Experiment A: Hybrid retrieval.
        hybrid_results = hybrid_retrieve(
            question,
            top_k=10
        )

        hybrid_ids = [
            chunk["id"]
            for chunk in hybrid_results
            if chunk.get("id")
        ]

        hybrid_metrics = evaluate_retrieval(
            hybrid_ids,
            labels,
            k
        )

        # Experiment B: Hybrid retrieval + reranking.
        reranked_results = rerank_candidates(
            query=question,
            candidates=hybrid_results,
            top_k=k
        )

        reranked_ids = [
            chunk["id"]
            for chunk in reranked_results
            if chunk.get("id")
        ]

        reranked_metrics = evaluate_retrieval(
            reranked_ids,
            labels,
            k
        )

        print("\nHYBRID RETRIEVAL")

        for metric, score in hybrid_metrics.items():
            print(f"{metric}: {score:.4f}")

        print("\nHYBRID + VOYAGE RERANKING")

        for metric, score in reranked_metrics.items():
            print(f"{metric}: {score:.4f}")

        print("\nIMPROVEMENT / CHANGE")

        changes = {}

        for metric in hybrid_metrics:
            change = (
                reranked_metrics[metric]
                - hybrid_metrics[metric]
            )

            changes[metric] = change

            print(f"{metric}: {change:+.4f}")

        comparisons.append({
            "question_id": question_id,
            "hybrid": hybrid_metrics,
            "reranked": reranked_metrics,
            "changes": changes,
        })

    return comparisons
