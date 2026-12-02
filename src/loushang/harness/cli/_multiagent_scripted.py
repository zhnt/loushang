"""Deterministic model and stream for the standard collaboration CLI."""

from __future__ import annotations

from dataclasses import replace
from typing import cast

from loushang.ai.event_stream.stream import AssistantMessageEventStream
from loushang.ai.model import (
    Capabilities,
    Model,
    ModelSelection,
)
from loushang.ai.types import AssistantMessage, TextPart, Usage, UsageCost
from loushang.harness.model_catalog import AiModelRegistry, ModelCatalog
from loushang.harness.session.bootstrap_services import BootstrapServices

SCRIPTED_MODEL = ModelSelection(
    provider="scripted",
    endpoint_id="anthropic-messages",
    model_id="multiagent-check",
)


def scripted_multiagent_services(
    base: BootstrapServices,
) -> BootstrapServices:
    """Replace only model resolution; preserve Product-scoped services."""

    catalog = ModelCatalog(ai_registry=AiModelRegistry())
    catalog.register_model(_scripted_model())
    return replace(base, model_registry=catalog)


async def scripted_multiagent_stream(
    _model: Model,
    context,
    options=None,
) -> AssistantMessageEventStream:
    """Return a deterministic response while exercising the real Agent loop."""

    del options
    prompt = context.messages[-1].content[0].text
    if prompt.startswith("Independently review"):
        text = (
            "Scripted review: the request was inspected independently; "
            "verify lifecycle cleanup and authority boundaries."
        )
    elif prompt.startswith("Synthesize"):
        text = (
            "Scripted synthesis: retain the lifecycle and authority checks, "
            "then proceed only after the focused tests pass."
        )
    elif prompt.startswith("Make the strongest"):
        text = "Scripted proposer: adopt the proposal for its bounded composition."
    elif prompt.startswith("Challenge"):
        text = "Scripted critic: adoption risks hidden lifecycle and rollback gaps."
    elif prompt.startswith("Act as an impartial"):
        text = (
            "Scripted judge: conditionally adopt after lifecycle and rollback "
            "tests pass."
        )
    else:
        text = "Scripted multi-agent response."
    message = AssistantMessage(
        role="assistant",
        content=[TextPart(type="text", text=text)],
        api="anthropic-messages",
        provider=SCRIPTED_MODEL.provider,
        endpoint=SCRIPTED_MODEL.endpoint_id,
        model=SCRIPTED_MODEL.model_id,
        response_id=None,
        usage=Usage(
            input=0,
            output=0,
            cache_read=0,
            cache_write=0,
            total_tokens=0,
            # Preserve the original scripted event usage payload.
            cost=cast(UsageCost, {}),
        ),
        stop_reason="stop",
        error_message=None,
        timestamp=0.0,
    )
    stream = AssistantMessageEventStream()
    stream.push({"type": "start", "partial": message})
    stream.push({"type": "text_start", "content_index": 0, "partial": message})
    stream.push(
        {
            "type": "text_delta",
            "content_index": 0,
            "delta": text,
            "partial": message,
        }
    )
    stream.push(
        {
            "type": "text_end",
            "content_index": 0,
            "content": text,
            "partial": message,
        }
    )
    stream.push(
        {
            "type": "done",
            "reason": "stop",
            "message": message,
        }
    )
    return stream


def _scripted_model() -> Model:
    return Model(
        id=SCRIPTED_MODEL.model_id,
        name="Scripted Multi-Agent Check",
        provider=SCRIPTED_MODEL.provider,
        endpoint="anthropic-messages",
        capabilities=Capabilities(
            reasoning=False,
            input=("text",),
            context_window=128000,
            max_tokens=4096,
        ),
    )
