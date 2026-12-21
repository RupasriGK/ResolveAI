
# ITResolve – System Architecture

## Advanced RAG Architecture

This diagram illustrates the question-processing and knowledge-retrieval workflow implemented in ITResolve.

```mermaid
flowchart TD
    A["User"] --> B["Django Application"]
    B --> C["Question + Conversation History"]

    subgraph RAG["Advanced RAG Pipeline"]
        C --> D["Query Rewriting - Groq"]
        D --> E["Hybrid Retrieval"]

        E --> F["Semantic Search"]
        E --> G["BM25 Keyword Search"]

        F --> H[("ChromaDB")]
        F --> I["Voyage Embeddings"]
        G --> J["Cached BM25 Index"]

        H --> K["Reciprocal Rank Fusion"]
        J --> K

        K --> L["Voyage AI Reranker"]
        L --> M["Context Builder + Source References"]
        M --> N["Groq LLM Answer Generation"]
    end

    N --> O["Answer + Source Citations"]
    O --> B
    B --> P["User"]

    subgraph INGESTION["Knowledge Ingestion"]
        Q["Knowledge Documents"] --> R["Document Extraction"]
        R --> S["Text Chunking"]
        S --> T["Voyage Embeddings"]
        T --> U[("ChromaDB Collection")]
        S --> V["BM25 Index"]
    end

    U -.-> H
    V -.-> J
```

## Architecture Components

| Component | Responsibility |
|---|---|
| Django | Application backend |
| Query Rewriter | Improves user questions using conversation history |
| Voyage AI | Generates embeddings and reranks candidates |
| ChromaDB | Stores and retrieves vector representations |
| BM25 | Performs keyword-based retrieval |
| RRF | Combines semantic and keyword rankings |
| Context Builder | Prepares relevant context and source references |
| Groq | Generates context-aware answers |

## Knowledge Ingestion Workflow

1. Knowledge documents are uploaded.
2. Documents are extracted into text.
3. Text is divided into chunks.
4. Voyage AI generates embeddings.
5. Embeddings are stored in ChromaDB.
6. BM25 builds a keyword index from the knowledge chunks.

## Question Processing Workflow

1. User submits a question.
2. Query rewriting uses conversation history when needed.
3. Semantic and keyword retrieval run.
4. RRF combines retrieval results.
5. Voyage AI reranks candidate chunks.
6. Context builder prepares relevant knowledge.
7. Groq generates the final answer.
8. The answer is returned with source references.

## Evaluation

The project includes a custom evaluation framework for:

- Precision@5
- Recall@5
- Mean Reciprocal Rank
- nDCG@5
- Faithfulness
- Relevance
