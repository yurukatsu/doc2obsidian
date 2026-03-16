from abc import ABC, abstractmethod

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from doc2obsidian.core.prompts import (
    obsidian_conversion_prompt,
    obsidian_summary_prompt,
)


class BaseObsidianConverter(ABC):
    """Abstract base class for Obsidian markdown converters."""

    def __init__(self, llm: BaseChatModel):
        self.llm = llm

    @abstractmethod
    def convert(self, content: str) -> str: ...

    @abstractmethod
    async def aconvert(self, content: str) -> str: ...

    @abstractmethod
    def summarize(self, content: str) -> str: ...

    @abstractmethod
    async def asummarize(self, content: str) -> str: ...


class ObsidianConverter(BaseObsidianConverter):
    """Converter that uses LangChain chains (prompt | llm | parser)."""

    def __init__(
        self,
        llm: BaseChatModel,
        prompt: ChatPromptTemplate | None = None,
        summary_prompt: ChatPromptTemplate | None = None,
    ):
        super().__init__(llm)
        output_parser = StrOutputParser()
        self._convert_chain = (
            (prompt or obsidian_conversion_prompt) | self.llm | output_parser
        )
        self._summary_chain = (
            (summary_prompt or obsidian_summary_prompt) | self.llm | output_parser
        )

    def convert(self, content: str) -> str:
        return self._convert_chain.invoke({"content": content})

    async def aconvert(self, content: str) -> str:
        return await self._convert_chain.ainvoke({"content": content})

    def summarize(self, content: str) -> str:
        return self._summary_chain.invoke({"content": content})

    async def asummarize(self, content: str) -> str:
        return await self._summary_chain.ainvoke({"content": content})
