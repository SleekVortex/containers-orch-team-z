from contextlib import asynccontextmanager

from fastapi import FastAPI

from .application import DeadlineTracker
from .infrastructure.database import build_engine, metadata
from .infrastructure.repository import SqlDeadlineRepository
from .presentation import create_router


def create_app() -> FastAPI:
    engine = build_engine()
    repository = SqlDeadlineRepository(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            if engine.dialect.name == "sqlite":
                metadata.create_all(engine)
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Сроки сдачи по курсам", lifespan=lifespan)
    app.include_router(create_router(DeadlineTracker(repository), repository.is_ready))
    return app


app = create_app()
