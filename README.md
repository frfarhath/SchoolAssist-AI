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

## Phase 5: Baseline RAG with Groq

Phase 5 connects semantic retrieval to grounded answer generation.

### Pipeline

1. Accept a student question through `POST /api/v1/ask`.
2. Generate a query embedding using the existing Sentence Transformers provider.
3. Retrieve relevant document chunks from ChromaDB.
4. Filter results using the configured minimum similarity.
5. Construct a source-aware evidence context.
6. Render the existing versioned answer-generation prompt.
7. Generate a structured JSON response using Groq's OpenAI-compatible API.
8. Validate the response against the existing Pydantic answer schema.
9. Verify every citation's chunk, document, and supplied page metadata against retrieved evidence.
10. Return a safe insufficient-evidence response when evidence or citations are inadequate.

### Groq configuration

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
RAG_TOP_K=5
RAG_MIN_SIMILARITY=0.25
```

Keep the real API key in `.env`. Never commit `.env` or expose the key in logs.

The Python `openai` SDK dependency is used as an OpenAI-compatible HTTP client for Groq. Groq provides the answer-generation API.

### API example

```http
POST /api/v1/ask
Content-Type: application/json
```

```json
{
  "question": "How do I request leave from school?"
}
```

The response includes the answer, verified citations, source page references, evidence status, and model name.

### Phase 5 boundaries

This is the reliable baseline RAG pipeline. It does not yet implement autonomous query rewriting, iterative retrieval, LangGraph orchestration, or human review. Those capabilities belong to Phases 6 and 7.

### Run checks

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy backend/app
uv run pytest -q
```

## Phase 6: Agentic RAG with LangGraph

Phase 6 adds a stateful LangGraph workflow while preserving the original
single-pass baseline endpoint.

### Agentic workflow

1. Analyze the student's question and identify its intent.
2. Retrieve relevant school-document chunks from ChromaDB.
3. Evaluate evidence relevance, completeness, confidence and conflicts.
4. Rewrite weak search queries when evidence is insufficient.
5. Retry retrieval within the configured maximum.
6. Generate an answer only when evidence passes the confidence threshold.
7. Validate the final answer and its citations against retrieved evidence.
8. Return a safe insufficient-evidence response when the workflow cannot
   establish a reliable answer.

### LangGraph nodes

- `analyze_query`
- `retrieve_documents`
- `evaluate_evidence`
- `rewrite_query`
- `generate_answer`
- `validate_answer`
- `finalize_insufficient`

### Configuration

```env
RAG_AGENT_MAX_RETRIES=2
RAG_AGENT_MINIMUM_CONFIDENCE=0.60
```

Retries are bounded to prevent unending retrieval loops. Conflicting evidence
and clarification requirements are surfaced as escalation signals. Actual
human approval and durable pauses are implemented in Phase 7.

### API endpoints

- Baseline: `POST /api/v1/ask`
- Agentic: `POST /api/v1/agentic/ask`

The agentic response includes the answer, verified citations, intent,
search query, retrieval attempt count, evidence confidence and workflow trace.

### Phase 6 boundaries

This phase does not yet implement durable human approval, authentication,
authorization, advanced guardrails, evaluation dashboards or observability.
Those remain in subsequent phases.

## Phase 7: Durable Human-in-the-Loop

Phase 7 adds a separate checkpointed workflow for human clarification and
administrator review. The original baseline and Phase 6 agentic endpoints
remain available.

### Endpoints

- `POST /api/v1/agentic/runs` — start a durable run.
- `GET /api/v1/agentic/runs/{run_id}` — inspect run status and pending action.
- `POST /api/v1/agentic/runs/{run_id}/clarification` — resume a student clarification.
- `POST /api/v1/agentic/runs/{run_id}/review` — submit an administrator review.

### Configuration

```env
HITL_CHECKPOINT_PATH=backend/data/checkpoints/hitl.sqlite
HITL_MAX_CLARIFICATIONS=2
```

LangGraph checkpoints preserve interrupted workflow state in SQLite. A
review decision records an acknowledgement, rejection or escalation; it
does not convert insufficient or conflicting evidence into a verified answer.
Each run is associated with its creating user through the database-backed
run-owner record. Only an administrator session may submit an administrator
review.


## Phase 8: Guardrails and Security

Phase 8 adds defensive controls around student input, prompt boundaries,
HITL access and API request volume.

### Prompt-injection screening

Student questions are screened before baseline retrieval and before the
LangGraph workflow begins. Known instruction-override patterns are rejected
with a client error rather than sent to the model.

