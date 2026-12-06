# Интерфейсы

## Ollama

| Откуда подключаетесь | Базовый URL |
|---|---|
| С сервера при настройках по умолчанию | `http://127.0.0.1:8181` |
| С машины в VPN | `http://<адрес-сервера-в-VPN>:<MODELS_PORT>`, если Nginx привязан к этому адресу |
| Из сервиса той же сети Compose | `http://ollama:11434` напрямую или `http://ollama-proxy:8080` через Nginx |

Через Nginx передавайте `Authorization: Bearer <MODELS_API_KEY>` для маршрутов `/v1` и `/api`. Для OpenAI SDK добавьте к базовому URL суффикс `/v1`. При использовании туннеля к прокси на loopback выполните на машине разработчика `ssh -N -L 8181:127.0.0.1:8181 user@server`.

| Маршрут через Nginx | Назначение |
|---|---|
| `GET /health` | Проверка связи с Ollama. Ответ содержит версию |
| `GET /v1/models` | Список моделей |
| `POST /v1/chat/completions` | OpenAI-совместимый чат |
| `POST /v1/embeddings` | OpenAI-совместимые эмбеддинги |
| `POST /api/chat` | Нативный чат Ollama с потоковой выдачей и JSON Schema |
| `POST /api/embed` | Нативные эмбеддинги с настройкой устройства |

Укажите фактический адрес в `BASE`. В Bash ключ можно ввести без отображения и записи значения в историю команд.

```bash
BASE=http://127.0.0.1:8181
curl -fsS "$BASE/health"
read -rsp 'MODELS_API_KEY: ' MODELS_API_KEY; printf '\n'
curl -fsS "$BASE/v1/models" -H "Authorization: Bearer $MODELS_API_KEY"

curl -fsS "$BASE/api/embed" -H "Authorization: Bearer $MODELS_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"model":"bge-m3:latest","input":"Поиск учебных материалов","options":{"num_gpu":0}}'
unset MODELS_API_KEY
```

В примере `options.num_gpu: 0` направляет расчёт эмбеддингов на CPU. При смене `EMBEDDING_MODEL` подставьте соответствующий тег. [Документация API Ollama](https://docs.ollama.com/api/introduction)

## Медиазадачи

Выполняйте команды на сервере из корня репозитория. Пути в командах относятся к каталогу `MEDIA_WORK_DIR`, который смонтирован как `/work`. Для задачи аватара поместите в него `portrait.png`. На сервере с одной картой запускайте GPU-задачи последовательно.

```sh
docker compose run --rm media speech --text "Начинаем лекцию." --output speech.wav
docker compose run --rm media align --audio speech.wav --text "Начинаем лекцию." --output words.json
docker compose run --rm media avatar --image portrait.png --audio speech.wav --output avatar.mp4
```

`speech` вызывает Silero и создаёт WAV 24 кГц. `align` возвращает JSON с полями `word`, `start` и `end` в секундах. `avatar` запускает штатный FlashHead CLI и записывает MP4 со звуком.

## Keycloak

| Откуда подключаетесь | Базовый URL | Примечание |
|---|---|---|
| С хоста по умолчанию | `http://127.0.0.1:8080` | Админ-консоль: `/admin` |
| Из сервиса той же сети Compose | `http://keycloak:8080` | Issuer для realm: `http://<хост>:8080/realms/lecture-studio` |

| Параметр OIDC | Значение |
|---|---|
| Realm | `lecture-studio` |
| Public client | `lecture-studio` |
| Redirect URIs (dev) | `http://localhost:5173/*`, `http://127.0.0.1:5173/*` |
| Тестовый пользователь (только local/MVP) | `teacher` / `teacher`, роль `user` |

OpenID metadata: `GET http://127.0.0.1:8080/realms/lecture-studio/.well-known/openid-configuration`. Access token должен содержать audience `lecture-studio` (protocol mapper на клиенте).

## PostgreSQL и Redis

| Сервис | Внутри Compose | С хоста по умолчанию |
|---|---|---|
| PostgreSQL | `postgres:5432` | `127.0.0.1:55432` |
| Redis | `redis:6379` | `127.0.0.1:56379` |

Используйте имя базы, логин и пароли из `.env` сервера.

## Лицензии весов

Условия использования опубликованы в карточках [Qwen3.5](https://huggingface.co/Qwen/Qwen3.5-9B), [BGE-M3](https://huggingface.co/BAAI/bge-m3), [Qwen3-ForcedAligner](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B), [SoulX-FlashHead Pro](https://huggingface.co/Soul-AILab/SoulX-FlashHead-1_3B#component-licenses) и [Silero](https://github.com/snakers4/silero-models/blob/master/LICENSE). Русские веса Silero v5.6 распространяются под CC BY-NC-SA 4.0.
