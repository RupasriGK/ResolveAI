# 🚀 ITResolve

### AI-Powered IT Support & Intelligent Ticket Resolution Platform

\<p align="center">   \<strong>Transforming Traditional IT Support with Advanced Retrieval-Augmented Generation (RAG)\</strong> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.10-blue?logo=python](https://img.shields.io/badge/Python-3.10-blue?logo=python)" />   \<img src="[https://img.shields.io/badge/Django-5.2-green?logo=django](https://img.shields.io/badge/Django-5.2-green?logo=django)" />   \<img src="[https://img.shields.io/badge/Advanced-RAG-purple](https://img.shields.io/badge/Advanced-RAG-purple)" />   \<img src="[https://img.shields.io/badge/VectorDB-ChromaDB-orange](https://img.shields.io/badge/VectorDB-ChromaDB-orange)" />   \<img src="[https://img.shields.io/badge/LLM-Groq-black](https://img.shields.io/badge/LLM-Groq-black)" />   \<img src="[https://img.shields.io/badge/Embeddings-Voyage%20AI-blueviolet](https://img.shields.io/badge/Embeddings-Voyage%20AI-blueviolet)" /> \</p>

---

## 📌 About The Project

**ITResolve** is an AI-powered IT support and ticket resolution platform developed using Django and modern Generative AI technologies.

The platform enhances traditional IT support by integrating an **Advanced Retrieval-Augmented Generation (RAG) pipeline** that retrieves relevant information from a knowledge base and generates context-aware troubleshooting responses.

Instead of relying only on an LLM's general knowledge, ITResolve uses relevant knowledge documents to provide more grounded and useful answers.

### 🎯 Project Objectives

- Improve IT issue resolution through intelligent knowledge retrieval.
- Generate context-aware answers using Large Language Models.
- Improve retrieval quality using hybrid search and reranking.
- Maintain source-aware context for generated answers.
- Evaluate retrieval performance and answer quality systematically.

---

## ✨ Key Features

### 🧠 Advanced RAG Pipeline

| Feature                | Description                                              |
| ---------------------- | -------------------------------------------------------- |
| Semantic Search        | Retrieves relevant knowledge using vector embeddings.    |
| BM25 Keyword Search    | Finds relevant documents based on keyword matching.      |
| Hybrid Retrieval       | Combines semantic and keyword search.                    |
| Reciprocal Rank Fusion | Merges multiple ranked retrieval results.                |
| Query Rewriting        | Improves follow-up questions using conversation history. |
| Reranking              | Reorders retrieved chunks using Voyage AI reranking.     |
| Context Building       | Constructs relevant context for answer generation.       |
| Source Citations       | Adds source references to generated answers.             |
| LLM Answer Generation  | Generates context-aware responses using Groq.            |

### 📊 RAG Evaluation Framework

The project includes a custom evaluation framework to measure retrieval effectiveness and generated answer quality.

**Retrieval Evaluation**

- Precision\@5
- Recall\@5
- Mean Reciprocal Rank (MRR)
- Normalized Discounted Cumulative Gain (nDCG\@5)

**Answer Quality Evaluation**

- Faithfulness
- Relevance
- Overall Quality Score

---

## 🏗️ System Architecture

The following diagram illustrates the Advanced RAG workflow implemented in ITResolve.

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

📁 **Detailed architecture documentation:** [`docs/architecture.md`](docs/architecture.md)

---

## 🔍 How Advanced RAG Works

**Step 1 – User Query**

The user submits an IT-related question through the Django application.

**Step 2 – Query Rewriting**

The system uses conversation history and Groq to improve follow-up questions while preserving technical details.

**Step 3 – Hybrid Retrieval**

Two retrieval methods work together:

- Semantic retrieval using Voyage embeddings and ChromaDB.
- Keyword retrieval using BM25.

**Step 4 – Reciprocal Rank Fusion**

RRF combines the semantic and keyword search rankings into a unified candidate list.

**Step 5 – Reranking**

Voyage AI reranking evaluates candidate relevance and selects the most useful knowledge chunks.

**Step 6 – Context Building**

The context builder prepares relevant content, removes exact duplicate chunks, and attaches source references.

**Step 7 – Answer Generation**

Groq generates an answer grounded in the retrieved context.

**Step 8 – Response Delivery**

The application returns the generated IT troubleshooting answer with source citations.

---

## 📈 Advanced RAG Evaluation Results

The Advanced RAG pipeline was evaluated using a dataset of **5 IT troubleshooting questions**.

### Retrieval Performance

| Evaluation Metric | Hybrid Search | Hybrid + Reranking |
| ----------------- | ------------: | -----------------: |
| Precision\@5      |        0.8400 |      🟢 **0.9200** |
| Recall\@5         |        0.6883 |      🟢 **0.7517** |
| MRR               |        1.0000 |         **1.0000** |
| nDCG\@5           |        0.9420 |      🟢 **0.9556** |

### Answer Quality Results

| Metric          | Average Score |
| --------------- | ------------: |
| Faithfulness    | ⭐ **4.4 / 5** |
| Relevance       | ⭐ **4.8 / 5** |
| Overall Quality | ⭐ **4.6 / 5** |

### Key Observation

Adding reranking improved Precision\@5, Recall\@5, and nDCG\@5 compared with hybrid retrieval alone.

> These results are from the project's five-question evaluation dataset. They represent experimental evaluation results and are not a guarantee of production performance.

---

## 🛠️ Technology Stack

| Category             | Technologies                       |
| -------------------- | ---------------------------------- |
| Programming Language | Python                             |
| Backend Framework    | Django                             |
| LLM Provider         | Groq                               |
| LLM Model            | openai/gpt-oss-20b                 |
| Embedding Provider   | Voyage AI                          |
| Embedding Model      | voyage-4-lite                      |
| Vector Database      | ChromaDB                           |
| Keyword Retrieval    | BM25                               |
| Hybrid Ranking       | Reciprocal Rank Fusion             |
| Reranking Model      | voyage rerank-3-lite               |
| Evaluation           | Custom Python Evaluation Framework |

---

## 📂 Project Structure

```text
ITResolve/
│
├── accounts/
├── tickets/
├── support/
│
├── knowledge/
│   └── services/
│       ├── answer_generator.py
│       ├── document_extractor.py
│       ├── document_processor.py
│       ├── embedding_service.py
│       ├── retriever.py
│       ├── text_chunker.py
│       └── vector_store.py
│
├── ai_engine/
│   ├── agents/
│   ├── evaluations/
│   │   ├── answer_quality.py
│   │   ├── dataset.py
│   │   ├── retrieval_metrics.py
│   │   └── run_phase1.py
│   │
│   ├── guardrails/
│   ├── mcp/
│   ├── observability/
│   ├── prompts/
│   │
│   └── rag/
│       ├── context_builder.py
│       ├── hybrid_retriever.py
│       ├── query_rewriter.py
│       └── reranker.py
│
├── dashboard/
├── admin_dashboard/
├── config/
│
├── docs/
│   └── architecture.md
│
├── manage.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚙️ Installation & Setup

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/RupasriGK/ITResolve.git
cd ITResolve
```

### 2️⃣ Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment on Windows:

```powershell
.\venv\Scripts\Activate
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

```env
DJANGO_SECRET_KEY=your_secret_key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

VOYAGE_API_KEY=your_voyage_api_key
VOYAGE_EMBEDDING_MODEL=voyage-4-lite

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Add other environment variables required by your project configuration, including email settings if applicable.

⚠️ **Never upload your actual `.env` file or API keys to GitHub.**

### 5️⃣ Apply Database Migrations

```bash
python manage.py migrate
```

### 6️⃣ Start the Django Development Server

```bash
python manage.py runserver
```

Open the application:

```text
http://127.0.0.1:8000/
```

**Note:** The knowledge-base documents must be processed and the ChromaDB collection must be available before testing RAG responses.

---

## 🧪 Running RAG Evaluation

Execute the Phase 1 evaluation from the project root:

```bash
python manage.py shell -c "from ai_engine.evaluations.run_phase1 import run_phase1; run_phase1()"
```

The evaluation framework measures:

- Retrieval effectiveness.
- Ranking quality.
- Answer faithfulness.
- Answer relevance.

The evaluation report is generated as a JSON file in the project root.

---

## 🔐 Security & Data Management

The following files and directories should remain excluded from GitHub:

```gitignore
.env
venv/
__pycache__/
*.pyc
chroma_data/
knowledge/documents/original_documents/
```

Use `.env.example` to document the required environment variables without exposing actual credentials.

---

## 🚧 Development Roadmap

| Phase   | Component                        | Status      |
| ------- | -------------------------------- | ----------- |
| Phase 1 | Advanced RAG Pipeline            | ✅ Completed |
| Phase 2 | LangGraph AI Agent Workflows     | 🔄 Planned  |
| Phase 3 | Model Context Protocol (MCP)     | 🔄 Planned  |
| Phase 4 | AI Guardrails and Safety         | 🔄 Planned  |
| Phase 5 | LLM Observability and Monitoring | 🔄 Planned  |
| Phase 6 | Docker and Cloud Deployment      | 🔄 Planned  |

---

## 🎯 Project Vision

ITResolve aims to demonstrate how modern AI engineering techniques can enhance traditional IT support systems.

The project focuses on building a practical AI application using:

- Advanced Retrieval-Augmented Generation.
- Hybrid information retrieval.
- LLM-powered response generation.
- Retrieval and answer-quality evaluation.
- Future agentic AI workflows and tool integration.

---

\<p align="center">   \<strong>Built with Python, Django and Generative AI ❤️\</strong> \</p>

\<p align="center">   \<i>ITResolve – Making IT Support Smarter with AI.\</i> \</p>
