"""One bounded set of grants per controller generation."""

from __future__ import annotations

from collections.abc import Callable
from weakref import WeakSet, ref

from loushang.appserver.protocol import AppErrorCodeV1, AppServiceError

from . import MuxObservationV1


class _View:
    __slots__ = ("__weakref__", "_group")

    def __init__(self, group: _ObservationGrants) -> None:
        # Even an abandoned or lagged view must not keep the application alive.
        self._group = ref(group)

    def read(self) -> tuple[int, ...]:
        group = self._group()
        if group is None or self not in group.views:
            raise AppServiceError(AppErrorCodeV1.STALE_ATTACHMENT)
        return group.project()

    def close(self) -> None:
        group = self._group()
        if group is not None:
            group.views.discard(self)


class _ObservationGrants:
    def __init__(self, project: Callable[[], tuple[int, ...]]) -> None:
        self.project = project
        self.views: WeakSet[_View] = WeakSet()

    def grant(self) -> MuxObservationV1:
        if len(self.views) >= 8:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        view = _View(self)
        self.views.add(view)
        return view

    def revoke_all(self) -> None:
        self.views.clear()
