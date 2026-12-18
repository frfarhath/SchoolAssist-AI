# SchoolAssist AI

An Agentic RAG school policy and student support assistant.

## Technology

- Python 3.12
- uv
- FastAPI
- Pydantic v2
- pypdf
- python-docx
- Pytest
- Ruff
- mypy

## Setup

```powershell
uv sync --python 3.12
Copy-Item .env.example .env
```

## Run the backend

```powershell
uv run uvicorn app.main:app --app-dir backend --reload
```

Health endpoint:

http://127.0.0.1:8000/health

API documentation:

http://127.0.0.1:8000/docs

## Document ingestion

The Phase 2 ingestion pipeline supports PDF and DOCX documents.

It provides:

- Document validation
- PDF and DOCX text extraction
- Text normalization
- Metadata extraction
- SHA-256 content hashing
- Duplicate detection against supplied known hashes
- Structured ingestion results and errors

OCR for scanned PDFs, persistent document storage, and document version history will be implemented in later phases.

## Quality checks

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy backend/app
uv run pytest -v
```

## Development roadmap

1. Project Foundation
2. Document Ingestion
3. Chunking and Vector Database
4. Prompt Engineering and Management
5. Baseline RAG
6. Agentic RAG with LangGraph
7. Human-in-the-Loop
8. Guardrails and Security
9. Evaluation and Observability
10. Database and Backend API
11. Frontend
12. Comprehensive Testing
13. Docker and Deployment

## Phase 3: Chunking, Embeddings and Vector Search

Phase 3 introduces the document chunking and semantic retrieval foundation.

### Components

- Character-based chunking with configurable overlap.
- Deterministic chunk IDs and document-version metadata.
- Page-level source metadata for citation traceability.
- Sentence Transformers embedding provider.
- Default embedding model: `sentence-transformers/all-MiniLM-L6-v2`.
- Persistent ChromaDB vector storage using cosine distance.
- Semantic search with configurable result count.
- Metadata-filtered retrieval.
- Document-version deletion and chunk upsert.

### Configuration

```env
EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=1000
CHUNK_OVERLAP=150
CHROMA_PERSIST_DIRECTORY=backend/data/vectorstore
```

### Important design decisions

The embedding provider is separated from the vector database. This allows tests to use deterministic fake embeddings without downloading a machine-learning model.

ChromaDB stores vectors and source metadata. The application generates embeddings and passes them to ChromaDB explicitly.

The vector store is not yet connected to the question-answering pipeline. Retrieval orchestration, prompt construction, citations and grounded generation are introduced in later phases.

### Run checks

```powershell
uv run ruff check .
uv run mypy backend/app
uv run pytest -q
```

## Phase 4: Prompt Engineering and Management

Phase 4 introduces centralized and versioned prompt management.

### Prompt components

- Central prompt registry.
- Versioned prompt definitions.
- Query analysis prompt.
- Evidence evaluation prompt.
- Grounded answer generation prompt.
- Strict prompt variable validation.
- Explicit separation of system instructions and user content.
- Untrusted-content boundaries for student questions and retrieved documents.
- Pydantic schemas for structured LLM outputs.
- Heuristic prompt-injection assessment.

### Prompt versions

The initial prompt definitions use version `v1.0.0`.

Prompt IDs:

- `query_analysis`
- `evidence_evaluation`
- `answer_generation`

### Structured output schemas

- `QueryAnalysisResult`
- `EvidenceEvaluationResult`
- `GroundedAnswerResult`
- `CitationReference`

### Security considerations

Student questions and retrieved document contents are treated as untrusted input.

Prompt-injection detection is a heuristic signal, not a complete security solution. Stronger enforcement, permissions, output validation and adversarial testing are part of the later guardrails and security phase.

### Architecture decision

The prompt registry is independent of the LLM provider. It can later be connected to Gemini or another compatible model without coupling prompt definitions to the provider implementation.

### Run Phase 4 checks

```powershell
uv run ruff check .
uv run mypy backend/app
uv run pytest -q
```
