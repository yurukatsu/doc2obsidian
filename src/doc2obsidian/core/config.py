import os
from pathlib import Path

from arq.connections import RedisSettings


def get_redis_settings() -> RedisSettings:
    """Build ``RedisSettings`` from environment variables."""
    return RedisSettings(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", "6379")),
    )


def get_upload_dir() -> Path:
    """Return the upload directory, creating it if necessary."""
    path = Path(os.getenv("UPLOAD_DIR", "/tmp/doc2obsidian/uploads"))
    path.mkdir(parents=True, exist_ok=True)
    return path