The detector is heuristic. It cannot identify every possible attack and
should not be treated as a complete security boundary.

### Untrusted document content

Student questions and retrieved document content remain untrusted prompt
variables. Prompt-boundary markers supplied inside untrusted text are escaped
before the content is inserted into the prompt.

Retrieved evidence remains subject to structured-output validation and
citation verification.

### Session authentication and authorization

Protected API endpoints use the individual `schoolassist_session` HttpOnly
cookie issued by `POST /api/v1/auth/login`. Session tokens are stored as
SHA-256 digests, expire, and can be revoked on logout. Browser state does not
supply the user's role; the backend loads the active user and enforces role
checks server-side.

Document management is administrator-only. Query history is scoped to the
current user, with administrator-wide visibility. HITL run reads and
clarifications are owner-scoped, and administrator review requires the
administrator role. Mutating browser requests are checked against the
configured frontend origin.

### API rate limiting

The application applies a configurable fixed-window rate limit per client
IP address. The health endpoint is exempt.

```env
API_RATE_LIMIT_REQUESTS=60
API_RATE_LIMIT_WINDOW_SECONDS=60
```

The current limiter is in-memory and applies independently in each process.
A multi-worker or horizontally scaled deployment should use a shared store
such as Redis. The application does not trust forwarded IP headers by default.

### Security boundaries

- Prompt-injection screening is heuristic, not guaranteed detection.
- Prompt delimiters do not make arbitrary document content trustworthy.
- Citation validation remains mandatory for grounded answers.
- Session authentication, server-side role checks and HITL run ownership are enforced by the API.
- Rate limiting is process-local until a shared backend is introduced.

### Phase 8 checks

```powershell
uv run ruff format .
uv run ruff check .
uv run mypy backend/app
uv run pytest -q
git diff --check
```

## Phase 9: Evaluation and Observability

Phase 9 introduces a deterministic evaluation framework and structured
execution telemetry.

### Evaluation

The evaluation implementation is located in `backend/app/evaluation/`.
The benchmark corpus and reviewed datasets are located in the repository-root
`evaluation/` directory.

The framework provides:
- Validated JSONL datasets using stable RIS document IDs and original PDF pages.
- Retrieval evaluation at the unique source-page level, including Precision@K,
  Recall@K, MRR, nDCG and evidence-passage overlap.
- Answer screening for required-fact coverage, citation precision/recall and
  abstention safety gates.
- An optional model-assisted answer rubric judge for correctness, faithfulness,
  relevancy and completeness; its scores still require human adjudication.
- Agentic workflow trace validation against the actual LangGraph transitions.
- Application authentication and authorization scenario definitions.
- Grouped development, validation and held-out test splits, plus JSON and
  Markdown reports.

The reviewed source package is retained in `evaluation/benchmark_reference/`.
The executable copies are in `evaluation/datasets/`. The original PDFs in
`evaluation/documents/source_documents/` remain authoritative. Runtime chunks
are mapped to stable benchmark IDs through source filenames and
`document_register.csv`; database-generated chunk IDs are not golden labels.

Validate the datasets, split manifests and PDF SHA-256 hashes:

```powershell
uv run python evaluation/scripts/run_benchmarks.py validate
```

Run retrieval evaluation against the local Chroma collection:

```powershell
uv run python evaluation/scripts/run_benchmarks.py retrieval --split development
```

Run answer and agentic evaluations with the configured Groq model:

```powershell
uv run python evaluation/scripts/run_benchmarks.py answers --split development
uv run python evaluation/scripts/run_benchmarks.py agentic --split development
```

Use `--split validation` for configuration selection and `--split test`
only for final held-out reporting. The agentic runner validates observable
graph traces; candidate workflow scenarios that require semantic decision,
tool-use or HITL assertions remain explicitly marked for human adjudication.

### Observability

The observability package is located in `backend/app/observability/`.

Structured JSON telemetry provides application-level visibility into baseline
RAG and agentic workflow execution. Allowlisted attributes include duration,
evidence counts, retries, confidence and execution outcomes. Arbitrary student
questions, answers and retrieved document content are not accepted as custom
telemetry attributes.

#### LangSmith tracing

Optional distributed tracing is integrated with LangSmith:

- LangGraph workflow execution is traced through a shared tracing context.
- Groq-compatible OpenAI API calls are instrumented using LangSmith's
  `wrap_openai` integration.
