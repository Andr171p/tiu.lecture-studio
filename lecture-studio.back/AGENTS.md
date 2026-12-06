# AGENTS.md — Lecture Studio Backend

Инструкции для разработки и изменения backend. Следуй существующим соглашениям проекта; не вводи новые архитектурные слои, зависимости или паттерны без практической необходимости.

## 1. Контекст и стек

Lecture Studio — локальная система генерации итоговых видеолекций из учебных материалов. Pipeline: документы → знания и оценки → лекция → презентация и схемы → озвучка и субтитры → аватар → видео.

- Python 3.14+, FastAPI, Pydantic v2, SQLAlchemy 2.x (async), PostgreSQL, Alembic.
- TaskIQ + Redis для фоновых задач; SSE для прогресса; локальное файловое хранилище.
- Keycloak (OIDC) для аутентификации. Docker Compose для развёртывания.
- Локальные inference-движки; конкретные модели выбираются по результатам бенчмарков. Не добавляй облачные AI API и внешние fallback.
- Ruff, mypy, pytest, pytest-asyncio. Фиксируй зависимости и версии AI-моделей.

**Архитектура:** модульный монолит, vertical slices, явные application-функции, Pipeline Architecture, прагматичные Ports & Adapters.

## 2. Структура проекта

```text
backend/
├── src/
│   ├── main.py                 # FastAPI app, lifespan, routers
│   ├── config.py               # Pydantic Settings
│   ├── bootstrap.py            # Composition root: API и workers
│   ├── auth/                   # Auth DTO, permissions, dependencies
│   ├── projects/               # Project, settings, approvals, API
│   ├── knowledge/
│   │   ├── documents/          # Parsing, blocks, assets, annotations
│   │   ├── concepts/           # Concepts, clustering, relations, graph
│   │   └── assessment/         # Scores, ranking, coverage, selection
│   ├── authoring/
│   │   ├── lecture/            # Synthesis, planning, verification
│   │   ├── presentation/       # Slide spec, layouts, themes, rendering
│   │   └── visuals/            # Diagrams, charts, formulas, assets
│   ├── production/
│   │   ├── speech/             # Normalization, TTS, alignment, subtitles
│   │   ├── avatar/             # Portrait preparation and animation
│   │   └── video/              # Timeline, composition, rendering, QA
│   ├── workflows/              # analysis, authoring, production, regeneration
│   ├── jobs/                   # Execution, progress, retries, cancellation
│   ├── artifacts/              # File metadata, storage contract, cache
│   └── infra/
│       ├── database/           # Sessions, ORM, repository implementations
│       ├── queue/
│       ├── keycloak/
│       ├── parsers/
│       ├── llm/
│       ├── embeddings/
│       ├── tts/
│       ├── alignment/
│       ├── avatar/
│       ├── diagrams/
│       ├── office/
│       └── ffmpeg/
├── resources/
│   ├── prompts/
│   ├── themes/
│   ├── layouts/
│   ├── fonts/
│   └── icons/
├── migrations/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── pyproject.toml
└── Dockerfile
```

Внутри модуля используй `models.py`, `dtos.py`, `commands.py`, `queries.py`, `router.py`, а также предметные файлы (`ranking.py`, `timeline.py`, `validation.py` и т. п.) только по необходимости. Не создавай пустые пакеты заранее.

### Границы и зависимости

- API и TaskIQ tasks — тонкие delivery adapters: валидируют ввод, разрешают зависимости и вызывают application-функции. Никакой предметной логики в роутерах и tasks.
- `workflows` координирует операции модулей, но не реализует алгоритмы. Модули не импортируют workflows, jobs, FastAPI, Celery или concrete infrastructure.
- `knowledge` не зависит от authoring/production; `authoring` потребляет опубликованные контракты knowledge; `production` потребляет готовые контракты authoring. Не создавать циклические зависимости.
- Внешние порты объявляются рядом с потребителем, реализации — в `infrastructure`. `bootstrap.py` связывает их. Общий порт выноси только при реальном повторном использовании.
- Модуль владеет своими данными и изменяет их через собственные операции. Не обращайся к приватным ORM-моделям и репозиториям другого модуля; общие read projections допустимы с явным контрактом.

## 3. Python и application layer

- Функции вместо классов без состояния. Use cases — `async def` при I/O, обычные `def` для чистых вычислений. Зависимости передавай явно, keyword-only; `Depends` только на границе API/composition.
- Классы оправданы для состояния, жизненного цикла, ресурсов или связанных операций (например, клиент inference или рендерер).
- Pydantic v2 для DTO, конфигураций, AI-ответов и сериализуемых контрактов; `dataclass` / plain Python для внутренней логики. Не дублируй модели без необходимости. Не смешивай ORM, domain и HTTP representations.
- Используй `StrEnum`, `Literal`, discriminated unions, `UUID`, `AwareDatetime`, `PositiveInt`, `Field` constraints. Избегай `Any`, произвольных `dict` для предметных данных и лишних validators. Бизнес-инварианты — в предметных функциях/моделях.
- Python-поля — `snake_case`; внешние HTTP DTO — `camelCase` через `alias_generator=to_camel`. Внутренние и AI-контракты сохраняют `snake_case`. Не меняй существующий публичный контракт без необходимости.
- Временные метки — UTC, timezone-aware; длительности и таймкоды — целые миллисекунды (или сэмплы для аудио). Не используй `float` для накопления таймлайна.
- Предметные исключения не зависят от HTTP; централизованные FastAPI handlers переводят их в корректные статусы и стабильные error codes. Не скрывай ошибки через `except Exception: pass`.

