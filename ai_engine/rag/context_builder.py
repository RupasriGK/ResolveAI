
"""
Context Builder for ITResolve Advanced RAG.

Responsibilities:
1. Remove duplicate knowledge chunks.
2. Preserve source metadata.
3. Assign source references.
4. Include reranking relevance scores.
5. Limit context size.
"""

import logging
import re


logger = logging.getLogger(__name__)

MAX_CONTEXT_CHARACTERS = 12000
MAX_CHUNK_CHARACTERS = 4000


def normalize_content(content):
    """Normalize text for duplicate detection."""

    return re.sub(
        r"\s+",
        " ",
        content.strip().lower()
    )


def build_context(retrieved_chunks):
    """
    Build a structured Knowledge Base context.

    Returns:
        {
            "context": formatted context string,
            "sources": list of source metadata
        }
    """

    if not retrieved_chunks:
        return {
            "context": "",
            "sources": []
        }

    context_parts = []
    sources = []
    seen_chunks = set()

    total_characters = 0

    for chunk in retrieved_chunks:

        content = chunk.get("content", "")

        if not isinstance(content, str) or not content.strip():
            continue

        normalized = normalize_content(content)

        if normalized in seen_chunks:
            continue

        seen_chunks.add(normalized)

        metadata = chunk.get("metadata") or {}

        title = metadata.get(
            "document_title",
            "Knowledge Base"
        )

        source_file = metadata.get(
            "source_file",
            metadata.get("filename", "")
        )

        relevance_score = chunk.get("relevance_score")

        # Limit individual chunk size.
        content = content.strip()[:MAX_CHUNK_CHARACTERS]

        source_number = len(sources) + 1

        source = {
            "source_id": source_number,
            "document_title": title,
            "source_file": source_file,
            "relevance_score": relevance_score,
        }

        source_header = (
            f"[SOURCE {source_number}]\n"
            f"Document: {title}\n"
        )

        if source_file:
            source_header += f"File: {source_file}\n"

        if relevance_score is not None:
            source_header += (
                f"Relevance score: {relevance_score:.4f}\n"
            )

        source_text = (
            f"{source_header}"
            f"Content:\n{content}"
        )

        required_characters = len(source_text) + 2

        if (
            total_characters + required_characters
            > MAX_CONTEXT_CHARACTERS
        ):
            logger.info(
                "Context character limit reached. "
                "Included %s sources.",
                len(sources)
            )
            break

        context_parts.append(source_text)
        sources.append(source)

        total_characters += required_characters

    context = "\n\n".join(context_parts)

    logger.info(
        "Context built successfully. Sources: %s, Characters: %s",
        len(sources),
        len(context)
    )

    return {
        "context": context,
        "sources": sources
    }
