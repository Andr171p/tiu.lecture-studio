# Lecture Studio

Локальный стек для разработки Lecture Studio. Корневой [docker-compose.yml](docker-compose.yml) подключает Ollama, медиамодели, PostgreSQL и Redis через `include`. После загрузки весов инференс выполняется локально.

## Запуск

1. Создайте `.env` из [.env.example](.env.example). Для `MODELS_API_KEY`, `POSTGRES_PASSWORD` и `REDIS_PASSWORD` сгенерируйте отдельные значения, например командой `openssl rand -hex 32`.
2. Выполните в каталоге репозитория.

   ```sh
   mkdir -p .data/media  # Или каталог MEDIA_WORK_DIR из .env
   docker compose build model-assets
   docker compose run --rm model-assets
   docker compose up -d --wait --remove-orphans
   docker compose ps -a
   ```

Первый запуск требует Docker Compose 2.30+ и доступа к репозиториям образов и весов. Сервисы `ollama-setup` и `model-assets` завершаются после подготовки моделей. Ollama хранит данные в именованном томе, медиамодели — в `MODEL_ASSETS_DIR` (по умолчанию `.data/weights`).

На Linux стандартный режим использует NVIDIA Container Toolkit. На сервере с рабочей CUDA и недоступным инструментарием NVIDIA задайте `MODELS_GPU_OVERRIDE=docker/gpu-devices.docker-compose.yml` и при необходимости укажите пути к библиотекам хоста. На машине без GPU задайте `MODELS_GPU_OVERRIDE=docker/gpu-cpu.docker-compose.yml` и `ALIGN_DEVICE=cpu` или запустите только инфраструктуру командой `docker compose up -d postgres redis`. FlashHead Pro требует GPU.

## Ollama

С хоста адрес по умолчанию `http://127.0.0.1:8181`. Nginx проверяет `Authorization: Bearer <MODELS_API_KEY>` и передаёт запрос в Ollama. Из доверенного сервиса внутри сети Compose доступен штатный API по адресу `http://ollama:11434`.

| Путь | Назначение |
|---|---|
| `GET /health` | Доступность Ollama через Nginx |
| `GET /v1/models` | Список моделей |
| `POST /v1/chat/completions` | OpenAI-совместимый API чата |
| `POST /v1/embeddings` | OpenAI-совместимый API эмбеддингов |
| `POST /api/chat` | Нативный API чата Ollama с JSON Schema и потоковой выдачей |
| `POST /api/embed` | Нативный API эмбеддингов Ollama |

По умолчанию используются `qwen3.5:9b-q4_K_M` и `bge-m3:latest`. Для OpenAI SDK добавьте к базовому адресу суффикс `/v1`. Для расчёта эмбеддингов на CPU через `/api/embed` передайте `options.num_gpu: 0`.

```sh
BASE=http://127.0.0.1:8181
curl -fsS "$BASE/v1/models" -H "Authorization: Bearer $MODELS_API_KEY"

curl -fsS "$BASE/api/embed" -H "Authorization: Bearer $MODELS_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"model":"bge-m3:latest","input":"Поиск учебных материалов","options":{"num_gpu":0}}'
```

На внешнем интерфейсе используйте прокси в доверенной сети или подключайтесь через SSH-туннель. Контракты запросов описаны в [документации Ollama](https://docs.ollama.com/api/introduction).

## Медиамодели

Медиамодели запускаются как одноразовые задачи Compose. `MEDIA_WORK_DIR` монтируется в `/work`. Задайте `MEDIA_UID` и `MEDIA_GID` пользователю, которому принадлежит этот каталог. Поместите фото в каталог под именем `portrait.png` и запустите нужные команды.

```sh
docker compose run --rm media speech --text "Начинаем лекцию." --output speech.wav
docker compose run --rm media align --audio speech.wav --text "Начинаем лекцию." --output words.json
docker compose run --rm media avatar --image portrait.png --audio speech.wav --output avatar.mp4
```

Озвучка вызывает Silero, выравнивание — `Qwen3ForcedAligner` из `qwen-asr`, а аватар — оригинальный `generate_video.py` из SoulX-FlashHead. Запускайте GPU-задачи последовательно на сервере с одной картой. Тяжёлые задачи завершают контейнер по окончании инференса и освобождают видеопамять. Для запуска с другой машины подключитесь по SSH и выполните команды в каталоге репозитория.

## PostgreSQL и Redis

Внутри Compose используйте `postgres:5432` и `redis:6379`. С хоста порты по умолчанию `127.0.0.1:55432` и `127.0.0.1:56379`. Имя базы, логин и пароли задаются в `.env`. Данные PostgreSQL и Redis хранятся в отдельных именованных томах. После первого запуска изменение `POSTGRES_PASSWORD` в `.env` требует смены пароля роли и в самой базе.

## Обновление сервера

Обновляйте чистый checkout репозитория и запускайте Compose из него.

```sh
git pull --ff-only origin main
docker compose build model-assets
docker compose run --rm model-assets
docker compose up -d --wait --remove-orphans
docker compose up -d --wait --force-recreate --no-deps ollama-proxy
git status --short --branch
```

Git хранит код и конфигурацию стека. Секреты, веса, рабочие файлы медиа и тома баз данных хранятся локально на сервере.

Лицензии весов указаны в [карточках Qwen](https://huggingface.co/Qwen/Qwen3.5-9B), [BGE-M3](https://huggingface.co/BAAI/bge-m3), [Qwen3-ForcedAligner](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B), [SoulX-FlashHead Pro](https://huggingface.co/Soul-AILab/SoulX-FlashHead-1_3B#component-licenses) и [Silero](https://github.com/snakers4/silero-models/blob/master/LICENSE). Русские веса Silero v5.6 распространяются под CC BY-NC-SA 4.0.
