
"""
ITResolve Retrieval Evaluation Runner.

Runs the labelled evaluation dataset against
the hybrid retrieval system and calculates metrics.
"""

import logging

from ai_engine.evaluations.dataset import EVALUATION_DATASET
from ai_engine.evaluations.retrieval_metrics import evaluate_retrieval
from ai_engine.rag.hybrid_retriever import hybrid_retrieve


logger = logging.getLogger(__name__)


def run_retrieval_evaluation(k=5):
    """Evaluate hybrid retrieval against labelled test cases."""

    all_results = []

    for test_case in EVALUATION_DATASET:

        question_id = test_case["question_id"]
        question = test_case["question"]
        relevance_labels = test_case["expected_relevant_chunks"]

        logger.info(
            "Evaluating question: %s",
            question_id
        )

        retrieved_chunks = hybrid_retrieve(
            question,
            top_k=max(k, 10)
        )

        retrieved_ids = [
            chunk.get("id")
            for chunk in retrieved_chunks
            if chunk.get("id")
        ]

        metrics = evaluate_retrieval(
            retrieved_ids=retrieved_ids,
            relevance_labels=relevance_labels,
            k=k
        )

        result = {
            "question_id": question_id,
            "question": question,
            "retrieved_count": len(retrieved_ids),
            "retrieved_ids": retrieved_ids,
            "metrics": metrics,
        }

        all_results.append(result)

        print("\n" + "=" * 60)
        print("Question ID:", question_id)
        print("Question:", question)
        print("Retrieved chunks:", len(retrieved_ids))

        for metric, score in metrics.items():
            print(f"{metric}: {score:.4f}")

    return all_results
