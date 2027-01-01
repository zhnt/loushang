"""Strict JSON codec for the closed G11 request and response algebra."""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from enum import Enum
from typing import TypeVar, cast

from .errors import AppErrorCodeV1, AppFailureV1, InvalidAppMessageError
from .model import (
    APP_PROTOCOL_VERSION,
    MAX_DISCOVERY_PAGE,
    MAX_THINKING_LEVELS,
    USER_CHOICE_MAX_OPTIONS,
    AckV1,
    AppOperationV1,
    AppRequestV1,
    AppResponseV1,
    AttachedSessionV1,
    AttachmentEventsV1,
    AttachmentEventV1,
    AttachmentReadEventsV1,
    InteractionOutcomeV1,
    InteractionRespondV1,
    MuxAttachmentV1,
    MuxAttachV1,
    MuxCloseV1,
    MuxCreateV1,
    MuxDetachV1,
    MuxListResultV1,
    MuxListV1,
    MuxMemberCloseV1,
    MuxMemberOpenV1,
    MuxReadV1,
    MuxSelectorV1,
    MuxSpaceMemberV1,
    MuxSpaceV1,
    SessionAvailabilityV1,
    SessionCompatibilityV1,
    SessionDiscoveryCandidateV1,
    SessionEventKindV1,
    SessionEventV1,
    SessionIdentityV1,
    SessionListResultV1,
    SessionListV1,
    SessionModelChoiceV1,
    SessionModelSelectV1,
    SessionModelsV1,
    SessionOpenSpecV1,
    SessionScopeV1,
    SessionSnapshotRequestV1,
    SessionSnapshotV1,
    SessionSubmissionModeV1,
    SessionThinkingV1,
    TranscriptRecordKindV1,
    TranscriptRecordV1,
    TurnInterruptV1,
    TurnTextV1,
    UserChoiceOptionV1,
    UserChoicePromptV1,
    WorkspaceInfoV1,
    WorkspaceModelsRequestV1,
    WorkspaceRequestV1,
    WorkspaceResultV1,
)
from .workspace_preview import (
    MAX_PREVIEW_ENTRIES,
    WorkspaceDirectoryPreviewV1,
    WorkspaceFilePreviewV1,
    WorkspacePreviewEntryV1,
    WorkspacePreviewRequestV1,
    WorkspacePreviewV1,
)

MAX_MESSAGE_BYTES = 1_048_576
_T = TypeVar("_T")
_EnumT = TypeVar("_EnumT", bound=Enum)
_Object = dict[str, object]


def _pairs(pairs: list[tuple[str, object]]) -> _Object:
    value: _Object = {}
    for key, item in pairs:
        if key in value:
            raise InvalidAppMessageError()
        value[key] = item
    return value


def _loads(payload: bytes) -> _Object:
    if type(payload) is not bytes or not payload or len(payload) > MAX_MESSAGE_BYTES:
        raise InvalidAppMessageError()
    try:
        value = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_pairs,
            parse_constant=lambda _value: (_ for _ in ()).throw(ValueError()),
        )
    except (UnicodeDecodeError, ValueError, TypeError, RecursionError):
        raise InvalidAppMessageError() from None
    if type(value) is not dict:
        raise InvalidAppMessageError()
    return cast(_Object, value)


