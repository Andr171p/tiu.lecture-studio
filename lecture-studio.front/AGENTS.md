# AGENTS.md — Lecture Studio Frontend

Инструкции для разработки и изменения frontend. Следуй существующим соглашениям проекта. Предпочитай простые React-паттерны, предметные модули и качественный UX; не добавляй архитектурные слои и зависимости без практической необходимости.

## 1. Контекст и стек

Lecture Studio — локальная студия создания итоговых видеолекций из учебных материалов. Pipeline: документы → знания и оценки → лекция → презентация и схемы → озвучка и субтитры → аватар → видео. Преподаватель проверяет знания и редактирует материалы до финальной генерации.

- React + TypeScript (`strict`), Vite, pnpm. Client-side SPA, без Next.js, SSR, Server Components и BFF.
- React Router — маршрутизация; TanStack Query — серверное состояние; Zustand — сложное клиентское состояние редактора, только при необходимости.
- Tailwind CSS, shadcn/ui (Radix primitives), Lucide — UI; React Hook Form + Zod — сложные формы.
- `keycloak-js` — OIDC; FastAPI REST API и SSE — интеграция с backend; нативный `fetch` и `AbortController`.
- `@xyflow/react` + `elkjs` — карта знаний; `pdfjs-dist` или `react-pdf` — просмотр источников; dnd-kit — сортировка слайдов. Подключай по мере реализации, не заранее.
- ESLint, Prettier, TypeScript, Vitest, React Testing Library, MSW, Playwright. Фиксируй версии зависимостей.
- Все runtime-ресурсы локальны: шрифты, иконки, PDF worker, модели и API. Не подключай CDN, облачные AI API, внешнюю телеметрию или онлайн-просмотрщики документов.

**Архитектура:** feature-first modular SPA, композиция компонентов, явные data contracts. Не переносить DDD, полноценный FSD со всеми слоями или backend-структуру буквально.

## 2. Структура проекта

```text
frontend/
├── src/
│   ├── main.tsx                    # Bootstrap, mount React
│   ├── app/
│   │   ├── App.tsx
│   │   ├── router.tsx
│   │   ├── providers.tsx           # QueryClient, auth, UI providers
│   │   ├── layouts/               # AppShell, ProjectWorkspace
│   │   └── styles/                # Global CSS, reset, theme tokens
│   ├── pages/                     # Route-level composition
│   │   ├── projects/
│   │   ├── project-setup/
│   │   ├── project-analysis/
│   │   ├── project-editor/
│   │   └── project-production/
│   ├── features/
│   │   ├── auth/                  # Keycloak adapter, Auth DTO, guards
│   │   ├── projects/              # CRUD, settings, approvals
│   │   ├── knowledge/
│   │   │   ├── documents/         # Upload, PDF viewer, annotations
│   │   │   ├── concepts/          # Knowledge graph, filters, details
│   │   │   └── assessment/        # Scores, weights, selection, coverage
│   │   ├── authoring/
│   │   │   ├── lecture/           # Outline, text, source references
│   │   │   ├── presentation/      # Slide editor, layouts, themes, preview
│   │   │   └── visuals/           # DiagramSpec, visual components
│   │   ├── production/
│   │   │   ├── speech/            # Voice, playback, subtitles
│   │   │   ├── avatar/            # Portrait, settings, preview
│   │   │   └── video/             # Player, timeline, render settings
│   │   ├── jobs/                  # SSE, progress, retry/cancel UI
│   │   └── artifacts/             # Downloads, exports, file previews
│   └── shared/
│       ├── api/                   # HTTP transport, errors, generated DTOs
│       ├── config/                # Validated public runtime config
│       ├── ui/                    # UI primitives, generic patterns
│       ├── hooks/                 # Truly reusable hooks
│       ├── lib/                   # Pure helpers: time, bytes, etc.
│       └── assets/                # Local fonts, icons, static assets
├── public/
├── tests/e2e/
├── package.json
├── vite.config.ts
└── Dockerfile
```

