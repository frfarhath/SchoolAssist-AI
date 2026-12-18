# SchoolAssist AI

An Agentic RAG school policy and student support assistant.

## Technology

- Python 3.12
- uv
- FastAPI
- Pydantic v2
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

## Quality checks

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy backend/app
uv run pytest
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