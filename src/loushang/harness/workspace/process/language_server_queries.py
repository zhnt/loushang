"""Execute bounded language-server requests and normalize their protocol results."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Generic, Literal, Protocol, TypeVar
from urllib.parse import unquote, urlparse

from ..documents import _FullTextRevision
from .lsp_positions import parse_lsp_range

_WireRange = tuple[tuple[int, int], tuple[int, int]]


class _QueryClient(Protocol):
    @property
    def server_capabilities(self) -> Mapping[str, object]: ...
    async def request(self, method: str, params: Mapping[str, object], /) -> object: ...


class _QueryRuntime(Protocol):
    @property
    def client(self) -> _QueryClient: ...


class _QuerySelection(Protocol):
    @property
    def definition_id(self) -> str: ...
    @property
    def file_path(self) -> Path: ...
    @property
    def language_id(self) -> str: ...


class _QueryDocument(_FullTextRevision, Protocol):
    @property
    def path(self) -> Path: ...
    @property
    def uri(self) -> str: ...


_SelectionCo = TypeVar("_SelectionCo", bound=_QuerySelection, covariant=True)
_SelectionContra = TypeVar("_SelectionContra", contravariant=True)
_RuntimeCo = TypeVar("_RuntimeCo", bound=_QueryRuntime, covariant=True)
_RuntimeContra = TypeVar("_RuntimeContra", contravariant=True)


class _Selector(Protocol[_SelectionCo]):
    @property
    def workspace_root(self) -> Path: ...
    async def select_async(self, path: str, /) -> _SelectionCo: ...


class _Supervisor(Protocol[_SelectionContra, _RuntimeCo]):
    async def ensure_runtime(
        self,
        selection: _SelectionContra,
        /,
        *,
        correlation_id: str,
        signal: object | None = None,
    ) -> _RuntimeCo: ...


class _Documents(Protocol[_RuntimeContra]):
    async def ensure_document(
        self,
        runtime: _RuntimeContra,
        path: Path,
        /,
        *,
        language_id: str,
    ) -> _QueryDocument: ...
    async def read_path(self, path: Path, /) -> str: ...


_SelectionT = TypeVar("_SelectionT", bound=_QuerySelection)
_RuntimeT = TypeVar("_RuntimeT", bound=_QueryRuntime)
_RangeT = TypeVar("_RangeT")
_QueryItemT = TypeVar("_QueryItemT")
_SymbolT = TypeVar("_SymbolT")
_QueryResultT = TypeVar("_QueryResultT")
_OutlineResultT = TypeVar("_OutlineResultT")


_MAX_OUTLINE_PROTOCOL_SYMBOLS = 2_000
_MAX_HOVER_CONTENT_PARTS = 64

_QUERY_METHODS = {
    "definition": "textDocument/definition",
    "references": "textDocument/references",
    "hover": "textDocument/hover",
    "implementation": "textDocument/implementation",
}
_QUERY_CAPABILITIES = {
    "definition": "definitionProvider",
    "references": "referencesProvider",
    "hover": "hoverProvider",
    "implementation": "implementationProvider",
}

_SYMBOL_KIND_NAMES = (
    "file",
    "module",
    "namespace",
    "package",
    "class",
    "method",
    "property",
    "field",
    "constructor",
    "enum",
    "interface",
    "function",
    "variable",
    "constant",
    "string",
    "number",
    "boolean",
    "array",
    "object",
    "key",
    "null",
    "enum_member",
    "struct",
    "event",
    "operator",
    "type_parameter",
)


class LanguageServerQueries(
    Generic[
        _SelectionT,
        _RuntimeT,
        _RangeT,
        _QueryItemT,
        _SymbolT,
        _QueryResultT,
        _OutlineResultT,
    ]
):
    """Bind Workspace query custody to a product's result records and limits."""

    __slots__ = ()

    selector: _Selector[_SelectionT]
    supervisor: _Supervisor[_SelectionT, _RuntimeT]
    documents: _Documents[_RuntimeT]

    _input_error: type[ValueError]
    _protocol_error: type[Exception]
    _external_warning: str
    _query_limit: int
    _hover_characters: int
    _outline_depth: int
    _outline_limit: int

    _make_query_result: Callable[..., _QueryResultT]
    _make_outline_result: Callable[..., _OutlineResultT]
    _make_location: Callable[..., _QueryItemT]
    _make_hover: Callable[..., _QueryItemT]
    _make_symbol: Callable[..., _SymbolT]
    _request_position: Callable[[str, int, int], dict[str, int]]
    _to_public_range: Callable[[str, _WireRange], _RangeT]
    _fallback_range: Callable[[_WireRange], _RangeT]

    async def inspect_symbol(
        self,
        *,
        path: str,
        line: int,
        character: int,
        query: str = "definition",
        include_declaration: bool = True,
        limit: int = 50,
        correlation_id: str,
        signal: object | None = None,
    ) -> _QueryResultT:
        self._validate_query_input(
            line=line,
            character=character,
            query=query,
            include_declaration=include_declaration,
            limit=limit,
        )
        server_id, runtime, document = await self._document_for_capability(
            path,
            _QUERY_CAPABILITIES[query],
            correlation_id=correlation_id,
            signal=signal,
        )
        if document is None:
            return self._make_query_result(
                items=(),
                count=0,
                truncated=False,
                server_id=server_id,
                document_version=None,
                readiness="unsupported",
                warnings=(f"language server does not advertise {query} support",),
            )
        lsp_position = self._request_position(document.content, line, character)
        params: dict[str, object] = {
            "textDocument": {"uri": document.uri},
            "position": lsp_position,
        }
        if query == "references":
            params["context"] = {"includeDeclaration": include_declaration}
        raw_result = await runtime.client.request(_QUERY_METHODS[query], params)
        if query == "hover":
            hover, truncated, warnings = self._normalize_hover(
                raw_result,
                source_document=document,
            )
            return self._make_query_result(
                items=() if hover is None else (hover,),
                count=0 if hover is None else 1,
                truncated=truncated,
                server_id=server_id,
                document_version=document.version,
                warnings=warnings,
            )
        locations, total, warnings = await self._normalize_locations(
            raw_result,
            source_document=document,
            limit=limit,
        )
        return self._make_query_result(
            items=locations,
            count=total,
            truncated=total > len(locations),
            server_id=server_id,
            document_version=document.version,
            warnings=warnings,
        )

    async def document_outline(
        self,
        *,
        path: str,
        depth: int = 4,
        limit: int = 200,
        correlation_id: str,
        signal: object | None = None,
    ) -> _OutlineResultT:
        self._validate_outline_input(depth=depth, limit=limit)
        server_id, runtime, document = await self._document_for_capability(
            path,
            "documentSymbolProvider",
            correlation_id=correlation_id,
            signal=signal,
        )
        if document is None:
            return self._make_outline_result(
                items=(),
                count=0,
                truncated=False,
                server_id=server_id,
                document_version=None,
                readiness="unsupported",
                warnings=(
                    "language server does not advertise document symbol support",
                ),
            )
        raw_result = await runtime.client.request(
            "textDocument/documentSymbol",
            {"textDocument": {"uri": document.uri}},
        )
        normalizer = _OutlineNormalizer(
            content=document.content,
            document_uri=document.uri,
            depth=depth,
            limit=limit,
            convert_range=self._convert_range,
            make_symbol=self._make_symbol,
            protocol_error=self._protocol_error,
        )
        items = normalizer.normalize(raw_result)
        return self._make_outline_result(
            items=items,
            count=normalizer.count,
            truncated=normalizer.truncated,
            server_id=server_id,
            document_version=document.version,
            warnings=tuple(normalizer.warnings),
        )

    async def _document_for_capability(
        self,
        path: str,
        capability: str,
        *,
        correlation_id: str,
        signal: object | None,
    ) -> tuple[str, _RuntimeT, _QueryDocument | None]:
        selection = await self.selector.select_async(path)
        runtime = await self.supervisor.ensure_runtime(
            selection, correlation_id=correlation_id, signal=signal
        )
        if not _supports_capability(runtime.client.server_capabilities, capability):
            return selection.definition_id, runtime, None
        document = await self.documents.ensure_document(
            runtime, selection.file_path, language_id=selection.language_id
        )
        return selection.definition_id, runtime, document

    async def _normalize_locations(
        self,
        raw_result: object,
        *,
        source_document: _QueryDocument,
        limit: int,
    ) -> tuple[tuple[_QueryItemT, ...], int, tuple[str, ...]]:
        if raw_result is None:
            return (), 0, ()
        raw_locations = raw_result if isinstance(raw_result, list) else [raw_result]
        warnings: list[str] = []
        normalized: list[_QueryItemT] = []
        for raw_location in raw_locations[:limit]:
            normalized.append(
                await self._normalize_location(
                    raw_location,
                    source_document=source_document,
                    warnings=warnings,
                )
            )
        return tuple(normalized), len(raw_locations), tuple(dict.fromkeys(warnings))

    async def _normalize_location(
        self,
        raw_location: object,
        *,
        source_document: _QueryDocument,
        warnings: list[str],
    ) -> _QueryItemT:
        if not isinstance(raw_location, Mapping):
            raise self._protocol_error("semantic location result items must be objects")
        uri = raw_location.get("uri", raw_location.get("targetUri"))
        raw_range = raw_location.get(
            "range",
            raw_location.get("targetSelectionRange", raw_location.get("targetRange")),
        )
        if not isinstance(uri, str) or not isinstance(raw_range, Mapping):
            raise self._protocol_error(
                "semantic location result is missing a URI or range"
            )
        lsp_range = self._parse_range(raw_range)

        target_path = _file_uri_path(uri)
        if target_path is None:
            warnings.append("semantic query target uses a non-file URI")
            return self._make_location(
                path=None,
                uri=uri,
                range=self._fallback_range(lsp_range),
                external=True,
                readable=False,
            )
        target_path = target_path.resolve()
        workspace_root = self.selector.workspace_root
        if not target_path.is_relative_to(workspace_root):
            warnings.append(self._external_warning)
            return self._make_location(
                path=None,
                uri=uri,
                range=self._fallback_range(lsp_range),
                external=True,
                readable=False,
            )

        try:
            content = (
                source_document.content
                if target_path == source_document.path
                else await self.documents.read_path(target_path)
            )
            public_range = self._to_public_range(content, lsp_range)
        except (OSError, UnicodeError, self._input_error):
            warnings.append(
                "semantic query target could not be read for position conversion"
            )
            return self._make_location(
                path=target_path.relative_to(workspace_root).as_posix(),
                uri=uri,
                range=self._fallback_range(lsp_range),
                readable=False,
            )
        return self._make_location(
            path=target_path.relative_to(workspace_root).as_posix(),
            uri=uri,
            range=public_range,
        )

    def _normalize_hover(
        self,
        raw_result: object,
        *,
        source_document: _QueryDocument,
    ) -> tuple[_QueryItemT | None, bool, tuple[str, ...]]:
        if raw_result is None:
            return None, False, ()
        if not isinstance(raw_result, Mapping):
            raise self._protocol_error("hover result must be an object or null")
        if "contents" not in raw_result:
            raise self._protocol_error("hover result is missing contents")

        contents, kind, truncated = self._normalize_hover_contents(
            raw_result["contents"]
        )
        raw_range = raw_result.get("range")
        public_range = None
        if raw_range is not None:
            if not isinstance(raw_range, Mapping):
                raise self._protocol_error("hover range must be an object")
            public_range = self._convert_range(source_document.content, raw_range)
        warnings = (
            ("hover contents were truncated to the configured content limits",)
            if truncated
            else ()
        )
        return (
            self._make_hover(contents=contents, kind=kind, range=public_range),
            truncated,
            warnings,
        )

    def _normalize_hover_contents(
        self,
        raw_contents: object,
    ) -> tuple[str, Literal["markdown", "plaintext"], bool]:
        if isinstance(raw_contents, str):
            contents, truncated = self._bound_hover_content(raw_contents)
            return contents, "markdown", truncated
        if isinstance(raw_contents, Mapping):
            if "kind" in raw_contents:
                kind = raw_contents.get("kind")
                value = raw_contents.get("value")
                if kind not in {"markdown", "plaintext"} or not isinstance(value, str):
                    raise self._protocol_error(
                        "hover MarkupContent requires a supported kind and string value"
                    )
                contents, truncated = self._bound_hover_content(value)
                return contents, kind, truncated
            contents = self._normalize_marked_string(raw_contents)
            contents, truncated = self._bound_hover_content(contents)
            return contents, "markdown", truncated
        if isinstance(raw_contents, list):
            protocol_truncated = len(raw_contents) > _MAX_HOVER_CONTENT_PARTS
            parts = [
                item if isinstance(item, str) else self._normalize_marked_string(item)
                for item in raw_contents[:_MAX_HOVER_CONTENT_PARTS]
            ]
            contents, content_truncated = self._bound_hover_content("\n\n".join(parts))
            return contents, "markdown", protocol_truncated or content_truncated
        raise self._protocol_error("hover contents use an unsupported LSP shape")

    def _normalize_marked_string(self, raw_value: object) -> str:
        if not isinstance(raw_value, Mapping):
            raise self._protocol_error(
                "hover MarkedString items must be strings or objects"
            )
        language = raw_value.get("language")
        value = raw_value.get("value")
        if not isinstance(language, str) or not isinstance(value, str):
            raise self._protocol_error(
                "hover MarkedString objects require language and value strings"
            )
        normalized_language = language.strip()
        if len(normalized_language) > 64 or any(
            character
            not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_+-.#"
            for character in normalized_language
        ):
            normalized_language = ""
        return f"```{normalized_language}\n{value}\n```"

    def _bound_hover_content(self, contents: str) -> tuple[str, bool]:
        if len(contents) <= self._hover_characters:
            return contents, False
        return contents[: self._hover_characters], True

    def _parse_range(self, raw_range: Mapping[str, object]) -> _WireRange:
        return parse_lsp_range(raw_range, error_type=self._protocol_error)

    def _convert_range(self, content: str, raw_range: Mapping[str, object]) -> _RangeT:
        return self._to_public_range(content, self._parse_range(raw_range))

    def _validate_query_input(
        self,
        *,
        line: int,
        character: int,
        query: str,
        include_declaration: bool,
        limit: int,
    ) -> None:
        if not isinstance(query, str) or query not in _QUERY_METHODS:
            supported = ", ".join(_QUERY_METHODS)
            raise self._input_error(f"query must be one of: {supported}")
        if not isinstance(include_declaration, bool):
            raise self._input_error("include_declaration must be a boolean")
        for name, value in (("line", line), ("character", character)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise self._input_error(f"{name} must be a positive integer")
        self._require_bounded_query_integer("limit", limit, self._query_limit)

    def _validate_outline_input(self, *, depth: int, limit: int) -> None:
        self._require_bounded_query_integer("depth", depth, self._outline_depth)
        self._require_bounded_query_integer("limit", limit, self._outline_limit)

    def _require_bounded_query_integer(
        self, name: str, value: object, maximum: int
    ) -> None:
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or not 1 <= value <= maximum
        ):
            raise self._input_error(f"{name} must be between 1 and {maximum}")