Внутри feature используй `api.ts`, `queries.ts`, `types.ts`, `schemas.ts`, `components/`, `hooks/`, `store.ts`, `lib/`, `index.ts` только по необходимости. Не создавай пустые пакеты. Тесты удобно хранить рядом с реализацией (`*.test.ts(x)`).

### Границы и зависимости

- `app` собирает providers и маршруты; `pages` компонует предметные feature. Не размещай запросы, сложное состояние и бизнес-логику непосредственно в route-компонентах.
- `features` владеют предметными компонентами, запросами, мутациями и локальной логикой. `shared` ничего не знает о проектах, слайдах, аватарах и конкретных workflow.
- `app/pages → features → shared`. Допустимы однонаправленные зависимости между feature через их публичные экспорты (например, presentation использует visuals). Не импортируй приватный store, компоненты и файлы соседней feature; не создавай циклов. Межфункциональную композицию поднимай в page/layout.
- `shared/api` получает поставщика access token при bootstrap, не импортирует `features/auth`. Не создавай универсальные `BaseService`, `Manager`, event bus или DI-контейнер.
- Используй `@/` для межмодульных импортов, относительные импорты внутри модуля; именованные экспорты по умолчанию. Не создавай глобальный barrel, экспортирующий весь проект.

## 3. React, TypeScript и состояние

- Функциональные компоненты, композиция, небольшие hooks с явными аргументами. В JSX — отображение; чистые преобразования — в `lib`; I/O — в `api`/queries/mutations.
- Компоненты — `PascalCase`, hooks — `useSomething`, функции и свойства — `camelCase`, файлы — согласованный `kebab-case`. Без `any`, необоснованных `as`, non-null assertions и дублирующих DTO.
- Используй discriminated unions для visual types, состояний jobs и auth. Не заменяй корректную модель набором взаимоисключающих boolean-флагов.
- `useEffect` — синхронизация с внешней системой, не вычисление derived state и не обработка пользовательских действий. Все подписки, таймеры, запросы и object URLs очищай. Код должен корректно работать в React StrictMode.
- Не добавляй `memo`, `useMemo` и `useCallback` повсеместно: применяй при реальной необходимости (граф, timeline, стабильные props). Не используй индекс массива как key для редактируемых сущностей.

| Тип состояния | Владелец |
| --- | --- |
| Проекты, слайды, оценки, jobs, артефакты | TanStack Query (backend — источник истины) |
| Выбранный слайд, режим редактора, панель, выделение | Local state или Zustand на уровне workspace |
| Несохранённые правки и undo/redo | Editor draft / feature store |
| Формы настроек | React Hook Form или локальное состояние |
| Фильтры, этап проекта, deep links | URL / React Router |
| Сессия | Auth provider; токены внутри Keycloak adapter |

Не копируй весь query cache в Zustand. Отделяй подтверждённую серверную ревизию от редактируемого draft. Store редактора сбрасывается при смене проекта/пользователя; не храни его глобально между проектами без причины. Persist допустим для безопасных UI preferences (тема, ширина панели), не для JWT или учебных материалов.

## 4. API и контракты

- FastAPI OpenAPI — источник HTTP DTO; по возможности генерируй типы через `openapi-typescript`, не редактируй generated-файлы вручную. Публичный JSON — `camelCase`, внутренние AI-контракты backend — `snake_case`; ориентируйся на фактическую схему. UUID/subject ID — строки, даты — ISO 8601, длительности — целые миллисекунды.
- Один HTTP transport: base URL, access token, signal, нормализация ошибок, обработка 204/202, JSON/FormData/Blob. Не делай `fetch` непосредственно в UI. Не выставляй JSON Content-Type для multipart; не доверяй произвольным URL с токеном.
- Используй стабильные query keys с ID проекта/ресурса. Query functions принимают `signal`. Мутации обновляют конкретный cache или инвалидируют затронутые ключи. Retry для чтения — ограниченный; не повторяй изменяющие запросы автоматически без идемпотентности backend.
- 401 — восстановление сессии либо вход; 403 — отсутствие доступа; 404 — ресурс не найден; 409 — конфликт ревизии (не перезаписывать silently); 422 — ошибки валидации. Не показывай stack trace, сырые inference errors и внутренние пути файлов.