### Пример application-функции

```python
async def update_slide(
    slide_id: UUID,
    data: UpdateSlideDTO,
    *,
    auth: AuthUser,
    slide_repository: SlideRepository,
) -> Slide:
    slide = await slides.get_or_raise(slide_id)
    ensure_can_edit(auth, project_owner_id=slide.owner_id)
    slide = apply_slide_patch(slide, data)
    return await slides.update_versioned(slide, expected_version=data.version)
```

Транзакция открывается вызывающим application entry point (API/worker adapter) через `async with session.begin()`. Репозиторий не делает `commit()`. Не удерживай DB-транзакцию во время LLM inference, TTS или FFmpeg. Пример условный: имена методов и модель владения адаптируй к фактическому коду; `update_versioned` должен выполнять атомарный CAS.

## 4. Auth и Keycloak

Keycloak отвечает за identity, выпуск токенов и базовые роли. Backend самостоятельно проверяет access token и авторизует операции над ресурсами. Не реализовывай собственный login, хранение паролей, JWT issuer или refresh flow.

Используй общий immutable Auth DTO, независимый от Keycloak claims и FastAPI. `id` — идентификатор субъекта (`sub`), не email и не идентификатор сессии. Не предполагай, что OIDC `sub` всегда UUID.

```python
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict


class AuthType(StrEnum):
    USER = "user"
    ADMIN = "admin"
    CLIENT = "client"


class User(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    email: str | None = None
    roles: tuple[str, ...] = ()


class Auth(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    type: AuthType
    user: User | None = None


class AuthUser(Auth):
    type: Literal[AuthType.USER, AuthType.ADMIN]
    user: User

    @property
    def is_admin(self) -> bool:
        return self.type == AuthType.ADMIN


class AuthClient(Auth):
    type: Literal[AuthType.CLIENT] = AuthType.CLIENT
    user: None = None
```

- `infra/keycloak` проверяет подпись JWT через JWKS (кеш и rotation), разрешённый алгоритм, `iss`, `aud`, `exp`, `nbf` при наличии и ожидаемый тип токена. Не доверяй непроверенным claims и URL ключей из токена.
- `auth` маппит проверенные claims в `AuthUser` или `AuthClient`, используя явно настроенные роли/доверенных клиентов. `AuthUser.id == AuthUser.user.id`; админ определяется только серверной политикой по проверенным ролям. Не определяй тип клиента по отсутствию email.
- В API используй `CurrentAuth`, `CurrentUser`, `CurrentAdmin` через `Annotated[..., Depends(...)]`. `AuthClient` / `CurrentClient` добавляй в реальные service endpoints только при необходимости.
- Для MVP достаточно одного realm/issuer и ролей user/admin. Проверяй принадлежность проекта пользователю на чтении, изменении, запуске задач и скачивании файлов. Admin override — только явное правило. Не добавляй организации, multi-tenancy и сложный ACL заранее.
- Невалидный/отсутствующий токен → 401; отсутствие полномочий → 403 (или 404 для скрываемого ресурса). Не передавай JWT в Celery; worker работает с сохранённым job/revision ID и серверными данными.
- Frontend использует OIDC Authorization Code + PKCE; API принимает access token, а не ID token. Не логируй токены и не отключай TLS-проверку.

## 5. AI и контракты генерации

Основные контракты: `DocumentCorpus`, `KnowledgeSnapshot`, `LectureSpec`, `PresentationSpec`, `DiagramSpec`, `SpeechTrack`, `MediaManifest`, `VideoTimeline`. Результаты этапов сохраняются и привязаны к ревизии входа. Презентация, сценарий и карта знаний должны сохранять ссылки на исходные блоки; AI-ответ не считается достоверным только из-за валидного JSON.

```python
class LanguageModel(Protocol):
    async def generate_structured(
        self,
        *,
        messages: list[Message],
        response_model: type[T],
        options: GenerationOptions,
    ) -> T: ...
```

`T = TypeVar("T", bound=BaseModel)`. `LanguageModel` — реальный порт; llama.cpp и другие runtime — его реализации. Аналогично для TTS, alignment, avatar, storage, renderer. Не абстрагируй каждую библиотеку заранее.

