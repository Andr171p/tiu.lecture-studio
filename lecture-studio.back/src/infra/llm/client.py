from typing import TypeVar

import json

from openai import AsyncOpenAI
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class Message(BaseModel):
    role: str
    content: str


class GenerationOptions(BaseModel):
    temperature: float = 0.2
    max_tokens: int = 4096


class OpenAICompatibleLanguageModel:
    def __init__(self, *, base_url: str, api_key: str, model: str) -> None:
        self._client = AsyncOpenAI(base_url=base_url, api_key=api_key or "local")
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
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            temperature=opts.temperature,
            max_tokens=opts.max_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": response_model.__name__,
                    "schema": schema,
                    "strict": True,
                },
            },
        )
        raw = response.choices[0].message.content or "{}"
        return response_model.model_validate(json.loads(raw))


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
