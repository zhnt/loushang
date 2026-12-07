"""Coding entrypoints for independently provisioned AppServer tunnel credentials."""

from __future__ import annotations

from pathlib import Path

from loushang.appserver.app_tunnel_record import (
    provision_app_tunnel_record,
    read_app_tunnel_record,
)
from loushang.appserver.local_record import APP_TUNNEL_ENDPOINT as APP_TUNNEL_ENDPOINT
from loushang.appserver.local_record import LocalConnectionRecordV1


def read_app_tunnel(home: Path) -> LocalConnectionRecordV1 | None:
    return read_app_tunnel_record(home)


def provision_app_tunnel(home: Path, port: int) -> Path:
    from loushang.coding.hosted.managed.process import APPLICATION_ID

    return provision_app_tunnel_record(home, port, application_id=APPLICATION_ID, product_id="coding")
