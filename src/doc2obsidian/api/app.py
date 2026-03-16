from fastapi import FastAPI

from doc2obsidian.api.routes import convert_router

app = FastAPI(title="doc2obsidian", version="0.1.0")

app.include_router(convert_router, prefix="/api/v1", tags=["convert"])
