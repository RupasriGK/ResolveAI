
import logging

import voyageai
from django.conf import settings

from ai_engine.config import EMBEDDING_MODEL


logger = logging.getLogger(__name__)


# ==========================================================
# VOYAGE AI CLIENT
# ==========================================================

client = voyageai.Client(
    api_key=settings.VOYAGE_API_KEY
)


# ==========================================================
# EMBEDDING GENERATION
# ==========================================================

def generate_embeddings(texts, input_type="document"):
    """
    Generate numerical embeddings using Voyage AI.

    Args:
        texts: List of text chunks or queries.
        input_type: Either 'document' or 'query'.

    Returns:
        List of embedding vectors.
    """

    if not texts:
        return []

    if input_type not in ["document", "query"]:
        raise ValueError(
            "input_type must be document or query"
        )

    if not isinstance(texts, (list, tuple)):
        raise TypeError(
            "texts must be a list or tuple"
        )

    if not all(
        isinstance(text, str) and text.strip()
        for text in texts
    ):
        raise ValueError(
            "All embedding inputs must be non-empty strings."
        )

    try:
        response = client.embed(
            texts=list(texts),
            model=EMBEDDING_MODEL,
            input_type=input_type
        )

        embeddings = response.embeddings

        if len(embeddings) != len(texts):
            raise ValueError(
                "Embedding count does not match input count."
            )

        logger.info(
            "Generated %s embeddings using model %s",
            len(embeddings),
            EMBEDDING_MODEL
        )

        return embeddings

    except Exception:
        logger.exception(
            "Voyage embedding generation failed."
        )
        raise
