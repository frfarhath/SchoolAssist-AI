# backend/app/agentic/factory.py

from app.agentic.workflow import AgenticRAGWorkflow
from app.core.config import get_settings
from app.rag.exceptions import RAGConfigurationError
from app.rag.factory import create_rag_service


def create_agentic_rag_workflow() -> AgenticRAGWorkflow:
    """Create the configured LangGraph Agentic RAG workflow."""

    settings = get_settings()

    if settings.groq_api_key is None:
        raise RAGConfigurationError(
            "GROQ_API_KEY is not configured. Add it to the project .env file."
        )

    return AgenticRAGWorkflow(
        rag_service=create_rag_service(),
        max_retries=settings.rag_agent_max_retries,
        minimum_confidence=settings.rag_agent_minimum_confidence,
    )
