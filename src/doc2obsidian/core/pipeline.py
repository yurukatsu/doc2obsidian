from pathlib import Path

from pydantic import BaseModel, Field

from doc2obsidian.core.llm import BaseObsidianConverter
from doc2obsidian.core.parser import BaseDocumentParser, ParseResult


class ConversionResult(BaseModel):
    """Result of the full document-to-Obsidian conversion pipeline."""

    markdown: str
    summary: str | None = None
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

    def run(self, file_path: Path, *, summarize: bool = False) -> ConversionResult:
        """Synchronously convert a document file to Obsidian markdown."""
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")

        parse_result: ParseResult = self._parser.parse(file_path)
        if not parse_result.content.strip():
            raise ValueError(f"Parser extracted no text content from: {file_path}")

        markdown = self._converter.convert(parse_result.content)
        summary = self._converter.summarize(parse_result.content) if summarize else None

        return ConversionResult(
            markdown=markdown,
            summary=summary,
            source_path=str(file_path),
            mime_type=parse_result.mime_type,
            metadata=parse_result.metadata,
        )

    async def arun(
        self, file_path: Path, *, summarize: bool = False
    ) -> ConversionResult:
        """Asynchronously convert a document file to Obsidian markdown."""
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")

        parse_result: ParseResult = await self._parser.aparse(file_path)
        if not parse_result.content.strip():
            raise ValueError(f"Parser extracted no text content from: {file_path}")

        markdown = await self._converter.aconvert(parse_result.content)
        summary = (
            await self._converter.asummarize(parse_result.content)
            if summarize
            else None
        )

        return ConversionResult(
            markdown=markdown,
            summary=summary,
            source_path=str(file_path),
            mime_type=parse_result.mime_type,
            metadata=parse_result.metadata,
        )
