# Эксплуатация

## Обновление из Git

Выполняйте команды на сервере из рабочего checkout. Перед обновлением сохраните SHA текущего развёртывания. Продолжайте с чистой ветки `main`. Если есть локальные изменения, сначала разберите их, чтобы релиз соответствовал Git.

```sh
git status --short --branch
PREVIOUS_SHA=$(git rev-parse HEAD)
printf '%s\n' "$PREVIOUS_SHA"
git pull --ff-only origin main
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
```

Если коммит изменяет только документацию, достаточно обновить checkout. Для изменений контейнеров примените конфигурацию из обновлённого коммита.

```sh
docker compose --profile jobs config --quiet
docker compose build model-assets
docker compose run --rm model-assets
docker compose up -d --wait --remove-orphans
```

Если изменился [шаблон Nginx](../docker/ollama.conf.template), пересоздайте прокси, чтобы он заново сгенерировал конфигурацию. Операция кратковременно прерывает доступ к API. [Справочник docker compose up](https://docs.docker.com/reference/cli/docker/compose/up/)

```sh
docker compose up -d --wait --force-recreate --no-deps ollama-proxy
```

Повторите [проверки развёртывания](deployment.md#4-проверить-развёртывание) для затронутых сервисов и зафиксируйте SHA.

## Откат конфигурации

Для отката к известному рабочему коммиту установите `PREVIOUS_SHA` в сохранённое значение, если открыли новую сессию. После переключения примените команды сборки и запуска из предыдущего раздела. Если откат затронул шаблон Nginx, пересоздайте прокси.

```sh
git status --short --branch
git switch --detach "${PREVIOUS_SHA:?Укажите SHA проверенного коммита}"
```

Перед откатом убедитесь в совместимости прежней версии с текущей конфигурацией `.env`, версиями баз и их данными. Откат коммита меняет конфигурацию и образы. Для восстановления данных используйте отдельную резервную копию. Сохраняйте именованные тома при обновлении или откате. Команда `docker compose down -v` их удаляет.

Чтобы вернуться на основную ветку, выполните `git switch main`, затем [обновление из Git](#обновление-из-git) с проверкой сервисов.

## Диагностика

```sh
docker compose ps -a
docker compose logs --tail=100 ollama ollama-setup ollama-proxy postgres redis
docker compose exec -T ollama ollama list
docker compose --profile jobs config --quiet
```

| Симптом | Что проверить |
|---|---|
| Нет ответа от API | Привязку `MODELS_BIND_IP`, порт `MODELS_PORT`, VPN или SSH-туннель. Проверьте `GET /health` с сервера и с рабочей машины |
| `401` через Nginx | Заголовок Bearer и значение `MODELS_API_KEY` в серверном `.env` |
| `502` через Nginx | Состояние Ollama, наличие модели в `ollama list` и журналы `ollama-setup` |
| Ошибка запуска CUDA | Какой GPU-модуль выбран в `.env`, доступны ли GPU и драйвер на Linux-хосте. Для прямого подключения проверьте пути к библиотекам из [настроек GPU](configuration.md#режимы-gpu) |
| Медиазадача не может открыть файл | Путь относительно `MEDIA_WORK_DIR`, а также права владельца каталога и соответствие `MEDIA_UID` и `MEDIA_GID` |
| PostgreSQL отклоняет пароль после редактирования `.env` | Пароль существующей роли в базе. Перезапуск контейнера с заполненным томом пароль роли не меняет |
