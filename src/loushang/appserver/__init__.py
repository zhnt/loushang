"""AppServer scope: structural Product ports, wire contract and connection edges.

The package root exports the A0.4 structural Product ports. The protocol
module shares reasoning-level values with ``loushang.foundation``.

Contract surface (pure values and types):

- ``ports``: the A0.4 Product port bundle; immutable and lifecycle-free;
- ``protocol``: closed wire values, strict codecs and connection profiles;
- ``client``: the transport-neutral ``AppServicePortV1``, also available under
  its legacy name ``AppClientV1``.

Explicit-construction surface (no default route selects any of it):

- ``framing``, ``connection`` and ``stdio``: a framed request loop over IO the
  caller already owns and must close;
- ``remote_client``: the wire client for that same contract;
- ``local``: authenticated loopback connections using a private connection-record
  directory selected by the caller.

Importing this package starts nothing, finds no peer, selects no Product and
owns no application; those stay explicit outer-composition decisions.
"""

from .ports import (
    APPSERVER_PORT_CONTRACT_VERSION,
    AppServerProductPortsV1,
    AppServerSessionIdentityV1,
)

__all__ = [
    "APPSERVER_PORT_CONTRACT_VERSION",
    "AppServerProductPortsV1",
    "AppServerSessionIdentityV1",
]
