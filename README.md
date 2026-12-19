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
HITL_ADMIN_TOKEN=replace_with_a_long_random_secret
```

Keep the administrator token in `.env`, never commit it, and configure it
before enabling administrator review. The review endpoint fails closed if
the token is absent or incorrect.

LangGraph checkpoints preserve interrupted workflow state in SQLite. A
review decision records an acknowledgement, rejection or escalation; it
does not convert insufficient or conflicting evidence into a verified answer.

The administrator token is a basic shared-secret gate, not full identity
management or role-based access control. Those require the authentication
and database work planned for later phases.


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

### HITL access

All HITL run endpoints require the `X-Access-Token` header.

Administrator review additionally requires `X-Admin-Token`.

Configure both secrets in `.env`:

```env
HITL_ACCESS_TOKEN=use_a_long_random_secret
HITL_ADMIN_TOKEN=use_a_different_long_random_secret
```

These shared tokens are basic access gates. They do not provide individual
student identities, per-user run ownership, or full role-based access control.
Do not expose these tokens in browser code or public repositories.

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
- HITL shared tokens are not a replacement for identity and RBAC.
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

The evaluation package is located in `backend/app/evaluation/`.

It provides:
- Validated, versioned JSON evaluation datasets.
- Dataset validation for unique case IDs and expected chunk IDs.
- Retrieval metrics: Precision@K, Recall@K, Hit Rate@K and MRR.
- Answer metrics: citation validity, citation coverage and abstention
  accuracy.
- Lexical expected-answer keyword coverage.
- Per-case and aggregate JSON reports.
- An asynchronous runner that uses the existing baseline RAG service,
  vector store and configured similarity threshold.

Evaluation datasets belong under `backend/evaluation/`. Use reviewed
school-policy questions and actual chunk IDs from the indexed corpus.
See `backend/evaluation/README.md` for the dataset format, execution
example, metric definitions and limitations.

The evaluation runner currently evaluates baseline RAG. It does not
claim to evaluate the LangGraph agentic workflow.

### Observability

The observability package is located in `backend/app/observability/`.

Structured JSON telemetry is emitted for baseline RAG and agentic
workflow execution. Allowlisted attributes include duration, evidence
counts, retries, confidence and execution outcomes. Arbitrary student
questions, answers and retrieved document content are not accepted as
telemetry attributes.

These logs provide application-level execution visibility. Centralized
monitoring, distributed tracing and production metrics infrastructure
remain future deployment concerns.

### Phase 9 validation

```powershell
uv run ruff format .
uv run ruff check .
uv run mypy backend/app
uv run pytest -q
git diff --check
```

Evaluation limitations are documented in
`backend/evaluation/README.md`. Deterministic metrics and citation-ID
checks do not independently establish semantic correctness or factual
faithfulness.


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
