from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from kreuzberg import ExtractionConfig


class ParseResult(BaseModel):
    """Standardized parse output decoupled from any specific parser library."""

    content: str
    metadata: dict = Field(default_factory=dict)
    mime_type: str = ""


class BaseDocumentParser(ABC):
    """Abstract base class for document parsers."""

    @abstractmethod
    def parse(self, file_path: Path) -> ParseResult: ...

    @abstractmethod
    async def aparse(self, file_path: Path) -> ParseResult: ...


class KreuzbergParser(BaseDocumentParser):
    """Document parser using the kreuzberg library."""

    def __init__(self, config: ExtractionConfig | None = None):
        from kreuzberg import ExtractionConfig

        self._config = config or ExtractionConfig()

    def parse(self, file_path: Path) -> ParseResult:
        from kreuzberg import extract_file_sync

        logger.debug("kreuzberg parse_sync file=%s", file_path.name)
        result = extract_file_sync(file_path, config=self._config)
        return ParseResult(
            content=result.content,
            metadata=result.metadata,
            mime_type=result.mime_type,
        )

    async def aparse(self, file_path: Path) -> ParseResult:
        from kreuzberg import extract_file

        logger.debug("kreuzberg parse_async file=%s", file_path.name)
        result = await extract_file(file_path, config=self._config)
        return ParseResult(
            content=result.content,
            metadata=result.metadata,
            mime_type=result.mime_type,
        )