```tsx
// features/projects/queries.ts — условные имена DTO и endpoints
export const projectKeys = {
  all: ['projects'] as const,
  detail: (id: string) => ['projects', id] as const,
};

export function useProject(id: string) {
  return useQuery({
    queryKey: projectKeys.detail(id),
    queryFn: ({ signal }) => projectsApi.get(id, { signal }),
  });
}
```

Для скачивания файлов и PDF/media preview используй защищённый API. Для небольших файлов допустим authenticated fetch → Blob URL с cleanup; для длинного видео — авторизованный механизм доступа, поддерживающий Range (например, ограниченный по времени URL, если backend его предоставляет). Не добавляй access token к query string и не загружай целый MP4 в память для обычного playback.

## 5. Auth и Keycloak

Keycloak — единственный identity provider. SPA является public OIDC client, Authorization Code Flow + PKCE S256, без client secret, implicit flow и собственной формы пароля. Настраивай точные Redirect URIs и Web Origins, HTTPS в рабочем окружении.

- Создавай один экземпляр `keycloak-js`, инициализируй один раз до отображения защищённых маршрутов (в bootstrap, не в эффекте компонента). Auth provider публикует состояние `initializing / authenticated / anonymous / error` и операции login/logout.
- Access/refresh token остаются в памяти адаптера. Не храни токены в localStorage, sessionStorage, Zustand persist, URL, логах или query cache. Перед API-запросом выполняй `updateToken(30)` через централизованный token provider; конкурентное обновление координируй. При невозможности обновления прекращай запросы и восстанавливай сессию через Keycloak.
- API принимает access token, не ID token. Frontend route guards и скрытие действий — только UX; проверка JWT, ролей и владения проектом всегда на backend.
- `Auth` согласован с backend: `id` — OIDC subject (строка), `type` — тип субъекта, `user` — вложенный пользователь. Получай канонический DTO из backend identity endpoint (если отсутствует, согласуй добавление `/auth/me`); не выводи admin-права из произвольных claims в браузере.

```ts
export type User = Readonly<{
  id: string;
  email: string | null;
  roles: readonly string[];
}>;

export type Auth =
  | Readonly<{ id: string; type: 'user' | 'admin'; user: User }>
  | Readonly<{ id: string; type: 'client'; user: null }>;

export type AuthUser = Extract<Auth, { user: User }>;
```

SPA работает только с `AuthUser`; `client` сохранён для совместимости контракта, не для входа преподавателя. При logout/смене субъекта отменяй запросы и SSE, очищай query cache, drafts и приватные object URLs. Не допускай показа данных предыдущего пользователя.

## 6. Workflows, jobs и SSE

Три workflow backend: `AnalyzeCourse`, `AuthorLecture`, `ProduceVideo`. UI отражает реальное состояние сервера, не реализует оркестрацию повторно. Преподаватель может покинуть страницу и вернуться к продолжающемуся job.

- Запуск операции → `202 Accepted` + job ID. Отключай повторный submit на время запроса; не запускай новые job при mount/reconnect. Идемпотентность гарантирует backend.
- SSE для прогресса: snapshot + события `job.started`, `job.progress`, `stage.completed`, `artifact.created`, `job.failed`, `job.completed` (используй фактический контракт). События обновляют job cache; завершение этапа инвалидирует соответствующие ресурсы.
- Нативный `EventSource` не позволяет задать Bearer header. Для SPA используй fetch-based SSE-клиент с поддержкой `Authorization` и `AbortSignal` (библиотека с полноценным SSE parser или проверенная реализация). Не передавай JWT в URL. Не подменяй SSE на WebSocket без необходимости.
- Один владелец подписки на job в workspace; учитывай event ID/sequence, дубликаты, устаревшие сообщения и входную revision. При reconnect обновляй токен и восстанавливай cursor, если backend поддерживает replay; иначе сверяй snapshot после подключения и на terminal event. Не перезаписывай свежие данные устаревшими событиями.
- Ограниченный exponential backoff, остановка при terminal state/logout/unmount, понятные состояния reconnecting/offline. Отмена подписки не отменяет backend job; cancellation — отдельное явное действие.
- Проценты только из реального прогресса. Для неизвестной длительности — indeterminate indicator, название текущего этапа, количество обработанных блоков/слайдов. Показывай retry/cancel только если операция поддерживается сервером.

