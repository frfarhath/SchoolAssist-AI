# backend/app/rag/llm.py

import json
from typing import Any, Protocol, cast

from langsmith.wrappers import wrap_openai
from openai import AsyncOpenAI, BadRequestError
from pydantic import BaseModel

from app.rag.exceptions import AnswerGenerationError


class AnswerGenerator(Protocol):
    """Provider-independent interface for answer generation."""

    async def generate(self, system_message: str, user_message: str) -> str:
        """Generate a response from system and user messages."""


def _make_strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Normalize a Pydantic JSON schema for Groq strict structured outputs."""

    def normalize(value: Any) -> Any:
        if isinstance(value, list):
            return [normalize(item) for item in value]

        if not isinstance(value, dict):
            return value

        result = {
            key: normalize(item)
            for key, item in value.items()
            if key not in {"title", "default"}
        }

        if result.get("type") == "object":
            properties = result.get("properties", {})
            result["required"] = list(properties.keys())
            result["additionalProperties"] = False

        return result

    return cast(dict[str, Any], normalize(schema))


class GroqAnswerGenerator:
    """Groq implementation with strict structured-output support."""

    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self, api_key: str, model: str) -> None:
        if not api_key.strip():
            raise ValueError("Groq API key cannot be empty.")
        if not model.strip():
            raise ValueError("Groq model cannot be empty.")

        self.model = model
        self._client = wrap_openai(
            AsyncOpenAI(
                api_key=api_key,
                base_url=self.BASE_URL,
            )
        )

    async def generate(self, system_message: str, user_message: str) -> str:
        """Generate a JSON object using the legacy JSON mode."""

        try:
            response = await self._client.responses.create(
                model=self.model,
                instructions=(
                    system_message
                    + "\n\nReturn one valid JSON object only."
                ),
                input=(
                    user_message
                    + "\n\nReturn one valid JSON object only."
                ),
                text={"format": {"type": "json_object"}},
            )

            output = response.output_text

            if not output or not output.strip():
                raise AnswerGenerationError("Groq returned an empty response.")

            return output

        except AnswerGenerationError:
            raise
        except Exception as exc:
            detail = f"{type(exc).__name__}: {str(exc)[:500]}"
            raise AnswerGenerationError(
                f"Groq answer generation failed: {detail}"
            ) from exc

    async def generate_structured(
        self,
        system_message: str,
        user_message: str,
        schema: type[BaseModel],
    ) -> str:
        """Generate structured output with a JSON-mode compatibility fallback."""

        json_schema = _make_strict_schema(schema.model_json_schema())

        try:
            try:
                response = await self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                system_message
                                + "\n\nFollow the supplied JSON schema exactly."
                            ),
                        },
                        {
                            "role": "user",
                            "content": user_message,
                        },
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": schema.__name__.lower(),
                            "strict": True,
                            "schema": json_schema,
                        },
                    },
                )

                output = response.choices[0].message.content

            except BadRequestError as exc:
                error_code = getattr(exc, "code", None)
                error_text = str(exc).lower()
                compatibility_errors = {
                    "output_parse_failed",
                    "json_validate_failed",
                }
                is_compatibility_failure = (
                    error_code in compatibility_errors
                    or any(code in error_text for code in compatibility_errors)
                )
                if not is_compatibility_failure:
                    raise

                # Compatibility fallback for models that fail Groq's
                # strict JSON-schema output parser.
                schema_instructions = json.dumps(
                    json_schema,
                    ensure_ascii=False,
                )

                response = await self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                system_message
                                + "\n\nReturn exactly one valid JSON object. "
                                + "Do not include markdown or explanatory text. "
                                + "The JSON object must conform to this schema: "
                                + schema_instructions
                            ),
                        },
                        {
                            "role": "user",
                            "content": user_message,
                        },
                    ],
                    response_format={"type": "json_object"},
                )

                output = response.choices[0].message.content

            if not output or not output.strip():
                raise AnswerGenerationError(
                    "Groq returned an empty structured response."
                )

            return output

        except AnswerGenerationError:
            raise
        except Exception as exc:
            detail = f"{type(exc).__name__}: {str(exc)[:500]}"
            raise AnswerGenerationError(
                f"Groq structured generation failed: {detail}"
            ) from exc
