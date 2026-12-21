
"""
Centralized AI configuration for ITResolve.

Stores provider and model configuration.
API credentials continue to come from Django settings.
"""

from django.conf import settings


# ==========================================================
# EMBEDDING CONFIGURATION
# ==========================================================

EMBEDDING_PROVIDER = "voyage"

EMBEDDING_MODEL = getattr(
    settings,
    "VOYAGE_EMBEDDING_MODEL",
    "voyage-4-lite",
)


# ==========================================================
# LLM CONFIGURATION
# ==========================================================

LLM_PROVIDER = "groq"

LLM_MODEL = getattr(
    settings,
    "GROQ_MODEL",
    "openai/gpt-oss-20b",
)

LLM_TEMPERATURE = 0.2

LLM_MAX_TOKENS = 1000


# ==========================================================
# VECTOR DATABASE CONFIGURATION
# ==========================================================

VECTOR_DATABASE = "chroma"

VECTOR_COLLECTION_NAME = "itresolve_knowledge"


# ==========================================================
# RETRIEVAL CONFIGURATION
# ==========================================================

RETRIEVAL_TOP_K = 5

RETRIEVAL_MAX_DISTANCE = 0.60
