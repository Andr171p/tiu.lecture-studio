# Lecture Studio

Локальный AI-сервис для подготовки заключительных видеолекций из учебных материалов (PDF/DOCX/PPTX).

## Состав репозитория

| Путь | Назначение |
| --- | --- |
| [`lecture-studio.back`](lecture-studio.back) | FastAPI + TaskIQ backend (модульный монолит) |
| [`lecture-studio.front`](lecture-studio.front) | React SPA (Vite + Keycloak PKCE) |
| [`docker/`](docker) | Postgres, Redis, Keycloak, Ollama, media CLI |
| [`docs/`](docs) | Продукт, деплой, разработка |

## Быстрый старт разработчика

1. Инфраструктура: `docker compose up -d --wait postgres redis keycloak`
2. Backend: см. [`docs/development.md`](docs/development.md) и [`lecture-studio.back/.env.example`](lecture-studio.back/.env.example)
3. Frontend: `cd lecture-studio.front && pnpm install && pnpm dev`
4. Модели на GPU-сервере: [`docs/interfaces.md`](docs/interfaces.md)

## Документация

- [Продуктовая спецификация MVP](docs/PRODUCT_SPEC.md)
- [Локальная разработка](docs/development.md)
- [Развёртывание](docs/deployment.md)
- [Конфигурация](docs/configuration.md)
- [Интерфейсы Ollama / media / Keycloak](docs/interfaces.md)
- [Эксплуатация](docs/operations.md)

[Оглавление](docs/README.md) · [Шаблон `.env`](.env.example)
