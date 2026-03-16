import os
from functools import lru_cache

from doc2obsidian.core import ConversionPipeline, KreuzbergParser, ObsidianConverter


@lru_cache
def get_pipeline() -> ConversionPipeline:
    """Build and cache the conversion pipeline.

    LLM provider is selected via the ``DOC2OBSIDIAN_LLM`` environment variable:
    - ``"openai"`` (default): uses ChatOpenAI with ``OPENAI_API_KEY``
    - ``"ollama"``: uses ChatOllama with local Ollama server

    Additional env vars:
    - ``DOC2OBSIDIAN_MODEL``: model name (default depends on provider)
    - ``DOC2OBSIDIAN_BASE_URL``: LLM API base URL
    """
    llm_provider = os.getenv("DOC2OBSIDIAN_LLM", "openai")
    model = os.getenv("DOC2OBSIDIAN_MODEL")
    base_url = os.getenv("DOC2OBSIDIAN_BASE_URL")

    if llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        llm = ChatOllama(
            model=model or "llama3",
            base_url=base_url or "http://localhost:11434",
        )
    else:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=model or "gpt-4o",
            **({"base_url": base_url} if base_url else {}),
        )

    return ConversionPipeline(
        parser=KreuzbergParser(),
        converter=ObsidianConverter(llm=llm),
    )
