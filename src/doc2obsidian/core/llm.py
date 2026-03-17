import asyncio
import logging
from abc import ABC, abstractmethod

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter

from doc2obsidian.core.prompts import (
    obsidian_conversion_continuation_prompt,
    obsidian_conversion_prompt,
    obsidian_summary_combine_prompt,
    obsidian_summary_prompt,
)

logger = logging.getLogger(__name__)


class BaseObsidianConverter(ABC):
    """Abstract base class for Obsidian markdown converters."""

    def __init__(self, llm: BaseChatModel):
        self.llm = llm

    @abstractmethod
    def convert(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str: ...

    @abstractmethod
    async def aconvert(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str: ...

    @abstractmethod
    def summarize(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str: ...

    @abstractmethod
    async def asummarize(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str: ...


class ObsidianConverter(BaseObsidianConverter):
    """Converter that uses LangChain chains with automatic chunking.

    When input text exceeds ``chunk_size`` characters it is split into
    overlapping chunks and processed with a map-reduce strategy:

    - **convert**: first chunk → full prompt (with frontmatter),
      remaining chunks → continuation prompt (no frontmatter), then concatenate.
    - **summarize**: each chunk → summary (map),
      chunk summaries → combined final summary (reduce).

    When the text fits in a single chunk the simple single-call path is used.
    """

    def __init__(
        self,
        llm: BaseChatModel,
        *,
        prompt: ChatPromptTemplate | None = None,
        continuation_prompt: ChatPromptTemplate | None = None,
        summary_prompt: ChatPromptTemplate | None = None,
        summary_combine_prompt: ChatPromptTemplate | None = None,
        chunk_size: int = 40_000,
        chunk_overlap: int = 500,
    ):
        super().__init__(llm)

        output_parser = StrOutputParser()

        # --- conversion chains ---
        self._convert_chain = (
            (prompt or obsidian_conversion_prompt) | self.llm | output_parser
        )
        self._convert_cont_chain = (
            (continuation_prompt or obsidian_conversion_continuation_prompt)
            | self.llm
            | output_parser
        )

        # --- summarization chains ---
        self._summary_chain = (
            (summary_prompt or obsidian_summary_prompt) | self.llm | output_parser
        )
        self._summary_combine_chain = (
            (summary_combine_prompt or obsidian_summary_combine_prompt)
            | self.llm
            | output_parser
        )

        # --- text splitter ---
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    def _split(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> list[str]:
        if chunk_size is not None or chunk_overlap is not None:
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size or self._splitter._chunk_size,
                chunk_overlap=chunk_overlap or self._splitter._chunk_overlap,
            )
        else:
            splitter = self._splitter

        chunks = splitter.split_text(content)
        chunks = chunks if chunks else [content]
        logger.debug(
            "split into %d chunk(s), lengths=%s", len(chunks), [len(c) for c in chunks]
        )
        return chunks

    # ------------------------------------------------------------------
    # convert (preserve original content)
    # ------------------------------------------------------------------

    def convert(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str:
        chunks = self._split(
            content, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        if len(chunks) == 1:
            return self._convert_chain.invoke({"content": chunks[0]})

        parts: list[str] = []
        parts.append(self._convert_chain.invoke({"content": chunks[0]}))
        for chunk in chunks[1:]:
            parts.append(self._convert_cont_chain.invoke({"content": chunk}))
        return "\n\n".join(parts)

    async def aconvert(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str:
        chunks = self._split(
            content, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        if len(chunks) == 1:
            return await self._convert_chain.ainvoke({"content": chunks[0]})

        first = await self._convert_chain.ainvoke({"content": chunks[0]})
        rest = await asyncio.gather(
            *(self._convert_cont_chain.ainvoke({"content": c}) for c in chunks[1:])
        )
        return "\n\n".join([first, *rest])

    # ------------------------------------------------------------------
    # summarize (map-reduce)
    # ------------------------------------------------------------------

    def summarize(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str:
        chunks = self._split(
            content, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        if len(chunks) == 1:
            return self._summary_chain.invoke({"content": chunks[0]})

        chunk_summaries = [self._summary_chain.invoke({"content": c}) for c in chunks]
        combined = "\n\n---\n\n".join(chunk_summaries)
        return self._summary_combine_chain.invoke({"content": combined})

    async def asummarize(
        self,
        content: str,
        *,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> str:
        chunks = self._split(
            content, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        if len(chunks) == 1:
            return await self._summary_chain.ainvoke({"content": chunks[0]})

        chunk_summaries = await asyncio.gather(
            *(self._summary_chain.ainvoke({"content": c}) for c in chunks)
        )
        combined = "\n\n---\n\n".join(chunk_summaries)
        return await self._summary_combine_chain.ainvoke({"content": combined})
