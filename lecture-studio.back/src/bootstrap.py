from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import Settings, get_settings
from infra.database.session import create_engine, create_session_factory
from infra.keycloak.jwks import JwksCache
from infra.keycloak.verifier import KeycloakTokenVerifier
from infra.queue.broker import get_broker
from infra.storage.local import LocalStorage
from jobs.events import JobEventHub
from workflows.tasks import register_workflow_tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings: Settings = app.state.settings
    engine = create_engine(settings.database_url)
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)

    from infra.database import models  # noqa: F401
    from infra.database.base import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    broker = get_broker(settings)
    await broker.startup()
    analyze_task, author_task, produce_task = register_workflow_tasks(
        broker, settings, app.state.job_events
    )
    app.state.broker = broker
    app.state.workflow_tasks = {
        "analyze_course": analyze_task,
        "author_lecture": author_task,
        "produce_video": produce_task,
    }
    try:
        yield
    finally:
        await broker.shutdown()
        await engine.dispose()


def build_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    app = FastAPI(title="Lecture Studio API", lifespan=lifespan)
    app.state.settings = resolved
    app.state.storage = LocalStorage(resolved.storage_root)
    app.state.job_events = JobEventHub()
    app.state.token_verifier = KeycloakTokenVerifier(
        issuer=resolved.keycloak_issuer,
        audience=resolved.keycloak_audience,
        jwks_url=resolved.keycloak_jwks_url,
        jwks_cache=JwksCache(jwks_url=resolved.keycloak_jwks_url),
    )

    from artifacts.router import router as artifacts_router
    from auth.router import router as auth_router
    from authoring.router import router as authoring_router
    from common.exception_handlers import register_exception_handlers
    from jobs.router import router as jobs_router
    from knowledge.router import router as knowledge_router
    from production.router import router as production_router
    from projects.router import router as projects_router
    from workflows.router import router as workflows_router

    register_exception_handlers(app)

    api = APIRouter(prefix="/api/v1")
    api.include_router(auth_router)
    api.include_router(projects_router)
    api.include_router(knowledge_router)
    api.include_router(authoring_router)
    api.include_router(production_router)
    api.include_router(artifacts_router)
    api.include_router(workflows_router)
    api.include_router(jobs_router)

    @api.get("/health")
    async def health():
        return {"status": "ok"}

    app.include_router(api)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return app
