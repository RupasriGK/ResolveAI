
"""
Knowledge retrieval service for ITResolve.

Pipeline:
1. Conversation-aware query rewriting.
2. Hybrid retrieval (semantic + BM25).
3. Reciprocal Rank Fusion.
4. Voyage AI reranking.
5. Return the most relevant knowledge chunks.
"""

import logging

from ai_engine.config import (
    RETRIEVAL_TOP_K,
    RETRIEVAL_MAX_DISTANCE,
)

from ai_engine.rag.query_rewriter import rewrite_query
from ai_engine.rag.hybrid_retriever import hybrid_retrieve
from ai_engine.rag.reranker import rerank_candidates

from knowledge.services.embedding_service import generate_embeddings
from knowledge.services.vector_store import collection


logger = logging.getLogger(__name__)

MAX_DISTANCE = RETRIEVAL_MAX_DISTANCE

# Retrieve more candidates before reranking.
RETRIEVAL_CANDIDATE_K = 10


def build_contextual_query(question, conversation_history=None):
    """
    Build a contextual fallback query using previous
    employee questions and the current question.
    """

    previous_questions = []

    if conversation_history:
        for message in conversation_history:

            if message.get("role") in ["EMPLOYEE", "user"]:

                content = message.get("content", "").strip()

                if content:
                    previous_questions.append(content)

    previous_questions = previous_questions[-3:]

    if previous_questions:
        context = "\n".join(previous_questions)

        return (
            f"Previous employee questions:\n{context}\n\n"
            f"Current employee question:\n{question}"
        )

    return question


def semantic_fallback_search(query, top_k):
    """
    Preserve the original ChromaDB semantic retrieval
    as a fallback if hybrid retrieval fails.
    """

    total_chunks = collection.count()

    if total_chunks == 0:
        return []

    embedding = generate_embeddings(
        [query],
        input_type="query"
    )[0]

    results = collection.query(
        query_embeddings=[embedding],
        n_results=min(top_k, total_chunks),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_chunks = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for index, content in enumerate(documents):

        distance = distances[index]

        if distance > MAX_DISTANCE:
            continue

        retrieved_chunks.append({
            "content": content,
            "metadata": metadatas[index],
            "distance": distance
        })

    return retrieved_chunks


def retrieve_relevant_chunks(
    question,
    top_k=RETRIEVAL_TOP_K,
    conversation_history=None
):
    """
    Retrieve and rerank relevant Knowledge Base chunks.

    Returns the top_k most relevant chunks.
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k < 1
    ):
        raise ValueError("top_k must be a positive integer.")

    question = question.strip()

    if collection.count() == 0:
        logger.warning("Knowledge Base contains no stored chunks.")
        return []

    # 1. Build contextual fallback query.
    contextual_query = build_contextual_query(
        question,
        conversation_history
    )

    # 2. Rewrite the employee's question.
    try:
        retrieval_query = rewrite_query(
            question,
            conversation_history
        )

        if (
            not isinstance(retrieval_query, str)
            or not retrieval_query.strip()
        ):
            logger.warning(
                "Invalid rewritten query. Using contextual fallback."
            )
            retrieval_query = contextual_query

    except Exception:
        logger.exception(
            "Query rewriting failed. Using contextual fallback."
        )
        retrieval_query = contextual_query

    retrieval_query = retrieval_query.strip()

    logger.info(
        "Starting RAG retrieval. Query: %s",
        retrieval_query
    )

    # 3. Hybrid retrieval: semantic search + BM25 + RRF.
    try:
        candidates = hybrid_retrieve(
            retrieval_query,
            top_k=RETRIEVAL_CANDIDATE_K
        )

        logger.info(
            "Hybrid retrieval returned %s candidates.",
            len(candidates)
        )

    except Exception:
        logger.exception(
            "Hybrid retrieval failed. Using semantic fallback."
        )

        candidates = semantic_fallback_search(
            retrieval_query,
            RETRIEVAL_CANDIDATE_K
        )

    if not candidates:
        logger.warning("No relevant knowledge chunks were retrieved.")
        return []

    # 4. Voyage AI reranking.
    try:
        reranked_chunks = rerank_candidates(
            query=retrieval_query,
            candidates=candidates,
            top_k=top_k
        )

        if reranked_chunks:
            logger.info(
                "Voyage reranking returned %s final chunks.",
                len(reranked_chunks)
            )
            return reranked_chunks[:top_k]

        logger.warning(
            "Reranking returned no results. "
            "Using original retrieval order."
        )

    except Exception:
        logger.exception(
            "Voyage reranking failed. Using original retrieval order."
        )

    # 5. Safe fallback: return original retrieval results.
    return candidates[:top_k]
