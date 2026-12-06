# Локальная разработка (Phase 5)

Инструкция для запуска Lecture Studio на рабочей машине: инфраструктура в Docker, API и воркер на хосте, SPA через Vite.

## 1. Инфраструктура

Из корня репозитория поднимите PostgreSQL, Redis и Keycloak (realm `lecture-studio` импортируется при первом старте):

```sh
docker compose up -d --wait postgres redis keycloak
```

Скопируйте [`.env.example`](../.env.example) в `.env` и задайте `DATABASE_URL`, `REDIS_URL`, параметры Keycloak и `CORS_ORIGINS` (для Vite обычно `http://127.0.0.1:5173`).

Опционально: модели Ollama и медиазадачи — см. [конфигурацию](configuration.md) и [интерфейсы](interfaces.md). Для LLM/embeddings без публикации API в интернет используйте SSH-туннель к серверу с Ollama:

```sh
ssh -L 8181:127.0.0.1:8181 user@gpu-host
```

Укажите в `.env` backend URL прокси (`LLM_BASE_URL` и т. п. по шаблону).

## 2. Backend

```sh
cd lecture-studio.back
py -3.14 -m pip install -e ".[dev]"
py -3.14 -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Для интеграционных тестов и локальной отладки без Keycloak задайте `AUTH_DISABLED=1` (см. `config.py` и фикстуры в `tests/`).

Воркер TaskIQ (если нужны фоновые workflow в Redis, а не fallback через `BackgroundTasks`):

```sh
py -3.14 -m taskiq worker worker:broker
```

Медиапайплайн (TTS, alignment, avatar) на чистой машине можно оставить на SSH-заглушке `infra/media_ssh` — produce завершится с placeholder-видео.

## 3. Frontend

```sh
cd lecture-studio.front
pnpm install
pnpm dev
```

Переменная `VITE_API_BASE_URL` (см. `lecture-studio.front/.env.example`) должна указывать на API, например `http://127.0.0.1:8000`, либо оставьте пустой при проксировании через Vite/Nginx.

Сборка:

```sh
pnpm build
```

## 4. Проверка на сервере после `git pull`

На рабочем сервере: `git pull --ff-only`, пересборка/перезапуск контейнеров по [эксплуатации](operations.md), smoke-тесты health и один проект через UI. Backend-тесты:

```sh
cd lecture-studio.back && py -3.14 -m pytest -q
```

## 5. Nginx: SPA + API + SSE

Пример фрагмента для production-входа (статика фронта и прокси API) — [`docker/nginx.app.example.conf`](../docker/nginx.app.example.conf). Для маршрута событий jobs включите `proxy_buffering off`, иначе SSE будет буферизоваться.

## 6. Smoke на GPU-сервере

После зелёных локальных тестов:

```sh
git push
# на сервере
cd ~/tiu.lecture-studio && git pull --ff-only
docker compose run --rm media speech --text "Проверка." --output smoke.wav
```

Полный produce с `SSH_HOST` в backend `.env` использует тот же `docker compose run --rm media …` и каталог `.data/media`.

## 7. Критерии приёмки MVP (кратко)

См. полный чеклист в [`PRODUCT_SPEC.md`](PRODUCT_SPEC.md) §7. Минимальный сквозной сценарий:

1. Вход через Keycloak → создание проекта → загрузка документов и портрета.
2. Analyze → правки оценок/отбора → утверждение анализа.
3. Author → правки слайдов/сценария → экспорт PPTX/PDF/Markdown.
4. Produce → аудио/субтитры/видео (stub локально или SSH media на сервере) → скачивание артефактов.