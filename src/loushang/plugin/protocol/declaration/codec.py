from __future__ import annotations

from loushang.plugin.protocol.declaration.documents import PluginDeclarationDocument
from loushang.plugin.protocol.declaration.values import (
    MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES,
    PluginDeclarationCodecError,
    _raise_codec,
    encode_document,
)
from loushang.plugin.protocol.strict_json import (
    PluginJsonCodecError,
    StrictPluginJsonCodec,
)


class PluginDeclarationDocumentCodec:
    """Stateless strict byte codec for one declaration document."""

    @staticmethod
    def decode_bytes(encoded: bytes) -> PluginDeclarationDocument:
        if len(encoded) > MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES:
            _raise_codec(
                "plugin_declaration_document_too_large",
                "Plugin declaration document exceeds the byte limit",
            )
        try:
            value = StrictPluginJsonCodec.decode_bytes(encoded)
        except PluginJsonCodecError as exc:
            raise PluginDeclarationCodecError(str(exc), code=exc.code) from exc
        document = PluginDeclarationDocument.from_dict(value)
        try:
            StrictPluginJsonCodec.require_canonical_bytes(encoded, document.to_dict())
        except PluginJsonCodecError as exc:
            raise PluginDeclarationCodecError(str(exc), code=exc.code) from exc
        return document

    @staticmethod
    def encode_bytes(document: PluginDeclarationDocument) -> bytes:
        if not isinstance(document, PluginDeclarationDocument):
            raise TypeError("Plugin declaration codec requires a declaration document")
        return encode_document(document.to_dict())
