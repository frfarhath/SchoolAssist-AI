# backend/app/rag/llm.py

from typing import Protocol

from openai import AsyncOpenAI

from app.rag.exceptions import AnswerGenerationError


class AnswerGenerator(Protocol):
    """Provider-independent interface for answer generation."""

    async def generate(self, system_message: str, user_message: str) -> str:
        """Generate a response from system and user messages."""


class GroqAnswerGenerator:
    """Groq implementation using its OpenAI-compatible Responses API."""

    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self, api_key: str, model: str) -> None:
        if not api_key.strip():
            raise ValueError("Groq API key cannot be empty.")
        if not model.strip():
            raise ValueError("Groq model cannot be empty.")

        self.model = model
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=self.BASE_URL,
        )

    async def generate(self, system_message: str, user_message: str) -> str:
        try:
            json_instructions = (
                "\n\nOutput requirement: Return one valid JSON object only. "
                "Do not include Markdown fences, explanations outside the JSON, "
                "or any other text. The response must be valid JSON."
            )

            response = await self._client.responses.create(
                model=self.model,
                instructions=system_message + json_instructions,
                input=user_message + json_instructions,
                text={"format": {"type": "json_object"}},
            )

            output = response.output_text

            if not output or not output.strip():
                raise AnswerGenerationError("Groq returned an empty response.")

            return output

        except AnswerGenerationError:
            raise
        except Exception as exc:
            raise AnswerGenerationError(
                "The answer generation provider could not complete the request."
            ) from exc
