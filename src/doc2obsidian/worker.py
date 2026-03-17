import logging
import os
from pathlib import Path

from doc2obsidian.core.config import get_redis_settings, get_upload_dir
from doc2obsidian.core.logging import setup_logging

logger = logging.getLogger(__name__)


async def convert_document(
    ctx: dict,
    file_path: str,
    summarize: bool,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> dict:
    """arq task: convert an uploaded document to Obsidian markdown.

    The result dict is automatically stored in Redis by arq.
    The uploaded file is deleted after processing.
    """
    pipeline = ctx["pipeline"]
    path = Path(file_path)

    try:
        result = await pipeline.arun(
            path,
            summarize=summarize,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        return {
            "markdown": result.markdown,
            "source_path": result.source_path,
            "mime_type": result.mime_type,
            "metadata": result.metadata,
        }
    finally:
        path.unlink(missing_ok=True)
        logger.info("deleted uploaded file %s", path.name)


def _cleanup_stale_uploads() -> None:
    """Remove files left behind by a previous worker crash."""
    upload_dir = get_upload_dir()
    removed = 0
    for f in upload_dir.iterdir():
        if f.is_file():
            f.unlink()
            removed += 1
    if removed:
        logger.info("cleaned up %d stale upload(s) in %s", removed, upload_dir)


async def on_startup(ctx: dict) -> None:
    """arq worker startup: configure logging, clean stale uploads, build pipeline."""
    setup_logging(os.getenv("LOG_LEVEL", "INFO"))
    logger.info("worker starting up")

    _cleanup_stale_uploads()

    from doc2obsidian.api.deps import get_pipeline

    ctx["pipeline"] = get_pipeline()


async def on_shutdown(ctx: dict) -> None:
    logger.info("worker shutting down")


class WorkerSettings:
    functions = [convert_document]
    on_startup = on_startup
    on_shutdown = on_shutdown
    redis_settings = get_redis_settings()
    keep_result = 3600
    job_timeout = 600