## 7. Предметные UI-паттерны

**Навигация.** Приложение открывается на списке проектов, без лендинга и сложной админки. Базовые маршруты: `/projects`, `/projects/new`, `/projects/:id/setup`, `/projects/:id/analysis`, `/projects/:id/editor`, `/projects/:id/production`. Единый workspace header, этапы, статус сохранения, переходы по доступным результатам. Фото можно добавить на setup, окончательно настроить перед production. Не заставляй повторно проходить завершённые шаги.

**Knowledge.** Upload с очередью файлов, прогрессом, ошибками по каждому документу. Анализ: покрытие тем, четыре компонента оценки, настройка весов, ручной отбор с причиной, переход к исходному блоку. PDF viewer с подсветкой координат от backend (учитывай scale, rotation, origin); DOCX/PPTX — серверная PDF-копия или предоставленный preview. Карта знаний: React Flow + ELK, режимы Knowledge/Coverage/Sources, zoom, поиск, группы, панель концепта и ссылки на доказательства. Предусмотри доступный табличный режим. Не выдавай semantic similarity за подтверждённую связь. Frontend вычисляет геометрию графа, не educational ranking.

**Authoring.** Десктопный трёхпанельный редактор: слева слайды и drag-and-drop, центр — 16:9 preview, справа — вкладки сценария/слайда/источников. Редактируй структурированный `PresentationSpec`, `SlideSpec`, `DiagramSpec`, а не HTML/PPTX-файл. Theme, Layout и Visual независимы; смена темы не требует LLM. Используй общий registry типизированных визуалов; неизвестный тип — понятный fallback. Не исполняй код, HTML или скрипты, сгенерированные AI.

**Preview.** Быстрый клиентский preview допустим как черновой. Авторитетное изображение слайда — результат backend renderer; явно обозначай stale preview после правки. Согласуй размеры, токены тем, layout и avatar safe area с backend. Не обещай pixel-perfect совпадение HTML с PPTX/LibreOffice без проверки. Обеспечь 16:9, ≥32 pt заголовки, ≥24 pt основной текст, поля ≥5%, не более 6–7 строк текста и фиксированную безопасную область аватара (18–20% ширины кадра, 4:3). Тема интерфейса и тема презентации — разные настройки.

**Редактирование.** Debounced autosave (например, 600–1000 мс), явные состояния dirty/saving/saved/error/conflict. Передавай version/revision в mutation, сериализуй сохранения одного слайда, не теряй новые правки при ответе старого запроса. При 409 сохрани draft и предложи сравнить/обновить ревизию. При уходе со страницы предупреди о несохранённых изменениях. Regenerate отдельного слайда/сценария/визуала не должен молча затирать ручные правки: preview/diff и явное применение результата.

**Production.** Голос и аватар с коротким предпросмотром, согласие на использование портрета/голоса, проверка формата файла. Нативный `<video>` / `<audio>` как источник playback state. Timeline опирается на backend `SpeechTrack` и `VideoTimeline`, не на предполагаемые таймкоды LLM; все расчёты в миллисекундах, форматирование только на UI. Поддержи seek по слайду, WebVTT subtitles, preview сегментов и экспорт MP4/PPTX/PDF/сценария. Не пересчитывай синхронизацию самостоятельно и не запускай полную пересборку после локальной правки.

## 8. UI/UX и дизайн-система

