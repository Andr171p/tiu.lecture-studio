# Lecture Studio — Frontend

SPA для локальной студии создания видеолекций из учебных материалов.

## Стек

- React 19 + TypeScript (strict), Vite, pnpm
- React Router 7, TanStack Query v5, Tailwind CSS v4
- Keycloak JS (PKCE), React Hook Form + Zod
- `@xyflow/react` + ELK — карта знаний

## Быстрый старт

```bash
cp .env.example .env
pnpm install
pnpm approve-builds   # разрешить esbuild, если pnpm запрашивает
pnpm dev
```

Приложение: `http://localhost:5173`. В dev режиме `/api` проксируется на `http://localhost:8000` (см. `vite.config.ts`).

## Сборка

```bash
pnpm build
pnpm preview
```

## Переменные окружения

| Переменная | Описание |
| --- | --- |
| `VITE_API_BASE_URL` | Базовый URL API (опционально; пусто = same-origin) |
| `VITE_KEYCLOAK_URL` | URL Keycloak |
| `VITE_KEYCLOAK_REALM` | Realm |
| `VITE_KEYCLOAK_CLIENT_ID` | Public client ID |

## Маршруты

- `/projects` — список проектов
- `/projects/new` — создание
- `/projects/:id/setup` — загрузка материалов и настройки
- `/projects/:id/analysis` — оценки, граф, утверждение
- `/projects/:id/editor` — редактор презентации
- `/projects/:id/production` — озвучка, аватар, экспорт

## Структура `src`

```text
app/          — bootstrap, router, providers, layouts
pages/        — композиция экранов
features/     — auth, projects, knowledge, authoring, production, jobs, artifacts
shared/       — api, config, ui, lib
```

Подробные соглашения — в `AGENTS.md`.