def _supports_capability(
    capabilities: Mapping[str, object],
    capability_name: str,
) -> bool:
    value = capabilities.get(capability_name)
    return value is True or isinstance(value, Mapping)


class _OutlineNormalizer(Generic[_RangeT, _SymbolT]):
    def __init__(
        self,
        *,
        content: str,
        document_uri: str,
        depth: int,
        limit: int,
        convert_range: Callable[[str, Mapping[str, object]], _RangeT],
        make_symbol: Callable[..., _SymbolT],
        protocol_error: type[Exception],
    ) -> None:
        self._content = content
        self._document_uri = document_uri
        self._depth = depth
        self._limit = limit
        self._convert_range = convert_range
        self._make_symbol = make_symbol
        self._protocol_error = protocol_error
        self.count = 0
        self._emitted = 0
        self.truncated = False
        self.warnings: list[str] = []

    def normalize(self, raw_result: object) -> tuple[_SymbolT, ...]:
        if raw_result is None:
            return ()
        if not isinstance(raw_result, list):
            raise self._protocol_error("documentSymbol result must be an array or null")
        return self._visit(raw_result, level=1)

    def _visit(self, raw_items: list[object], *, level: int) -> tuple[_SymbolT, ...]:
        items: list[_SymbolT] = []
        for raw_item in raw_items:
            if not self._reserve_protocol_item():
                break
            if not isinstance(raw_item, Mapping):
                raise self._protocol_error("documentSymbol items must be objects")
            raw_children = raw_item.get("children", ())
            if not isinstance(raw_children, list | tuple):
                raise self._protocol_error("documentSymbol children must be an array")
            children_values = list(raw_children)
            if level > self._depth or self._emitted >= self._limit:
                self.truncated = True
                self._count_omitted(children_values)
                continue

            self._emitted += 1
            children: tuple[_SymbolT, ...] = ()
            if children_values:
                if level == self._depth:
                    self.truncated = True
                    self._count_omitted(children_values)
                else:
                    children = self._visit(children_values, level=level + 1)
            items.append(self._parse_symbol(raw_item, children=children))
        return tuple(items)

    def _reserve_protocol_item(self) -> bool:
        if self.count >= _MAX_OUTLINE_PROTOCOL_SYMBOLS:
            self.truncated = True
            warning = "language server returned too many document symbols"
            if warning not in self.warnings:
                self.warnings.append(warning)
            return False
        self.count += 1
        return True

    def _count_omitted(self, raw_items: list[object]) -> None:
        pending = list(reversed(raw_items))
        while pending:
            raw_item = pending.pop()
            if not self._reserve_protocol_item():
                return
            if isinstance(raw_item, Mapping):
                raw_children = raw_item.get("children", ())
                if isinstance(raw_children, list | tuple):
                    pending.extend(reversed(raw_children))

    def _parse_symbol(
        self,
        raw_symbol: Mapping[str, object],
        *,
        children: tuple[_SymbolT, ...],
    ) -> _SymbolT:
        name = raw_symbol.get("name")
        kind = raw_symbol.get("kind")
        if not isinstance(name, str) or not name:
            raise self._protocol_error("documentSymbol name must be a non-empty string")
        if (
            not isinstance(kind, int)
            or isinstance(kind, bool)
            or not 1 <= kind <= len(_SYMBOL_KIND_NAMES)
        ):
            raise self._protocol_error("documentSymbol kind is outside the LSP range")

        raw_range = raw_symbol.get("range")
        raw_selection_range = raw_symbol.get("selectionRange")
        container_name = raw_symbol.get("containerName")
        if raw_range is None:
            raw_location = raw_symbol.get("location")
            if not isinstance(raw_location, Mapping):
                raise self._protocol_error(
                    "documentSymbol item is missing range or location"
                )
            if raw_location.get("uri") != self._document_uri:
                raise self._protocol_error(
                    "documentSymbol location must refer to the requested document"
                )
            raw_range = raw_location.get("range")
            raw_selection_range = raw_range
        if not isinstance(raw_range, Mapping) or not isinstance(
            raw_selection_range, Mapping
        ):
            raise self._protocol_error("documentSymbol ranges must be objects")
        detail = raw_symbol.get("detail")
        if detail is not None and not isinstance(detail, str):
            raise self._protocol_error("documentSymbol detail must be a string")
        if container_name is not None and not isinstance(container_name, str):
            raise self._protocol_error("documentSymbol containerName must be a string")
        return self._make_symbol(
            name=name,
            kind=kind,
            kind_name=_SYMBOL_KIND_NAMES[kind - 1],
            range=self._convert_range(self._content, raw_range),
            selection_range=self._convert_range(self._content, raw_selection_range),
            detail=detail,
            container_name=container_name,
            children=children,
        )


def _file_uri_path(uri: str) -> Path | None:
    parsed = urlparse(uri)
    if parsed.scheme != "file" or parsed.netloc not in {"", "localhost"}:
        return None
    return Path(unquote(parsed.path))
