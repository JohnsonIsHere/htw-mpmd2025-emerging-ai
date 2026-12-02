"""Configuration and tokenizer loading for PDF chunking."""

from __future__ import annotations

from dataclasses import dataclass


DEFAULT_TOKENIZER = "BAAI/bge-m3"


@dataclass(frozen=True, slots=True)
class ChunkConfig:
    """Settings shared by the fixed-size and section-based chunkers."""

    max_tokens: int = 500
    overlap_tokens: int = 50
    tokenizer_name: str = DEFAULT_TOKENIZER

    def __post_init__(self) -> None:
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be at least 1")
        if self.overlap_tokens < 0:
            raise ValueError("overlap_tokens cannot be negative")
        if self.overlap_tokens >= self.max_tokens:
            raise ValueError("overlap_tokens must be smaller than max_tokens")
        if not self.tokenizer_name.strip():
            raise ValueError("tokenizer_name cannot be empty")


def load_tokenizer(config: ChunkConfig | None = None):
    """Load the fast Hugging Face tokenizer for BGE-M3, not the embedding model.

    The tokenizer is loaded lazily so PDF extraction and unit tests do not need
    to download model files. Install the ``bge-tokenizer`` project extra before
    running the real chunking CLI for the first time.
    """

    settings = config or ChunkConfig()
    try:
        from transformers import AutoTokenizer
    except ImportError as exc:
        raise RuntimeError(
            "BGE-M3 tokenization requires the optional dependencies. "
            "Run: uv sync --extra bge-tokenizer"
        ) from exc

    try:
        tokenizer = AutoTokenizer.from_pretrained(
            settings.tokenizer_name,
            use_fast=True,
        )
    except Exception as exc:  # Hugging Face cache/network/model errors vary by version.
        raise RuntimeError(
            f"Could not load tokenizer {settings.tokenizer_name!r}. "
            "Check the network connection or Hugging Face cache."
        ) from exc

    if not getattr(tokenizer, "is_fast", False):
        raise RuntimeError(
            f"Tokenizer {settings.tokenizer_name!r} is not a fast tokenizer; "
            "offset mappings are required to preserve source text and pages."
        )
    return tokenizer
