"""Propose an editable document for author review through an explicit host."""

from typing import Protocol

from loushang.ppt.document.structured import Document

from ._codec import decode, request

__all__ = ["DraftSource", "draft"]


class DraftSource(Protocol):
    """The host admits one turn and returns confirmed final text after cleanup."""

    async def complete(self, prompt: str, /) -> str: ...


async def draft(brief: str, *, source: DraftSource) -> Document:
    """Return a proposal without rendering, publishing or retrying a request."""
    prompt = request(brief)
    answer = await source.complete(prompt)
    return decode(answer)