def _dumps(value: Mapping[str, object]) -> bytes:
    encoder = json.JSONEncoder(
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    output = bytearray()
    try:
        for part in encoder.iterencode(value):
            chunk = part.encode("utf-8")
            if len(output) + len(chunk) > MAX_MESSAGE_BYTES:
                raise InvalidAppMessageError()
            output.extend(chunk)
    except (UnicodeError, ValueError, TypeError, RecursionError):
        raise InvalidAppMessageError() from None
    return bytes(output)


def _object(value: object, fields: set[str]) -> _Object:
    if type(value) is not dict or set(value) != fields:
        raise InvalidAppMessageError()
    return cast(_Object, value)


def _string(value: object) -> str:
    if type(value) is not str:
        raise InvalidAppMessageError()
    return value


def _integer(value: object) -> int:
    if type(value) is not int:
        raise InvalidAppMessageError()
    return value


def _boolean(value: object) -> bool:
    if type(value) is not bool:
        raise InvalidAppMessageError()
    return value


def _optional_string(value: object) -> str | None:
    return None if value is None else _string(value)


def _enum(enum_type: type[_EnumT], value: object) -> _EnumT:
    try:
        return enum_type(_string(value))
    except (TypeError, ValueError):
        raise InvalidAppMessageError() from None


def _construct(factory: Callable[..., _T], **values: object) -> _T:
    try:
        return factory(**values)
    except (TypeError, ValueError):
        raise InvalidAppMessageError() from None


def encode_request(request: AppRequestV1) -> bytes:
    if type(request) is not AppRequestV1:
        raise TypeError("request must be AppRequestV1")
    return _dumps(
        {
            "operation": request.operation.value,
            "payload": _encode_request_payload(request),
            "protocolVersion": request.protocol_version,
            "requestId": request.request_id,
        }
    )


def decode_request(payload: bytes) -> AppRequestV1:
    root = _object(
        _loads(payload),
        {"operation", "payload", "protocolVersion", "requestId"},
    )
    if root["protocolVersion"] != APP_PROTOCOL_VERSION:
        raise InvalidAppMessageError()
    operation = _enum(AppOperationV1, root["operation"])
    request_payload = _decode_request_payload(operation, root["payload"])
    return _construct(
        AppRequestV1,
        request_id=_string(root["requestId"]),
        operation=operation,
        payload=request_payload,
    )


def encode_response(response: AppResponseV1) -> bytes:
    if type(response) is not AppResponseV1:
        raise TypeError("response must be AppResponseV1")
    result = response.result
    result_type: str
    value: _Object
    if type(result) is WorkspaceResultV1:
        result_type, value = "workspaces", {"workspaces": [
            {"path": item.path, "scope": item.scope.value, "scopeFingerprint": item.scope_fingerprint,
             **({"workspace": item.workspace} if item.workspace is not None else {}),
             **({"inspection": item.inspection} if item.inspection is not None else {}),
             **({"preview": _encode_workspace_preview(item.preview)} if item.preview is not None else {})}
            for item in result.workspaces]}
    elif type(result) is AckV1:
        result_type, value = "ack", {}
    elif type(result) is AppFailureV1:
        result_type, value = "error", {"code": result.code.value}
    elif type(result) is MuxSpaceV1:
        result_type, value = "mux", _encode_mux(result)
    elif type(result) is MuxListResultV1:
        result_type, value = (
            "muxList",
            {"muxSpaces": [_encode_mux(item) for item in result.mux_spaces]}
            if result.complete is None else {"matches": list(result.matches), "complete": result.complete},
        )
    elif type(result) is MuxAttachmentV1:
        result_type, value = "attachment", _encode_attachment(result)
    elif type(result) is SessionSnapshotV1:
        result_type, value = "snapshot", _encode_snapshot(result)
    elif type(result) is SessionModelsV1:
        result_type, value = "sessionModels", {
            "currentId": result.current_id,
            "models": [
                {
                    "id": item.id,
                    "provider": item.provider,
                    "endpointId": item.endpoint_id,
                    "modelId": item.model_id,
                    "label": item.label,
                    "supportsThinking": item.supports_thinking,
                }
                for item in result.models
            ],
        }
        if result.thinking is not None:
            value["thinking"] = {
                "currentLevel": result.thinking.current_level,
                "availableLevels": list(result.thinking.available_levels),
            }
    elif type(result) is SessionListResultV1:
        result_type, value = "sessionList", _encode_session_list(result)
    elif type(result) is AttachmentEventsV1:
        result_type, value = (
            "events",
            {"events": [_encode_event(item) for item in result.events]},
        )
    else:
        raise TypeError("unsupported response result")
    return _dumps(
        {
            "protocolVersion": response.protocol_version,
            "requestId": response.request_id,
            "result": value,
            "resultType": result_type,
        }
    )


def decode_response(payload: bytes) -> AppResponseV1:
    root = _object(
        _loads(payload),
        {"protocolVersion", "requestId", "result", "resultType"},
    )
    if root["protocolVersion"] != APP_PROTOCOL_VERSION:
        raise InvalidAppMessageError()
    result_type = _string(root["resultType"])
    raw = root["result"]
    result: object
    if result_type == "workspaces":
        value = _object(raw, {"workspaces"})
        rows = value["workspaces"]
        if type(rows) is not list or len(rows) > 129:
            raise InvalidAppMessageError()
        workspaces = []
        for row in rows:
            fields = {"path", "scope", "scopeFingerprint"}
            if isinstance(row, dict):
                fields.update({"inspection", "preview", "workspace"} & row.keys())
            item = _object(row, fields)
            workspaces.append(_construct(WorkspaceInfoV1, path=_string(item["path"]),
                scope=_enum(SessionScopeV1, item["scope"]),
                scope_fingerprint=_string(item["scopeFingerprint"]), inspection=item.get("inspection"),
                workspace=item.get("workspace"),
                preview=_decode_workspace_preview(item["preview"]) if "preview" in item else None))
        result = _construct(WorkspaceResultV1, workspaces=tuple(workspaces))
    elif result_type == "ack":
        _object(raw, set())
        result = AckV1()
    elif result_type == "error":
        value = _object(raw, {"code"})
        result = _construct(
            AppFailureV1,
            code=_enum(AppErrorCodeV1, value["code"]),
        )
    elif result_type == "mux":
        result = _decode_mux(raw)
    elif result_type == "muxList" and type(raw) is dict and "matches" in raw:
        value = _object(raw, {"matches", "complete"})
        matches = value["matches"]
        if type(matches) is not list:
            raise InvalidAppMessageError()
        result = _construct(
            MuxListResultV1, mux_spaces=(), matches=tuple(_string(item) for item in matches),
            complete=_boolean(value["complete"]),
        )
    elif result_type == "muxList":
        value = _object(raw, {"muxSpaces"})
        muxes = value["muxSpaces"]
        if type(muxes) is not list:
            raise InvalidAppMessageError()
        result = _construct(
            MuxListResultV1,
            mux_spaces=tuple(_decode_mux(item) for item in muxes),
        )
    elif result_type == "attachment":
        result = _decode_attachment(raw)
    elif result_type == "snapshot":
        result = _decode_snapshot(raw)
    elif result_type == "sessionModels":
        fields = {"currentId", "models"}
        if type(raw) is dict and "thinking" in raw:
            fields.add("thinking")
        value = _object(raw, fields)
        models = value["models"]
        if type(models) is not list or len(models) > 256:
            raise InvalidAppMessageError()
        thinking = None
        if "thinking" in fields:
            settings = _object(value["thinking"], {"currentLevel", "availableLevels"})
            levels = settings["availableLevels"]
            if type(levels) is not list or len(levels) > MAX_THINKING_LEVELS:
                raise InvalidAppMessageError()
            thinking = _construct(
                SessionThinkingV1, current_level=_optional_string(settings["currentLevel"]),
                available_levels=tuple(_string(level) for level in levels),
            )
        result = _construct(
            SessionModelsV1,
            current_id=_optional_string(value["currentId"]),
            thinking=thinking,
            models=tuple(
                _construct(
                    SessionModelChoiceV1,
                    id=_string(item_value["id"]),
                    provider=_string(item_value["provider"]),
                    endpoint_id=_string(item_value["endpointId"]),
                    model_id=_string(item_value["modelId"]),
                    label=_string(item_value["label"]),
                    supports_thinking=_boolean(item_value["supportsThinking"]),
                )
                for item_value in (
                    _object(item, {"id", "provider", "endpointId", "modelId", "label", "supportsThinking"})
                    for item in models
                )
            ),
        )
    elif result_type == "sessionList":
        result = _decode_session_list(raw)
    elif result_type == "events":
        value = _object(raw, {"events"})
        events = value["events"]
        if type(events) is not list or len(events) > 64:
            raise InvalidAppMessageError()
        result = _construct(
            AttachmentEventsV1, events=tuple(_decode_event(item) for item in events)
        )
    else:
        raise InvalidAppMessageError()
    return _construct(
        AppResponseV1,
        request_id=_string(root["requestId"]),
        result=result,
    )


def encode_event(event: AttachmentEventV1) -> bytes:
    if type(event) is not AttachmentEventV1:
        raise TypeError("event must be AttachmentEventV1")
    return _dumps(_encode_event(event))


def _encode_event(event: AttachmentEventV1) -> _Object:
    return {
        "attachmentId": event.attachment_id,
        "event": {
            "cursor": event.event.cursor,
            "interactionId": event.event.interaction_id,
            "kind": event.event.kind.value,
            "sessionId": event.event.session_id,
            "text": event.event.text,
        },
        "memberId": event.member_id,
        "protocolVersion": APP_PROTOCOL_VERSION,
    }


def decode_event(payload: bytes) -> AttachmentEventV1:
    return _decode_event(_loads(payload))


def _decode_event(value: object) -> AttachmentEventV1:
    root = _object(
        value,
        {"attachmentId", "event", "memberId", "protocolVersion"},
    )
    if root["protocolVersion"] != APP_PROTOCOL_VERSION:
        raise InvalidAppMessageError()
    raw_event = _object(
        root["event"],
        {"cursor", "interactionId", "kind", "sessionId", "text"},
    )
    event = _construct(
        SessionEventV1,
        session_id=_string(raw_event["sessionId"]),
        cursor=_integer(raw_event["cursor"]),
        kind=_enum(SessionEventKindV1, raw_event["kind"]),
        text=_optional_string(raw_event["text"]),
        interaction_id=_optional_string(raw_event["interactionId"]),
    )
    return _construct(
        AttachmentEventV1,
        attachment_id=_string(root["attachmentId"]),
        member_id=_string(root["memberId"]),
        event=event,
    )


def _encode_workspace_preview(preview: WorkspacePreviewV1) -> _Object:
    if isinstance(preview, WorkspaceFilePreviewV1):
        return {"kind": "file", "path": preview.path, "text": preview.text}
    return {
        "kind": "directory", "path": preview.path, "limited": preview.limited,
        "entries": [{"name": entry.name, "kind": entry.kind} for entry in preview.entries],
    }


def _decode_workspace_preview(raw: object) -> WorkspacePreviewV1:
    if isinstance(raw, dict) and raw.get("kind") == "file":
        value = _object(raw, {"kind", "path", "text"})
        return _construct(WorkspaceFilePreviewV1, path=_string(value["path"]), text=_string(value["text"]))
    value = _object(raw, {"kind", "path", "entries", "limited"})
    if value["kind"] != "directory":
        raise InvalidAppMessageError()
    rows = value["entries"]
    if type(rows) is not list or len(rows) > MAX_PREVIEW_ENTRIES:
        raise InvalidAppMessageError()
    entries = []
    for row in rows:
        entry = _object(row, {"name", "kind"})
        entries.append(_construct(WorkspacePreviewEntryV1, name=_string(entry["name"]), kind=_string(entry["kind"])))
    return _construct(WorkspaceDirectoryPreviewV1, path=_string(value["path"]),
                      entries=tuple(entries), limited=_boolean(value["limited"]))


def _encode_request_payload(request: AppRequestV1) -> _Object:
    payload = request.payload
    operation = request.operation
    if operation is AppOperationV1.WORKSPACE:
        workspace = cast(WorkspaceRequestV1, payload)
        return {"action": workspace.action, "path": workspace.path,
                **({"workspaceId": workspace.workspace_id} if workspace.workspace_id is not None else {}),
                **({"name": workspace.name} if workspace.name is not None else {}),
                **({"pathId": workspace.path_id} if workspace.path_id is not None else {}),
                **({"alias": workspace.alias} if workspace.alias is not None else {}),
                **({"sessionId": workspace.session_id} if workspace.session_id is not None else {}),
                **({"scopeFingerprint": workspace.scope_fingerprint} if workspace.scope_fingerprint is not None else {}),
                **({"preview": {
                    "reference": workspace.preview.reference, "base": workspace.preview.base,
                    "scopeFingerprint": workspace.preview.scope_fingerprint,
                }} if workspace.preview is not None else {})}
    if operation is AppOperationV1.WORKSPACE_MODELS:
        models = cast(WorkspaceModelsRequestV1, payload)
        return {"path": models.path, **({"modelId": models.model_id} if models.model_id is not None else {}),
                **({"workspaceId": models.workspace_id} if models.workspace_id is not None else {})}
    if operation is AppOperationV1.MUX_CREATE:
        return {"name": cast(MuxCreateV1, payload).name}
    if operation is AppOperationV1.MUX_LIST:
        page = cast(MuxListV1, payload)
        return {} if page.query is None else {"query": page.query, "sessionIds": list(page.session_ids)}
    if operation is AppOperationV1.SESSIONS_LIST:
        query = cast(SessionListV1, payload)
        return {
            "productId": query.product_id,
            "scope": query.scope.value,
            "scopeFingerprint": query.scope_fingerprint,
            "limit": query.limit,
            "continuation": query.continuation,
        }
    if operation is AppOperationV1.ATTACHMENT_READ_EVENTS:
        poll = cast(AttachmentReadEventsV1, payload)
        return {
            "attachmentId": poll.attachment_id,
            "controllerGeneration": poll.controller_generation,
            "limit": poll.limit,
        }
    if operation in {AppOperationV1.MUX_READ, AppOperationV1.MUX_CLOSE}:
        return {
            "selector": _encode_selector(cast(MuxReadV1 | MuxCloseV1, payload).selector)
        }
    if operation is AppOperationV1.MUX_ATTACH:
        attach_value = cast(MuxAttachV1, payload)
        return {
            "mailboxCapacity": attach_value.mailbox_capacity,
            "selector": _encode_selector(attach_value.selector),
        }
    if operation is AppOperationV1.MUX_DETACH:
        detach_value = cast(MuxDetachV1, payload)
        return {
            "attachmentId": detach_value.attachment_id,
            "controllerGeneration": detach_value.controller_generation,
        }
    if operation is AppOperationV1.MEMBER_OPEN:
        open_value = cast(MuxMemberOpenV1, payload)
        return {
            "selector": _encode_selector(open_value.selector),
            "session": _encode_open_spec(open_value.session),
        }
    if operation is AppOperationV1.MEMBER_CLOSE:
        close_value = cast(MuxMemberCloseV1, payload)
        return {
            "closeSession": close_value.close_session,
            **({"deleteHistory": True} if close_value.delete_history else {}),
            "memberId": close_value.member_id,
            "selector": _encode_selector(close_value.selector),
        }
    if operation in {AppOperationV1.SESSION_SNAPSHOT, AppOperationV1.SESSION_MODELS}:
        return _encode_member_operation(cast(SessionSnapshotRequestV1, payload))
    if operation is AppOperationV1.SESSION_MODEL_SELECT:
        selection = cast(SessionModelSelectV1, payload)
        value = {**_encode_member_operation(selection), "modelId": selection.model_id}
        if selection.thinking_level is not None:
            value["thinkingLevel"] = selection.thinking_level
        return value
    if isinstance(payload, TurnTextV1):
        value = {**_encode_member_operation(payload), "text": payload.text}
        if payload.observed_cursor is not None:
            if operation is not AppOperationV1.TURN_STEER:
                raise ValueError("observed cursor requires steering")
            value["observedCursor"] = payload.observed_cursor
        return value
    if operation is AppOperationV1.TURN_INTERRUPT:
        return _encode_member_operation(cast(TurnInterruptV1, payload))
    if operation is AppOperationV1.INTERACTION_RESPOND:
        interaction_value = cast(InteractionRespondV1, payload)
        return {
            **_encode_member_operation(interaction_value),
            "interactionId": interaction_value.interaction_id,
            "outcome": interaction_value.outcome.value,
        }
    raise TypeError("unsupported request payload")


def _decode_request_payload(operation: AppOperationV1, raw: object) -> object:
    if operation is AppOperationV1.WORKSPACE:
        fields = {"action", "path"}
        if isinstance(raw, dict):
            fields.update({"sessionId", "preview", "workspaceId", "name", "pathId", "alias", "scopeFingerprint"} & raw.keys())
        value = _object(raw, fields)
        preview = None
        if "preview" in value:
            spec = _object(value["preview"], {"reference", "base", "scopeFingerprint"})
            preview = _construct(WorkspacePreviewRequestV1, reference=_string(spec["reference"]),
                                 base=_string(spec["base"]), scope_fingerprint=_string(spec["scopeFingerprint"]))
        return _construct(WorkspaceRequestV1, action=_string(value["action"]),
                          path=_optional_string(value["path"]), session_id=_optional_string(value.get("sessionId")),
                          preview=preview, workspace_id=_optional_string(value.get("workspaceId")),
                          name=_optional_string(value.get("name")), path_id=_optional_string(value.get("pathId")),
                          alias=_optional_string(value.get("alias")),
                          scope_fingerprint=_optional_string(value.get("scopeFingerprint")))
    if operation is AppOperationV1.WORKSPACE_MODELS:
        fields = {"path"} | ({"modelId", "workspaceId"} & raw.keys() if isinstance(raw, dict) else set())
        value = _object(raw, fields)
        return _construct(WorkspaceModelsRequestV1, path=_optional_string(value["path"]),
                          model_id=_optional_string(value.get("modelId")),
                          workspace_id=_optional_string(value.get("workspaceId")))
    if operation is AppOperationV1.MUX_CREATE:
        value = _object(raw, {"name"})
        return _construct(MuxCreateV1, name=_string(value["name"]))
    if operation is AppOperationV1.MUX_LIST:
        if raw == {}:
            return MuxListV1()
        value = _object(raw, {"query", "sessionIds"})
        ids = value["sessionIds"]
        if type(ids) is not list:
            raise InvalidAppMessageError()
        return _construct(MuxListV1, query=_string(value["query"]),
                          session_ids=tuple(_string(item) for item in ids))
    if operation is AppOperationV1.SESSIONS_LIST:
        value = _object(raw, {
            "productId", "scope", "scopeFingerprint", "limit", "continuation"
        })
        return _construct(
            SessionListV1,
            product_id=_string(value["productId"]),
            scope=_enum(SessionScopeV1, value["scope"]),
            scope_fingerprint=_string(value["scopeFingerprint"]),
            limit=_integer(value["limit"]),
            continuation=_optional_string(value["continuation"]),
        )
    if operation is AppOperationV1.ATTACHMENT_READ_EVENTS:
        value = _object(raw, {"attachmentId", "controllerGeneration", "limit"})
        return _construct(
            AttachmentReadEventsV1,
            attachment_id=_string(value["attachmentId"]),
            controller_generation=_integer(value["controllerGeneration"]),
            limit=_integer(value["limit"]),
        )
    if operation in {AppOperationV1.MUX_READ, AppOperationV1.MUX_CLOSE}:
        value = _object(raw, {"selector"})
        factory = MuxReadV1 if operation is AppOperationV1.MUX_READ else MuxCloseV1
        return _construct(factory, selector=_decode_selector(value["selector"]))
    if operation is AppOperationV1.MUX_ATTACH:
        value = _object(raw, {"mailboxCapacity", "selector"})
        return _construct(
            MuxAttachV1,
            selector=_decode_selector(value["selector"]),
            mailbox_capacity=_integer(value["mailboxCapacity"]),
        )
    if operation is AppOperationV1.MUX_DETACH:
        value = _object(raw, {"attachmentId", "controllerGeneration"})
        return _construct(
            MuxDetachV1,
            attachment_id=_string(value["attachmentId"]),
            controller_generation=_integer(value["controllerGeneration"]),
        )
    if operation is AppOperationV1.MEMBER_OPEN:
        value = _object(raw, {"selector", "session"})
        return _construct(
            MuxMemberOpenV1,
            selector=_decode_selector(value["selector"]),
            session=_decode_open_spec(value["session"]),
        )
    if operation is AppOperationV1.MEMBER_CLOSE:
        fields = {"closeSession", "memberId", "selector"}
        if type(raw) is dict and "deleteHistory" in raw:
            fields.add("deleteHistory")
        value = _object(raw, fields)
        return _construct(
            MuxMemberCloseV1,
            selector=_decode_selector(value["selector"]),
            member_id=_string(value["memberId"]),
            close_session=_boolean(value["closeSession"]),
            delete_history=_boolean(value.get("deleteHistory", False)),
        )
    if operation in {AppOperationV1.SESSION_SNAPSHOT, AppOperationV1.SESSION_MODELS}:
        return _decode_member_operation(SessionSnapshotRequestV1, raw, set())
    if operation is AppOperationV1.SESSION_MODEL_SELECT:
        fields = {"modelId"}
        if type(raw) is dict and "thinkingLevel" in raw:
            fields.add("thinkingLevel")
        return _decode_member_operation(SessionModelSelectV1, raw, fields)
    if operation in {
        AppOperationV1.TURN_START,
        AppOperationV1.TURN_STEER,
        AppOperationV1.TURN_FOLLOW_UP,
    }:
        fields = {"text"}
        if operation is AppOperationV1.TURN_STEER and type(raw) is dict and "observedCursor" in raw:
            fields.add("observedCursor")
        return _decode_member_operation(TurnTextV1, raw, fields)
    if operation is AppOperationV1.TURN_INTERRUPT:
        return _decode_member_operation(TurnInterruptV1, raw, set())
    if operation is AppOperationV1.INTERACTION_RESPOND:
        return _decode_member_operation(InteractionRespondV1, raw, {"interactionId", "outcome"})
    raise InvalidAppMessageError()


def _decode_member_operation(
    factory: Callable[..., _T],
    raw: object,
    extra_fields: set[str],
) -> _T:
    value = _object(
        raw,
        {"attachmentId", "controllerGeneration", "memberId", *extra_fields},
    )
    arguments: dict[str, object] = {
        "attachment_id": _string(value["attachmentId"]),
        "controller_generation": _integer(value["controllerGeneration"]),
        "member_id": _string(value["memberId"]),
    }
    if "text" in extra_fields:
        arguments["text"] = _string(value["text"])
    if "interactionId" in extra_fields:
        arguments["interaction_id"] = _string(value["interactionId"])
        arguments["outcome"] = _enum(InteractionOutcomeV1, value["outcome"])
    if "observedCursor" in extra_fields:
        arguments["observed_cursor"] = _integer(value["observedCursor"])
    if "modelId" in extra_fields:
        arguments["model_id"] = _string(value["modelId"])
    if "thinkingLevel" in extra_fields:
        arguments["thinking_level"] = _string(value["thinkingLevel"])
    return _construct(factory, **arguments)


def _encode_member_operation(value: object) -> _Object:
    return {
        "attachmentId": cast(str, getattr(value, "attachment_id")),
        "controllerGeneration": cast(int, getattr(value, "controller_generation")),
        "memberId": cast(str, getattr(value, "member_id")),
    }


def _encode_selector(value: MuxSelectorV1) -> _Object:
    return {"muxSpaceId": value.mux_space_id, "name": value.name}


def _decode_selector(raw: object) -> MuxSelectorV1:
    value = _object(raw, {"muxSpaceId", "name"})
    return _construct(
        MuxSelectorV1,
        mux_space_id=_optional_string(value["muxSpaceId"]),
        name=_optional_string(value["name"]),
    )


def _encode_session_list(value: SessionListResultV1) -> _Object:
    return {
        "productId": value.product_id,
        "scope": value.scope.value,
        "scopeFingerprint": value.scope_fingerprint,
        "snapshotId": value.snapshot_id,
        "complete": value.complete,
        "continuation": value.continuation,
        "omittedCount": value.omitted_count,
        "omittedCountExact": value.omitted_count_exact,
        "candidates": [
            {"identity": _encode_identity(item.identity), "title": item.title,
             "compatibility": item.compatibility.value,
             "availability": item.availability.value}
            for item in value.candidates
        ],
    }


def _decode_session_list(raw: object) -> SessionListResultV1:
    value = _object(raw, {
        "productId", "scope", "scopeFingerprint", "snapshotId", "complete",
        "continuation", "omittedCount", "omittedCountExact", "candidates",
    })
    raw_candidates = value["candidates"]
    if type(raw_candidates) is not list or len(raw_candidates) > MAX_DISCOVERY_PAGE:
        raise InvalidAppMessageError()
    candidates = []
    for raw_candidate in raw_candidates:
        item = _object(raw_candidate, {"identity", "title", "compatibility", "availability"})
        candidates.append(_construct(
            SessionDiscoveryCandidateV1,
            identity=_decode_identity(item["identity"]),
            title=_string(item["title"]),
            compatibility=_enum(SessionCompatibilityV1, item["compatibility"]),
            availability=_enum(SessionAvailabilityV1, item["availability"]),
        ))
    return _construct(
        SessionListResultV1,
        product_id=_string(value["productId"]),
        scope=_enum(SessionScopeV1, value["scope"]),
        scope_fingerprint=_string(value["scopeFingerprint"]),
        snapshot_id=_string(value["snapshotId"]),
        complete=_boolean(value["complete"]),
        continuation=_optional_string(value["continuation"]),
        omitted_count=_integer(value["omittedCount"]),
        omitted_count_exact=_boolean(value["omittedCountExact"]),
        candidates=tuple(candidates),
    )


def _encode_identity(value: SessionIdentityV1) -> _Object:
    return {
        "continuityId": value.continuity_id,
        "productId": value.product_id,
        "scope": value.scope.value,
        "scopeFingerprint": value.scope_fingerprint,
        "sessionId": value.session_id,
    }


def _decode_identity(raw: object) -> SessionIdentityV1:
    value = _object(
        raw,
        {"continuityId", "productId", "scope", "scopeFingerprint", "sessionId"},
    )
    return _construct(
        SessionIdentityV1,
        product_id=_string(value["productId"]),
        continuity_id=_string(value["continuityId"]),
        session_id=_string(value["sessionId"]),
        scope=_enum(SessionScopeV1, value["scope"]),
        scope_fingerprint=_string(value["scopeFingerprint"]),
    )


def _encode_open_spec(value: SessionOpenSpecV1) -> _Object:
    return {
        **({"compositionSet": value.composition_set} if value.composition_set is not None else {}),
        "continuityId": value.continuity_id,
        "productId": value.product_id,
        "scope": value.scope.value,
        "scopeFingerprint": value.scope_fingerprint,
        "sessionId": value.session_id,
        "title": value.title,
    }


def _decode_open_spec(raw: object) -> SessionOpenSpecV1:
    selected = type(raw) is dict and "compositionSet" in raw
    value = _object(
        raw,
        ({"compositionSet"} if selected else set()) | {
            "continuityId",
            "productId",
            "scope",
            "scopeFingerprint",
            "sessionId",
            "title",
        },
    )
    return _construct(
        SessionOpenSpecV1,
        composition_set=_string(value["compositionSet"]) if selected else None,
        product_id=_string(value["productId"]),
        continuity_id=_string(value["continuityId"]),
        scope=_enum(SessionScopeV1, value["scope"]),
        scope_fingerprint=_string(value["scopeFingerprint"]),
        title=_string(value["title"]),
        session_id=_optional_string(value["sessionId"]),
    )


def _encode_member(value: MuxSpaceMemberV1) -> _Object:
    return {
        "memberId": value.member_id,
        "position": value.position,
        "session": _encode_identity(value.session),
        "title": value.title,
    }


def _decode_member(raw: object) -> MuxSpaceMemberV1:
    value = _object(raw, {"memberId", "position", "session", "title"})
    return _construct(
        MuxSpaceMemberV1,
        member_id=_string(value["memberId"]),
        session=_decode_identity(value["session"]),
        title=_string(value["title"]),
        position=_integer(value["position"]),
    )


def _encode_mux(value: MuxSpaceV1) -> _Object:
    return {
        "members": [_encode_member(item) for item in value.members],
        "muxSpaceId": value.mux_space_id,
        "name": value.name,
        "revision": value.revision,
    }


def _decode_mux(raw: object) -> MuxSpaceV1:
    value = _object(raw, {"members", "muxSpaceId", "name", "revision"})
    members = value["members"]
    if type(members) is not list:
        raise InvalidAppMessageError()
    return _construct(
        MuxSpaceV1,
        mux_space_id=_string(value["muxSpaceId"]),
        name=_string(value["name"]),
        revision=_integer(value["revision"]),
        members=tuple(_decode_member(item) for item in members),
    )


def _encode_snapshot(value: SessionSnapshotV1) -> _Object:
    encoded: _Object = {
        "cursor": value.cursor,
        "identity": _encode_identity(value.identity),
        "records": [
            {"kind": item.kind.value, "text": item.text,
             **({"recordId": item.record_id} if item.record_id is not None else {}),
             **({"submissionId": item.submission_id} if item.submission_id is not None else {}),
             **({"resourceIds": list(item.resource_ids)} if item.resource_ids else {})}
            for item in value.records
        ],
        "revision": value.revision,
        "running": value.running,
        "title": value.title,
    }
    # Preserve the original v1 shape for ordinary Sessions. The optional
    # execution profile emits the added field only when legacy submission is
    # unsafe for this exact binding.
    if value.submission_mode is SessionSubmissionModeV1.EXECUTION:
        encoded["submissionMode"] = value.submission_mode.value
    if value.user_choice is not None:
        encoded["userChoice"] = _encode_user_choice(value.user_choice)
    return encoded


def _encode_user_choice(value: UserChoicePromptV1) -> _Object:
    return {
        "questionId": value.question_id,
        "question": value.question,
        "options": [
            {"id": option.id, "label": option.label, "description": option.description}
            for option in value.options
        ],
    }


def _decode_user_choice(raw: object) -> UserChoicePromptV1:
    value = _object(raw, {"questionId", "question", "options"})
    options = value["options"]
    if type(options) is not list or not 2 <= len(options) <= USER_CHOICE_MAX_OPTIONS:
        raise InvalidAppMessageError()
    decoded = []
    for raw_option in options:
        option = _object(raw_option, {"id", "label", "description"})
        decoded.append(_construct(
            UserChoiceOptionV1, id=option["id"], label=option["label"],
            description=option["description"],
        ))
    return _construct(
        UserChoicePromptV1, question_id=value["questionId"], question=value["question"],
        options=tuple(decoded),
    )


def _decode_snapshot(raw: object) -> SessionSnapshotV1:
    fields = {"cursor", "identity", "records", "revision", "running", "title"}
    if type(raw) is dict:
        fields.update({"submissionMode", "userChoice"} & raw.keys())
    value = _object(raw, fields)
    records = value["records"]
    if type(records) is not list:
        raise InvalidAppMessageError()
    submission_mode = (
        _enum(SessionSubmissionModeV1, value["submissionMode"])
        if "submissionMode" in value
        else SessionSubmissionModeV1.LEGACY
    )
    if "submissionMode" in value and submission_mode is not (
        SessionSubmissionModeV1.EXECUTION
    ):
        raise InvalidAppMessageError()
    decoded_records: list[TranscriptRecordV1] = []
    for raw_record in records:
        fields = {"kind", "text"}
        if type(raw_record) is dict:
            fields.update({"recordId", "resourceIds", "submissionId"} & raw_record.keys())
        record = _object(raw_record, fields)
        resources = record.get("resourceIds", [])
        if type(resources) is not list:
            raise InvalidAppMessageError()
        decoded_records.append(
            _construct(
                TranscriptRecordV1,
                kind=_enum(TranscriptRecordKindV1, record["kind"]),
                text=_string(record["text"]),
                record_id=_string(record["recordId"]) if "recordId" in record else None,
                resource_ids=tuple(_string(item) for item in resources),
                submission_id=_string(record["submissionId"]) if "submissionId" in record else None,
            )
        )
    return _construct(
        SessionSnapshotV1,
        identity=_decode_identity(value["identity"]),
        title=_string(value["title"]),
        cursor=_integer(value["cursor"]),
        revision=_integer(value["revision"]),
        running=_boolean(value["running"]),
        records=tuple(decoded_records),
        submission_mode=submission_mode,
        user_choice=_decode_user_choice(value["userChoice"]) if "userChoice" in value else None,
    )


def _encode_attachment(value: MuxAttachmentV1) -> _Object:
    return {
        "attachmentId": value.attachment_id,
        "controllerGeneration": value.controller_generation,
        "muxSpace": _encode_mux(value.mux_space),
        "sessions": [
            {
                "member": _encode_member(item.member),
                "snapshot": _encode_snapshot(item.snapshot),
            }
            for item in value.sessions
        ],
    }


def _decode_attachment(raw: object) -> MuxAttachmentV1:
    value = _object(
        raw,
        {"attachmentId", "controllerGeneration", "muxSpace", "sessions"},
    )
    sessions = value["sessions"]
    if type(sessions) is not list:
        raise InvalidAppMessageError()
    decoded: list[AttachedSessionV1] = []
    for raw_session in sessions:
        item = _object(raw_session, {"member", "snapshot"})
        decoded.append(
            _construct(
                AttachedSessionV1,
                member=_decode_member(item["member"]),
                snapshot=_decode_snapshot(item["snapshot"]),
            )
        )
    return _construct(
        MuxAttachmentV1,
        attachment_id=_string(value["attachmentId"]),
        mux_space=_decode_mux(value["muxSpace"]),
        controller_generation=_integer(value["controllerGeneration"]),
        sessions=tuple(decoded),
    )


def reject_non_finite_number(value: float) -> None:
    """Schema/conformance helper retained for direct decoder tests."""

    if not math.isfinite(value):
        raise InvalidAppMessageError()


__all__ = [
    "MAX_MESSAGE_BYTES",
    "decode_event",
    "decode_request",
    "decode_response",
    "encode_event",
    "encode_request",
    "encode_response",
]
