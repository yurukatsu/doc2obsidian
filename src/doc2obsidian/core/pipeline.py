import logging
import time
from pathlib import Path

from pydantic import BaseModel, Field

from doc2obsidian.core.llm import BaseObsidianConverter
from doc2obsidian.core.parser import BaseDocumentParser, ParseResult

logger = logging.getLogger(__name__)


class ConversionResult(BaseModel):
    """Result of the full document-to-Obsidian conversion pipeline."""

    markdown: str
    source_path: str
    mime_type: str = ""
    metadata: dict = Field(default_factory=dict)


class ConversionPipeline:
    """Orchestrates document parsing and Obsidian markdown conversion."""

    def __init__(
        self,
        parser: BaseDocumentParser,
        converter: BaseObsidianConverter,
    ):
        self._parser = parser
        self._converter = converter

    def run(
        self,
        file_path: Path,
        *,
        summarize: bool = False,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> ConversionResult:
        """Synchronously convert a document file to Obsidian markdown.

        Args:
            file_path: Path to the document.
            summarize: If True, generate a summarized Obsidian note.
                       If False (default), preserve the original content.
            chunk_size: Override default chunk size for text splitting.
            chunk_overlap: Override default chunk overlap for text splitting.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")

        mode = "summarize" if summarize else "convert"
        logger.info("pipeline_start file=%s mode=%s", file_path.name, mode)
        t0 = time.perf_counter()

        logger.info("parse_start file=%s", file_path.name)
        tp = time.perf_counter()
        parse_result: ParseResult = self._parser.parse(file_path)
        logger.info(
            "parse_end elapsed=%.3fs chars=%d",
            time.perf_counter() - tp,
            len(parse_result.content),
        )

        if not parse_result.content.strip():
            raise ValueError(f"Parser extracted no text content from: {file_path}")

        chunk_opts = {"chunk_size": chunk_size, "chunk_overlap": chunk_overlap}

        logger.info("convert_start mode=%s", mode)
        tc = time.perf_counter()
        if summarize:
            markdown = self._converter.summarize(parse_result.content, **chunk_opts)
        else:
            markdown = self._converter.convert(parse_result.content, **chunk_opts)
        logger.info("convert_end elapsed=%.3fs", time.perf_counter() - tc)

        logger.info("pipeline_end total_elapsed=%.3fs", time.perf_counter() - t0)
        return ConversionResult(
            markdown=markdown,
            source_path=str(file_path),
            mime_type=parse_result.mime_type,
            metadata=parse_result.metadata,
        )

    async def arun(
        self,
        file_path: Path,
        *,
        summarize: bool = False,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> ConversionResult:
        """Asynchronously convert a document file to Obsidian markdown.

        Args:
            file_path: Path to the document.
            summarize: If True, generate a summarized Obsidian note.
                       If False (default), preserve the original content.
            chunk_size: Override default chunk size for text splitting.
            chunk_overlap: Override default chunk overlap for text splitting.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")

        mode = "summarize" if summarize else "convert"
        logger.info("pipeline_start file=%s mode=%s", file_path.name, mode)
        t0 = time.perf_counter()

        logger.info("parse_start file=%s", file_path.name)
        tp = time.perf_counter()
        parse_result: ParseResult = await self._parser.aparse(file_path)
        logger.info(
            "parse_end elapsed=%.3fs chars=%d",
            time.perf_counter() - tp,
            len(parse_result.content),
        )

        if not parse_result.content.strip():
            raise ValueError(f"Parser extracted no text content from: {file_path}")

        chunk_opts = {"chunk_size": chunk_size, "chunk_overlap": chunk_overlap}

        logger.info("convert_start mode=%s", mode)
        tc = time.perf_counter()
        if summarize:
            markdown = await self._converter.asummarize(
                parse_result.content, **chunk_opts
            )
        else:
            markdown = await self._converter.aconvert(
                parse_result.content, **chunk_opts
            )
        logger.info("convert_end elapsed=%.3fs", time.perf_counter() - tc)

        logger.info("pipeline_end total_elapsed=%.3fs", time.perf_counter() - t0)
        return ConversionResult(
            markdown=markdown,
            source_path=str(file_path),
            mime_type=parse_result.mime_type,
            metadata=parse_result.metadata,
        )