- Traces are grouped under the `schoolassist-agentic-rag` project by default.
- The LangSmith client is cached to avoid repeated initialization.
- Tracing is disabled when configuration is absent or disabled. Client
  initialization failures are logged without exposing credentials.

Configure tracing through environment variables:

```env
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=schoolassist-agentic-rag
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

Set `LANGSMITH_TRACING=false` to disable tracing. Keep the API key in the
local environment; never commit real credentials.

#### Privacy and verification

The LangSmith client is configured with `hide_inputs=True` and
`hide_outputs=True` to prevent model inputs and outputs from being captured
by the tracing client. Do not use real student questions, personal information
or confidential documents for manual tracing verification. Use synthetic test
data.

Run the focused tracing tests from the repository root:

```powershell
uv run pytest backend/tests/unit/test_langsmith_tracing.py -q
```

Inspect the configured project in the
[LangSmith dashboard](https://smith.langchain.com/).


### Phase 9 validation

```powershell
uv run ruff format .
uv run ruff check .
uv run mypy backend/app
uv run pytest -q
git diff --check
```

Evaluation limitations are documented in
`evaluation/README.md`. Deterministic lexical and trace metrics do not by
themselves establish semantic correctness or factual faithfulness.


## Role-based accounts and invitations

SchoolAssist uses individual accounts. Public self-registration is disabled.

### Initial administrator

1. Copy `.env.example` to `.env` and configure `DATABASE_URL`.
2. Start PostgreSQL and apply migrations from the repository root:

```powershell
uv run alembic upgrade head
```

3. Create the first administrator. The command prompts for the password twice so it is not placed in PowerShell history:

```powershell
uv run python backend/app/cli.py create-admin --email admin@your-school.edu --name "School Administrator"
```

### Invitation email (Resend)

Configure these values in the root `.env` file. Keep the API key private and do not commit it.

```env
FRONTEND_URL=http://localhost:5173
COOKIE_SECURE=false
RESEND_API_KEY=re_your_private_key
RESEND_FROM_EMAIL=SchoolAssist <accounts@your-verified-domain.example>
```

Verify the sending domain in Resend before sending real invitations. In production, set `COOKIE_SECURE=true` and use HTTPS. `FRONTEND_URL` must exactly match the browser origin used to access the frontend.

After the first administrator signs in, open **Staff accounts** to create Teacher and Staff accounts, promote or demote roles, deactivate accounts, and resend pending invitations. Invitation links are single-use and expire after 24 hours. Passwords are never emailed.

### Account security model

- Passwords are stored as salted scrypt hashes; session tokens are random, stored only as SHA-256 hashes, and delivered in HttpOnly, SameSite=Strict cookies.
- Sessions expire after 14 days. Logout and account deactivation revoke active sessions.
- RAG, agentic RAG, history, documents and human-in-the-loop routes require authenticated sessions. Document management and administrator review require the Administrator role.
- Query history is scoped to the signed-in user, while Administrators can review all recorded questions. Human-in-the-loop run references are checked against their recorded owner; Administrators can review the shared queue.
- The final active Administrator cannot be demoted or deactivated.
- Resend delivery failure does not delete the account; the administrator can retry the invitation from Staff accounts.


## Persistent AI conversations and human assistance

Administrators, staff and teachers each have private, persistent AI conversations. The chat sidebar lists that user's previous conversations; starting a new chat creates a separate conversation. Messages are stored in PostgreSQL and the conversation endpoint uses the existing LangGraph Agentic RAG workflow.

The agent continues to analyze the question, plan and retry retrieval within configured bounds, evaluate evidence, generate grounded answers and validate citations. If it cannot establish sufficient evidence, it records a human-assistance request linked to the original conversation.

Administrators can view the assistance inbox, reply directly or assign a request to an active staff member or teacher. Assigned users can respond in the same conversation. The requester sees the human response in their original chat. Human replies are not automatically added to the document knowledge base.

### Conversation and assistance endpoints

- `GET/POST /api/v1/conversations`
- `GET /api/v1/conversations/{conversation_id}`
- `POST /api/v1/conversations/{conversation_id}/messages`
- `GET /api/v1/assistance`
- `GET /api/v1/assistance/{request_id}`
- `POST /api/v1/assistance/{request_id}/assign` (administrator only)
- `POST /api/v1/assistance/{request_id}/reply` (administrator or assigned person)

After pulling the update, apply the database migration:

```powershell
uv run alembic upgrade head
```

The GitHub Actions quality workflow checks backend linting, typing and tests, validates the evaluation corpus, and builds the frontend with TypeScript and Vite.
