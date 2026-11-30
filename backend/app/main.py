from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings
from app.services.queue import generation_queue
from app.storage.database import db
from app.storage.files import ensure_storage_dirs


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_storage_dirs()
    await db.init()
    generation_queue.start()
    yield
    await generation_queue.stop()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
