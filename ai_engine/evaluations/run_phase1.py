
import json
import logging
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from ai_engine.evaluations.dataset import EVALUATION_DATASET
from ai_engine.evaluations.retrieval_metrics import evaluate_retrieval
from ai_engine.rag.hybrid_retriever import hybrid_retrieve
from ai_engine.rag.reranker import rerank_candidates
from ai_engine.evaluations.answer_quality import evaluate_answer_quality

from knowledge.services.answer_generator import generate_answer


logger = logging.getLogger(__name__)

TOP_K = 5
API_DELAY_SECONDS = 22

RETRIEVAL_METRICS = [
    "precision@5",
    "recall@5",
    "mrr",
    "ndcg@5",
]


def calculate_average(results):

    return {
        metric: round(
            statistics.mean(item[metric] for item in results),
            4
        )
        for metric in RETRIEVAL_METRICS
    }


def print_metrics(title, metrics):

    print(f"\n{title}")

    for metric, value in metrics.items():
        print(f"{metric}: {value:.4f}")


def run_phase1():

    print("\n" + "=" * 65)
    print("ITRESOLVE - PHASE 1 ADVANCED RAG VALIDATION")
    print("=" * 65)

    hybrid_metrics_list = []
    reranked_metrics_list = []
    answer_results = []
    cached_evaluations = []

    # ------------------------------------------------------
    # STAGE 1: RETRIEVAL + RERANKING
    # ------------------------------------------------------

    print("\nSTAGE 1: RETRIEVAL EVALUATION")

    for index, test_case in enumerate(EVALUATION_DATASET):

        question_id = test_case["question_id"]
        question = test_case["question"]
        labels = test_case["expected_relevant_chunks"]

        print(f"\nEvaluating: {question_id}")

        if index > 0:
            time.sleep(API_DELAY_SECONDS)

        hybrid_chunks = hybrid_retrieve(
            question,
            top_k=10
        )

        hybrid_ids = [
            chunk["id"]
            for chunk in hybrid_chunks
            if chunk.get("id")
        ]

        hybrid_metrics = evaluate_retrieval(
            hybrid_ids,
            labels,
            TOP_K
        )

        reranked_chunks = rerank_candidates(
            query=question,
            candidates=hybrid_chunks,
            top_k=TOP_K
        )

        reranked_ids = [
            chunk["id"]
            for chunk in reranked_chunks
            if chunk.get("id")
        ]

        reranked_metrics = evaluate_retrieval(
            reranked_ids,
            labels,
            TOP_K
        )

        hybrid_metrics_list.append(hybrid_metrics)
        reranked_metrics_list.append(reranked_metrics)

        # Save retrieved results for reuse.
        cached_evaluations.append({
            "question_id": question_id,
            "question": question,
            "chunks": reranked_chunks,
            "hybrid_metrics": hybrid_metrics,
            "reranked_metrics": reranked_metrics,
        })

        print_metrics("HYBRID", hybrid_metrics)
        print_metrics("HYBRID + RERANKING", reranked_metrics)

    # ------------------------------------------------------
    # STAGE 2: ANSWER QUALITY
    # No additional Voyage embedding calls.
    # ------------------------------------------------------

    print("\n" + "=" * 65)
    print("STAGE 2: ANSWER QUALITY EVALUATION")
    print("=" * 65)

    for item in cached_evaluations:

        question_id = item["question_id"]
        question = item["question"]
        chunks = item["chunks"]

        print(f"\nEvaluating answer: {question_id}")

        # Generate answer from already retrieved chunks.
        answer = generate_answer(
            question=question,
            retrieved_chunks=chunks
        )

        # Evaluate answer using the same retrieved context.
        evaluation = evaluate_answer_quality(
            question=question,
            answer=answer,
            retrieved_chunks=chunks
        )

        answer_results.append({
            "question_id": question_id,
            "question": question,
            "answer": answer,
            "evaluation": evaluation,
        })

        print(
            "Faithfulness:",
            evaluation["faithfulness_score"]
        )

        print(
            "Relevance:",
            evaluation["relevance_score"]
        )

        print(
            "Overall:",
            evaluation["overall_score"]
        )

    # ------------------------------------------------------
    # STAGE 3: FINAL REPORT
    # ------------------------------------------------------

    hybrid_average = calculate_average(
        hybrid_metrics_list
    )

    reranked_average = calculate_average(
        reranked_metrics_list
    )

    faithfulness = statistics.mean(
        item["evaluation"]["faithfulness_score"]
        for item in answer_results
    )

    relevance = statistics.mean(
        item["evaluation"]["relevance_score"]
        for item in answer_results
    )

    overall = statistics.mean(
        item["evaluation"]["overall_score"]
        for item in answer_results
    )

    report = {
        "phase": "Phase 1 - Advanced RAG",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "retrieval": {
            "hybrid_average": hybrid_average,
            "reranked_average": reranked_average,
        },

        "answer_quality": {
            "average_faithfulness": round(faithfulness, 2),
            "average_relevance": round(relevance, 2),
            "average_overall": round(overall, 2),
            "individual_results": answer_results,
        },
    }

    filename = (
        "phase1_report_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".json"
    )

    report_path = Path(__file__).resolve().parents[2] / filename

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 65)
    print("PHASE 1 EVALUATION SUMMARY")
    print("=" * 65)

    print_metrics("HYBRID AVERAGE", hybrid_average)
    print_metrics("RERANKED AVERAGE", reranked_average)

    print("\nANSWER QUALITY")
    print("Faithfulness:", round(faithfulness, 2))
    print("Relevance:", round(relevance, 2))
    print("Overall:", round(overall, 2))

    print("\nReport saved:", report_path)

    return report


if __name__ == "__main__":

    try:
        run_phase1()

    except Exception:
        logger.exception("Phase 1 validation failed.")
        sys.exit(1)
