# backend/app/rag/factory.py

from app.core.config import get_settings
from app.prompts.templates import create_default_prompt_registry
from app.rag.exceptions import RAGConfigurationError
from app.rag.llm import GroqAnswerGenerator
from app.rag.service import RAGService
from app.vectorstore.factory import create_vector_store


def create_rag_service() -> RAGService:
    """Construct the configured baseline RAG service."""

    settings = get_settings()

    if settings.groq_api_key is None:
        raise RAGConfigurationError(
            "GROQ_API_KEY is not configured. Add it to the project .env file."
        )

    generator = GroqAnswerGenerator(
        api_key=settings.groq_api_key.get_secret_value(),
        model=settings.groq_model,
    )

    return RAGService(
        vector_store=create_vector_store(),
        answer_generator=generator,
        prompt_registry=create_default_prompt_registry(),
        model_name=settings.groq_model,
        top_k=settings.rag_top_k,
        minimum_similarity=settings.rag_min_similarity,
    )
