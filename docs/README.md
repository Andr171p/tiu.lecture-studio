# Документация Lecture Studio

| Если нужно | Где читать |
|---|---|
| Локально: Keycloak, Postgres, backend, frontend, туннели | [Разработка](development.md) |
| Развернуть стек с нуля на Linux-сервере | [Развёртывание](deployment.md) |
| Настроить `.env`, GPU, порты и хранилища | [Конфигурация](configuration.md) |
| Подключить бэкенд к Ollama или запустить медиазадачу | [Интерфейсы](interfaces.md) |
| Обновить рабочий сервер из Git, откатить релиз или найти причину сбоя | [Эксплуатация](operations.md) |

Корневой [docker-compose.yml](../docker-compose.yml) включает модули из `docker/`. Ollama выполняет текстовый инференс, Nginx публикует его API, а Silero, Qwen3-ForcedAligner и SoulX-FlashHead запускаются как одноразовые задачи Compose. PostgreSQL, Redis и Keycloak имеют собственные постоянные тома (realm `lecture-studio` импортируется при первом старте Keycloak).
