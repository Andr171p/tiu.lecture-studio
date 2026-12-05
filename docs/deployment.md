# Первое развёртывание

Команды выполняются в оболочке Linux на сервере. Для уже работающего экземпляра используйте [обновление из Git](operations.md#обновление-из-git).

## 1. Проверить сервер

Нужны Git, Docker Engine, Docker Compose 2.30+ и доступ к репозиторию. При первой сборке серверу также нужен доступ к реестрам образов, источникам пакетов и весов. Проверьте свободное место для образов, моделей и выходных файлов. [Справочник Docker Compose](https://docs.docker.com/reference/compose-file/services/#gpus)

```sh
docker info
docker compose version
git --version
df -h "$HOME"
```

Для NVIDIA выберите [режим GPU](configuration.md#режимы-gpu). На сервере разработки, доступном через VPN, укажите его VPN-адрес в `MODELS_BIND_IP`, если к Ollama будут обращаться с другой машины. Для доступа через SSH-туннель подходит привязка к `127.0.0.1`.

## 2. Клонировать репозиторий и настроить окружение

```sh
git clone --branch main --single-branch https://github.com/Andr171p/tiu.lecture-studio.git "$HOME/tiu.lecture-studio"
cd "$HOME/tiu.lecture-studio"
test -e .env || install -m 600 .env.example .env
mkdir -p .data/media
id -u
id -g
```

Заполните `MODELS_API_KEY`, `POSTGRES_PASSWORD` и `REDIS_PASSWORD` в `.env`. Для новой установки сгенерируйте каждое значение отдельно через `openssl rand -hex 32`. Укажите UID и GID владельца рабочего каталога в `MEDIA_UID` и `MEDIA_GID`. Если поменяли `MEDIA_WORK_DIR`, создайте указанный каталог и проверьте, что владелец может в него записывать. [Справочник переменных](configuration.md)

## 3. Подготовить веса и запустить стек

```sh
docker compose --profile jobs config --quiet
docker compose build model-assets
docker compose run --rm model-assets
docker compose up -d --wait --remove-orphans
```

`model-assets` загружает веса для медиа. При запуске стека `ollama-setup` отдельно готовит LLM и модель эмбеддингов. Команды `docker compose run` и `build` явно выбирают сервис профиля `jobs`. [Профили Docker Compose](https://docs.docker.com/compose/how-tos/profiles/)

## 4. Проверить развёртывание

```sh
docker compose ps -a
docker compose exec -T ollama ollama list
docker compose exec -T postgres sh -ec '
  PGPASSWORD="$POSTGRES_PASSWORD" psql -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT 1"
'
docker compose exec -T redis sh -ec 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping'
git status --short --branch
git rev-parse --short HEAD
```

Ожидайте статус `healthy` у Ollama, Nginx, PostgreSQL и Redis. Для `ollama-setup` успешное состояние — `Exited (0)`. `model-assets` запускается с `--rm`, поэтому после загрузки его контейнер удаляется автоматически. PostgreSQL должен вернуть `1`, а Redis — `PONG`.

Проверьте [доступ к API с машины разработчика](interfaces.md#ollama) и [короткую медиазадачу](interfaces.md#медиазадачи), если в этом развёртывании используются медиамодели. Зафиксируйте проверенный SHA для [отката](operations.md#откат-конфигурации).
