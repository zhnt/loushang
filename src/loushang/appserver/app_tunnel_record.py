"""Provision and read the independent AppServer tunnel credential."""

from __future__ import annotations

import os
from pathlib import Path
from secrets import token_bytes, token_hex

from .local_record import (
    APP_TUNNEL_ENDPOINT,
    LocalConnectionDirectoryV1,
    LocalConnectionRecordV1,
    LocalRecordError,
    LocalRecordErrorCodeV1,
    _record_stem,
    encode_connection_record,
)


def read_app_tunnel_record(home: Path) -> LocalConnectionRecordV1 | None:
    directory = LocalConnectionDirectoryV1(home / APP_TUNNEL_ENDPOINT)
    try:
        return directory.read(APP_TUNNEL_ENDPOINT)
    except LocalRecordError as error:
        if error.code != LocalRecordErrorCodeV1.NOT_FOUND:
            raise
        return None
    finally:
        directory.close()


def provision_app_tunnel_record(
    home: Path, port: int, *, application_id: str, product_id: str,
) -> Path:
    """Publish a separate app-only credential in a new private directory."""
    record = LocalConnectionRecordV1(
        endpoint=APP_TUNNEL_ENDPOINT, application_id=application_id, product_id=product_id,
        port=port, instance=token_hex(16), key=token_bytes(32), scopes=(),
        session_discovery=True, session_execution=True, mux_management=True, mux_closure=True,
    )
    directory = home / APP_TUNNEL_ENDPOINT
    directory.mkdir(mode=0o700)
    path = directory / (_record_stem(APP_TUNNEL_ENDPOINT) + ".json")
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(encode_connection_record(record))
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        directory.rmdir()
        raise
    return path
