# Конфигурация

Шаблон окружения находится в [`.env.example`](../.env.example). Рабочий `.env` хранится рядом с корневым Compose-файлом на сервере. Git содержит шаблон, код и настройки контейнеров.

## Доступ и модели

| Переменные | Назначение |
|---|---|
| `MODELS_API_KEY` | Bearer-ключ для маршрутов Ollama через Nginx. Допускаются шестнадцатеричные символы |
| `MODELS_BIND_IP`, `MODELS_PORT` | Адрес и порт Nginx на хосте. По умолчанию `127.0.0.1:8181` |
| `LLM_MODEL`, `EMBEDDING_MODEL` | Теги моделей для `ollama-setup`. По умолчанию `qwen3.5:9b-q4_K_M` и `bge-m3:latest` |
| `LLM_CONTEXT_LENGTH` | Размер контекста Ollama. Значение по умолчанию — `8192` |
| `MODEL_ASSETS_DIR` | Каталог весов медиа на хосте. По умолчанию `.data/weights` |
| `MEDIA_WORK_DIR` | Каталог входных и выходных файлов на хосте, доступный как `/work` внутри задач. По умолчанию `.data/media` |
| `MEDIA_UID`, `MEDIA_GID` | UID и GID процесса медиазадачи. Должны соответствовать владельцу рабочего каталога |
| `ALIGN_DEVICE`, `MODEL_THREADS` | Устройство ForcedAligner и число потоков CPU для медиазадач. По умолчанию `cuda:0` и `2` |

Публикуйте HTTP-прокси на доверенном VPN-интерфейсе или используйте SSH-туннель. По умолчанию PostgreSQL, Redis и Keycloak принимают соединения с хоста через loopback. Текущие внутренние и внешние адреса описаны в [интерфейсах](interfaces.md).

## Keycloak (OIDC)

| Переменные | Назначение |
|---|---|
| `KEYCLOAK_ADMIN`, `KEYCLOAK_ADMIN_PASSWORD` | Учётная запись master realm для консоли администратора Keycloak |
| `KEYCLOAK_BIND_IP`, `KEYCLOAK_PORT` | Адрес и порт на хосте. По умолчанию `127.0.0.1:8080` |

При первом запуске контейнер импортирует realm `lecture-studio` из [`docker/keycloak/realm-lecture-studio.json`](../docker/keycloak/realm-lecture-studio.json): public-клиент `lecture-studio` (Authorization Code + PKCE), роли `user` и `admin`, audience `lecture-studio` в access token. Для локальной разработки в realm есть пользователь `teacher` / `teacher` с ролью `user` — **на production смените или удалите этот аккаунт и задайте надёжные пароли**.

Сервис запускается в режиме `start-dev` с томом `keycloak-data`; для боевого окружения позже имеет смысл перейти на `start` с внешней БД, строгим hostname и HTTPS.

## Режимы GPU

| Режим | `MODELS_GPU_OVERRIDE` | Настройка машины |
|---|---|---|
| NVIDIA Container Toolkit | `docker/gpu.docker-compose.yml` | Штатный GPU-доступ Docker через `gpus: all` |
| Прямое подключение устройств NVIDIA | `docker/gpu-devices.docker-compose.yml` | Linux-хост с рабочей CUDA, где Container Toolkit не передаёт GPU. Нужны устройства NVIDIA и библиотеки драйвера с хоста |
| CPU | `docker/gpu-cpu.docker-compose.yml` | Укажите `ALIGN_DEVICE=cpu`. FlashHead Pro требует GPU |

В режиме прямого подключения можно переопределить `NVIDIA_DEVICE`, `NVIDIA_LIBCUDA_PATH`, `NVIDIA_PTXJIT_PATH` и `NVIDIA_NVVM_PATH`. Укажите реальные библиотечные файлы хоста, если системные пути отличаются от значений в [GPU-модуле Compose](../docker/gpu-devices.docker-compose.yml). Для запуска только инфраструктуры достаточно команды `docker compose up -d --wait postgres redis keycloak`.

## Базы и постоянные данные

| Хранилище | Переменные или расположение |
|---|---|
| PostgreSQL | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_BIND_IP`, `POSTGRES_PORT`. Том `postgres-data` |
| Redis | `REDIS_PASSWORD`, `REDIS_BIND_IP`, `REDIS_PORT`. Том `redis-data`, включён AOF |
| Keycloak | `KEYCLOAK_ADMIN`, `KEYCLOAK_ADMIN_PASSWORD`, `KEYCLOAK_BIND_IP`, `KEYCLOAK_PORT`. Том `keycloak-data`; realm импортируется при первом старте |
| Веса Ollama | Том `ollama-data` |
| Веса и результаты медиа | Каталоги `MODEL_ASSETS_DIR` и `MEDIA_WORK_DIR` на хосте |

`POSTGRES_DB`, `POSTGRES_USER` и `POSTGRES_PASSWORD` применяются при первой инициализации тома. Для изменения существующей базы или роли используйте PostgreSQL. При смене пароля роли согласуйте значение `.env` с паролем в самой базе.