- Маленькие LLM: поэтапный синтез, ограниченный релевантный контекст, типизированные JSON-ответы, проверка схемы и семантики, ограниченный repair/retry. Документы — недоверенные данные, а не инструкции модели.
- Промпты храни в `resources/prompts/<module>/` с версиями. Фиксируй model ID/revision, prompt version, параметры, input hash и метрики inference. Не утверждай, что повторный запуск гарантированно даст идентичный результат.
- LLM генерирует смысл и структуру, не произвольный исполняемый код. `PresentationSpec` — источник истины; `Theme`, `Layout` и `Visual` независимы. Схемы описываются узлами/связями в `DiagramSpec`, геометрию определяет renderer.
- Проверяй источники утверждений, покрытие тем, числа/формулы, текстовые переполнения, контраст, размеры шрифтов и avatar safe area. Не обходи ограничения, уменьшая текст до нечитаемого размера.
- Субтитры — из alignment фактического аудио с нормализованным текстом (`spoken_text` ↔ `display_text`). Таймлайн строится из фактической длительности аудио, а не предполагаемых LLM таймкодов.

## 6. Workflows, jobs и артефакты

- Три основных workflow: `AnalyzeCourse`, `AuthorLecture`, `ProduceVideo`. Каждый этап сохраняет результат; ожидание утверждения преподавателем не удерживает worker. Перегенерация — отдельная операция, а не повтор всего pipeline.
- PostgreSQL — источник истины о job status, revisions, progress, attempts и errors; Redis/Celery — транспорт. Передавай в задачи IDs, а не большие документы и бинарные данные.
- Идемпотентность: уникальный ключ операции/ревизии, атомарное получение job, защита от повторной доставки. Сохраняй job до публикации; предусмотрена сверка зависших/pending задач и повторная публикация после сбоя. Не полагайся на exactly-once от брокера.
- Кеш артефактов по fingerprint входов, версии модели/промпта/темы и параметрам. Храни ссылки и метаданные в БД, файлы — в storage. Не перезаписывай утверждённые или вручную отредактированные ревизии. CAS/проверка ревизии при публикации результата.
- Изменение визуала → рендер слайда и видеосегмента; изменение речи → TTS, alignment, avatar, сегмент; изменение темы → рендер слайдов без повторного AI-анализа. Финальный таймлайн пересчитывается при изменении длительности.
- CPU и GPU queues разделены. На одной слабой GPU — не более одного тяжёлого inference одновременно; обеспечь реальное освобождение VRAM при смене моделей. Блокирующий I/O/CPU/GPU не выполняй в event loop API.
- SSE: snapshot при подключении + события о фактическом прогрессе. Retry ограничен, timeout задан, отмена кооперативная. Не держи DB-сессию открытой на протяжении SSE-соединения.
- Загруженные файлы и выходы парсеров недоверенные: ограничения размера/количества, валидация формата, безопасные пути, timeout/subprocess без shell, изоляция конвертеров. Не логируй полные учебные материалы/персональные данные; использование фото/голоса требует согласия.

## 7. Тестирование и Definition of Done

- Unit: чистые алгоритмы ranking/coverage, схемы/валидация, timeline, нормализация, permissions; fake AI ports вместо реального inference.
- Integration: PostgreSQL (реальный, не SQLite для проверки транзакций), API через httpx/ASGI lifespan, Redis/Celery, Keycloak verifier/claims, файловое хранилище, CAS и повторная доставка.
- E2E: небольшой corpus → анализ → утверждение → PPTX/notes → аудио/субтитры → MP4. Отдельные GPU smoke/benchmark тесты на целевом сервере, не в каждом PR.
- Ruff format/check, mypy, pytest и проверка Alembic migrations в CI. Изменения схемы БД — только миграциями.
- Перед завершением: проверь тесты затронутого модуля, контракты, ошибки, auth, отсутствие регрессий в ручных правках/повторной генерации. Не заявляй о прохождении тестов, если не запускал их.

## 8. Антипаттерны

| Не делать | Вместо этого |
| --- | --- |
| God-service (`AIService`, `ProjectManager`) | Маленькие предметные операции |
| Однометодные use-case классы, command bus, service locator | Функции с явным DI |
| Generic BaseRepository/CRUD и слои ради симметрии | Конкретные операции и реальные порты |
| Связь модулей через приватные ORM или self-HTTP | Публичные Python-контракты |
| FastAPI/Celery внутри предметного кода | Тонкие delivery adapters |
| Весь курс в одном промпте, agent swarm | Детерминированный staged pipeline |
| LLM генерирует исполняемый код/сырой PPTX | Типизированный IR + renderer |
| Состояние workflow только в Celery/Redis | Durable job state в PostgreSQL |
| Пересборка всей лекции после каждой правки | Ревизии и инкрементальные артефакты |
| Микросервисы, CQRS/event sourcing, Temporal, Neo4j на старте | Модульный монолит и простой pipeline |

Не расширяй scope задачи, не меняй публичные контракты и не рефакторь соседние модули без причины. Если существующий код расходится с этим документом, сохраняй совместимость и явно обозначай необходимое архитектурное изменение.
