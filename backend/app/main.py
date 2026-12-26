from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.routes import admin, chat, feedback, health
from app.core.config import Settings, get_settings
from app.db.models import Base, get_db
from app.rag.embeddings import EmbeddingProvider
from app.rag.pipeline import RAGPipeline


def _make_session_factory(database_url: str):
    if database_url.startswith("sqlite:///"):
        from pathlib import Path

        Path(database_url.replace("sqlite:///", "", 1)).parent.mkdir(parents=True, exist_ok=True)
        eng = create_engine(database_url, connect_args={"check_same_thread": False})
    else:
        eng = create_engine(database_url, pool_pre_ping=True)
    return eng, sessionmaker(autocommit=False, autoflush=False, bind=eng)


def create_app(
    settings: Settings | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    auto_index: bool = True,
) -> FastAPI:
    cfg = settings or get_settings()
    eng, session_factory = _make_session_factory(cfg.database_url)

    def _override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        import threading

        Base.metadata.create_all(bind=eng)
        pipeline = RAGPipeline(settings=cfg, embedding_provider=embedding_provider)
        if auto_index:
            with session_factory() as db:
                pipeline.ensure_ready(db)
            # Pre-warm embedding model + question bank vectors in background for instant replies
            if embedding_provider is None and hasattr(pipeline.embedding_provider, "warmup"):
                def _warmup():
                    pipeline.embedding_provider.warmup()
                    pipeline._ensure_qb_vectors()

                threading.Thread(
                    target=_warmup,
                    name="aura-model-warmup",
                    daemon=True,
                ).start()
            # Periodically sync changes from official https://aiems.edu.in/ in background
            if cfg.official_site_sync_enabled and cfg.official_site_sync_interval_seconds >= 60:
                stop_sync = threading.Event()

                def _periodic_site_sync():
                    while not stop_sync.wait(cfg.official_site_sync_interval_seconds):
                        try:
                            with session_factory() as db:
                                pipeline.sync_official_site(db)
                        except Exception:
                            pass

                sync_thread = threading.Thread(
                    target=_periodic_site_sync,
                    name="aura-official-site-sync",
                    daemon=True,
                )
                sync_thread.start()
                app.state._stop_site_sync = stop_sync
        app.state.settings = cfg
        app.state.rag_pipeline = pipeline
        yield
        stopper = getattr(app.state, "_stop_site_sync", None)
        if stopper is not None:
            stopper.set()

    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        description=(
            "Retrieval-Augmented Generation (RAG) API powering the AIEMS Bengaluru "
            "homepage AI assistant."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    app.dependency_overrides[get_db] = _override_get_db

    app.include_router(health.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")
    app.include_router(feedback.router, prefix="/api")
    app.include_router(admin.auth_router, prefix="/api")
    app.include_router(admin.router, prefix="/api")

    return app


app = create_app()
