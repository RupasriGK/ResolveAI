
import logging
import chromadb

from django.conf import settings

from ai_engine.config import VECTOR_COLLECTION_NAME


logger = logging.getLogger(__name__)


# ==========================================================
# CHROMADB CONFIGURATION
# ==========================================================

CHROMA_PATH = settings.BASE_DIR / "chroma_data"

chroma_client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)


# ==========================================================
# KNOWLEDGE BASE COLLECTION
# ==========================================================

collection = chroma_client.get_or_create_collection(
    name=VECTOR_COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)


# ==========================================================
# STORE DOCUMENT CHUNKS
# ==========================================================

def store_chunks(chunks, embeddings, document_id, document_title):
    """Store text chunks and their embeddings."""

    if not chunks:
        return 0

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must match."
        )

    ids = [
        f"{document_id}_chunk_{index}"
        for index in range(len(chunks))
    ]

    metadatas = [
        {
            "document_id": str(document_id),
            "document_title": document_title,
            "chunk_index": index
        }
        for index in range(len(chunks))
    ]

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    logger.info(
        "Stored %s chunks for document %s",
        len(chunks),
        document_id
    )

    return len(chunks)


# ==========================================================
# COLLECTION COUNT
# ==========================================================

def get_collection_count():
    """Return the total number of stored chunks."""

    return collection.count()


# ==========================================================
# DELETE DOCUMENT CHUNKS
# ==========================================================

def delete_document_chunks(document_id, keep_count=None):
    """
    Delete all document chunks or only obsolete chunks.
    """

    if keep_count is None:
        collection.delete(
            where={"document_id": str(document_id)}
        )

        logger.info(
            "Deleted all chunks for document %s",
            document_id
        )

        return

    collection.delete(
        where={
            "$and": [
                {"document_id": str(document_id)},
                {"chunk_index": {"$gte": keep_count}}
            ]
        }
    )

    logger.info(
        "Deleted obsolete chunks for document %s",
        document_id
    )