- Desktop-first рабочая студия, а не dashboard, chatbot или шаблонный AI-лендинг. Референсы по взаимодействию: NotebookLM, PowerPoint, простой видеоредактор; не копировать их бренд.
- Академический спокойный стиль: светлый canvas, чистые поверхности, сдержанный синий акцент, качественная кириллица (локальный Onest или Inter). Используй CSS variables и семантические tokens (`background`, `surface`, `foreground`, `muted`, `border`, `accent`, `danger`). Не расставляй произвольные HEX и размеры по компонентам.
- shadcn/ui — база primitives, а не готовый визуальный стиль продукта. Соблюдай единые typography, spacing, radius, focus и motion. Без декоративных градиентов, неона, чрезмерного glassmorphism, случайных иконок, emoji вместо UI-иконок и множества карточек внутри карточек.
- Чёткая иерархия: один primary action на этап, вторичные действия ненавязчивы; длинные настройки в collapsible/side panel. Опасные операции требуют подтверждения. Не используй modal для основного рабочего процесса.
- Все экраны имеют loading/empty/error/ready и при необходимости partial/stale/offline состояния. Skeleton повторяет реальный layout; toast — краткая обратная связь, ошибки формы и длительной генерации — рядом с соответствующим объектом.
- Accessibility: семантический HTML, labels, keyboard navigation, focus management, aria-label для icon-only buttons, контраст WCAG AA для интерфейса, reduced motion. Цвет не единственный индикатор статуса/оценки. Не скрывай базовые действия при узком экране; сворачивай панели редактора.
- Производительность: lazy routes и тяжёлые библиотеки (PDF, graph, editor); виртуализация при больших списках; не сохраняй бинарные файлы в глобальном store; graph layout в worker при необходимости. Проверяй реальную производительность, не оптимизируй вслепую.

## 9. Тестирование и Definition of Done

- Unit (Vitest): преобразование DTO, time formatting, selection, reducer/store, draft reconciliation, обработка SSE events.
- Component/integration (RTL + MSW): upload failures, редактор и autosave, conflict 409, permission UI, job status и reconnect; тестируй поведение, а не внутреннюю структуру компонентов.
- E2E (Playwright): login → проект → загрузка → review → редактирование → generation → export; отдельно reload, deep links, logout/смена пользователя и восстановление jobs. Не запускай реальные GPU-модели в каждом frontend PR; используй test fixtures и mock API, реальный end-to-end — отдельный smoke.
- CI: `pnpm install --frozen-lockfile`, lint, format check, typecheck, unit tests, production build; E2E по согласованному профилю. Не заявляй, что тесты прошли, если не запускал их.
- Деплой: статический Vite build через Nginx/аналог, SPA history fallback, `/api` reverse proxy к FastAPI, SSE без buffering и с подходящими timeout; API routes не должны попадать в fallback. Публичные Vite env не содержат секретов; runtime config согласуется с окружением. Проверь работу без исходящего интернет-доступа.

## 10. Антипаттерны

| Не делать | Вместо этого |
| --- | --- |
| God-component на весь editor | Композиция панелей и предметных feature |
| Глобальный store для всех API данных | TanStack Query + локальный draft |
| `useEffect` для любого запроса и derived state | Queries, event handlers и чистые вычисления |
| HTTP-вызовы и JWT в UI-компонентах | Единый transport + Auth provider |
| `localStorage` для токенов, JWT в URL | Keycloak in-memory + Bearer header |
| Дублирование backend pipeline в React | Job snapshot и SSE |
| Перезапись ручных правок при refetch/regenerate | Versioned drafts и явное разрешение конфликтов |
| LLM HTML как UI, свободный PowerPoint-клон | Типизированный IR и ограниченные visual components |
| Самостоятельный расчёт финальных таймкодов | Backend SpeechTrack / VideoTimeline |
| Псевдопрогресс, spinner на весь экран | Реальные этапы, partial results и recovery |
| UI ради визуальных эффектов, десятки зависимостей | Простая композиция и единая дизайн-система |

Не расширяй scope задачи, не меняй публичные контракты и не рефакторь соседние feature без причины. Если существующий код расходится с этим документом, сохраняй совместимость и явно обозначай необходимое архитектурное изменение.

### Справочные документы

- Backend `AGENTS.md` — согласованные контракты, модули и auth.
- Keycloak JavaScript adapter: https://www.keycloak.org/securing-apps/javascript-adapter
- TanStack Query invalidation: https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation
