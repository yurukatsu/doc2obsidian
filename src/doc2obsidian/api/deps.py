import os
from functools import lru_cache
from pathlib import Path

from arq import ArqRedis
from fastapi import Request

from doc2obsidian.core import ConversionPipeline, KreuzbergParser, ObsidianConverter

SUPPORTED_PROVIDERS = ("openai", "ollama")


def _require_env(name: str) -> str:
    """Return the value of an environment variable or raise with a clear message."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Environment variable {name} is required but not set.")
    return value


def _build_ollama_llm():
    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "llama3"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    )


def _build_openai_llm():
    from langchain_openai import ChatOpenAI

    api_key = _require_env("OPENAI_API_KEY")
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        api_key=api_key,
        **({"base_url": url} if (url := os.getenv("OPENAI_BASE_URL")) else {}),
    )


_LLM_BUILDERS = {
    "openai": _build_openai_llm,
    "ollama": _build_ollama_llm,
}


@lru_cache
def get_pipeline() -> ConversionPipeline:
    """Build and cache the conversion pipeline.

    LLM provider is selected via ``DOC2OBSIDIAN_LLM`` (default: ``"openai"``).

    Provider-specific env vars:
        **openai**: ``OPENAI_API_KEY`` (required), ``OPENAI_MODEL``, ``OPENAI_BASE_URL``
        **ollama**: ``OLLAMA_MODEL``, ``OLLAMA_BASE_URL``
    """
    provider = os.getenv("DOC2OBSIDIAN_LLM", "openai")

    builder = _LLM_BUILDERS.get(provider)
    if builder is None:
        raise ValueError(
            f"Unsupported LLM provider: {provider!r}. "
            f"Supported providers: {', '.join(SUPPORTED_PROVIDERS)}"
        )

    return ConversionPipeline(
        parser=KreuzbergParser(),
        converter=ObsidianConverter(llm=builder()),
    )


def get_arq_pool(request: Request) -> ArqRedis:
    """Retrieve the arq connection pool stored in app state."""
    return request.app.state.arq_pool


def get_upload_dir(request: Request) -> Path:
    """Retrieve the upload directory stored in app state."""
    return request.app.state.upload_dir
