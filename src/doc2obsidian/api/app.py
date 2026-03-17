import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from arq import create_pool
from fastapi import FastAPI

from doc2obsidian.api.routes import convert_router
from doc2obsidian.core.config import get_redis_settings, get_upload_dir
from doc2obsidian.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging(os.getenv("LOG_LEVEL", "INFO"))

    app.state.arq_pool = await create_pool(get_redis_settings())
    app.state.upload_dir = get_upload_dir()

    yield

    await app.state.arq_pool.aclose()


app = FastAPI(title="doc2obsidian", version="0.1.0", lifespan=lifespan)

app.include_router(convert_router, prefix="/api/v1", tags=["convert"])
