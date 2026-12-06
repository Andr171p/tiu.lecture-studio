from typing import TypeVar
import json
import logging
import re

from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)
logger = logging.getLogger(__name__)


class Message(BaseModel):
    role: str
    content: str


class GenerationOptions(BaseModel):
    temperature: float = 0.2
    max_tokens: int = 8192


class StructuredGenerationError(RuntimeError):
    """Raised when the model returns unusable structured JSON."""


def _extract_json_object(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        return text[start : end + 1]
    return text


class OpenAICompatibleLanguageModel:
    def __init__(self, *, base_url: str, api_key: str, model: str) -> None:
        self._client = AsyncOpenAI(base_url=base_url, api_key=api_key or "local", timeout=180.0)
        self._model = model

    async def generate_structured(
        self,
        *,
        messages: list[Message],
        response_model: type[T],
        options: GenerationOptions | None = None,
    ) -> T:
        opts = options or GenerationOptions()
        schema = response_model.model_json_schema()
        prompt_messages = [
            *[{"role": m.role, "content": m.content} for m in messages],
            {
                "role": "system",
                "content": (
                    "Ответь только валидным JSON-объектом без markdown. "
                    f"Схема: {json.dumps(schema, ensure_ascii=False)[:4000]}"
                ),
            },
        ]

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                response = await self._client.chat.completions.create(
                    model=self._model,
                    messages=prompt_messages if attempt == 0 else [
                        *prompt_messages,
                        {
                            "role": "user",
                            "content": (
                                "Предыдущий ответ был невалидным JSON. "
                                "Верни полный валидный JSON-объект, без обрезки строк."
                            ),
                        },
                    ],
                    temperature=opts.temperature,
                    max_tokens=opts.max_tokens,
                    response_format={"type": "json_object"},
                )
                raw = response.choices[0].message.content or "{}"
                payload = json.loads(_extract_json_object(raw))
                return response_model.model_validate(payload)
            except (json.JSONDecodeError, ValidationError, KeyError, IndexError, TypeError) as exc:
                last_error = exc
                logger.warning("structured generation attempt %s failed: %s", attempt + 1, exc)

        raise StructuredGenerationError(str(last_error) if last_error else "structured generation failed")


class StubLanguageModel:
    """Deterministic structured output for tests and offline dev."""

    async def generate_structured(
        self,
        *,
        messages: list[Message],
        response_model: type[T],
        options: GenerationOptions | None = None,
    ) -> T:
        _ = (messages, options)
        defaults: dict[str, object] = {}
        for name, field in response_model.model_fields.items():
            annotation = field.annotation
            if annotation is int:
                defaults[name] = 3
            elif annotation is float:
                defaults[name] = 0.5
            elif annotation is str:
                defaults[name] = f"stub_{name}"
            elif annotation is bool:
                defaults[name] = False
            elif getattr(annotation, "__origin__", None) is list:
                defaults[name] = []
        return response_model.model_validate(defaults)
