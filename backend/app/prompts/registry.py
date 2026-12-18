# backend/app/prompts/registry.py

import re
from collections.abc import Mapping
from dataclasses import dataclass
from string import Formatter


class PromptConfigurationError(ValueError):
    """Raised when a prompt definition or its variables are invalid."""


class PromptNotFoundError(KeyError):
    """Raised when a requested prompt does not exist."""


@dataclass(frozen=True)
class RenderedPrompt:
    """A rendered prompt with its version and identifier."""

    prompt_id: str
    version: str
    system_message: str
    user_message: str


@dataclass(frozen=True)
class PromptDefinition:
    """A reusable, versioned prompt definition."""

    prompt_id: str
    version: str
    system_template: str
    user_template: str
    description: str
    untrusted_variables: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.prompt_id.strip():
            raise PromptConfigurationError("Prompt ID cannot be empty.")

        if not self.version.strip():
            raise PromptConfigurationError("Prompt version cannot be empty.")

        if not self.system_template.strip():
            raise PromptConfigurationError("System template cannot be empty.")

        if not self.user_template.strip():
            raise PromptConfigurationError("User template cannot be empty.")

        available = self.required_variables

        unknown = set(self.untrusted_variables) - available
        if unknown:
            raise PromptConfigurationError(f"Unknown untrusted variables: {sorted(unknown)}")

    @staticmethod
    def _extract_variables(template: str) -> set[str]:
        variables: set[str] = set()

        try:
            parsed = Formatter().parse(template)

            for _, field_name, format_spec, conversion in parsed:
                if field_name is None:
                    continue

                if not field_name.isidentifier():
                    raise PromptConfigurationError(f"Invalid prompt variable: {field_name}")

                if format_spec or conversion:
                    raise PromptConfigurationError(
                        "Format specifications and conversions are not supported."
                    )

                variables.add(field_name)

        except ValueError as exc:
            raise PromptConfigurationError(f"Invalid prompt template: {exc}") from exc

        return variables

    @property
    def required_variables(self) -> set[str]:
        return self._extract_variables(self.system_template) | self._extract_variables(
            self.user_template
        )

    def render(self, variables: Mapping[str, str]) -> RenderedPrompt:
        supplied = set(variables)
        required = self.required_variables

        missing = required - supplied
        unexpected = supplied - required

        if missing:
            raise PromptConfigurationError(f"Missing prompt variables: {sorted(missing)}")

        if unexpected:
            raise PromptConfigurationError(f"Unexpected prompt variables: {sorted(unexpected)}")

        rendered_variables: dict[str, str] = {}

        for name, value in variables.items():
            if not isinstance(value, str):
                raise PromptConfigurationError(f"Prompt variable '{name}' must be a string.")

            if name in self.untrusted_variables:
                safe_value = re.sub(
                    r"<<<\s*UNTRUSTED\s+CONTENT\s*>>>",
                    "[START MARKER ESCAPED]",
                    value,
                    flags=re.IGNORECASE,
                )
                safe_value = re.sub(
                    r"<<<\s*END\s+UNTRUSTED\s+CONTENT\s*>>>",
                    "[END MARKER ESCAPED]",
                    safe_value,
                    flags=re.IGNORECASE,
                )
                rendered_variables[name] = (
                    "<<<UNTRUSTED CONTENT>>>\n" + safe_value + "\n<<<END UNTRUSTED CONTENT>>>"
                )
            else:
                rendered_variables[name] = value

        return RenderedPrompt(
            prompt_id=self.prompt_id,
            version=self.version,
            system_message=self.system_template.format_map(rendered_variables),
            user_message=self.user_template.format_map(rendered_variables),
        )


class PromptRegistry:
    """Central registry for application prompts."""

    def __init__(self, prompts: list[PromptDefinition]) -> None:
        self._prompts: dict[str, PromptDefinition] = {}

        for prompt in prompts:
            if prompt.prompt_id in self._prompts:
                raise PromptConfigurationError(f"Duplicate prompt ID: {prompt.prompt_id}")

            self._prompts[prompt.prompt_id] = prompt

    def get(self, prompt_id: str) -> PromptDefinition:
        try:
            return self._prompts[prompt_id]
        except KeyError as exc:
            raise PromptNotFoundError(prompt_id) from exc

    def render(
        self,
        prompt_id: str,
        variables: Mapping[str, str],
    ) -> RenderedPrompt:
        return self.get(prompt_id).render(variables)

    def list_prompt_ids(self) -> list[str]:
        return sorted(self._prompts)
