"""Product SDK compatibility, exports and callable-signature inspection."""

from __future__ import annotations

import inspect
import sys
from collections.abc import Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from importlib import import_module
from importlib.abc import InspectLoader, Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from types import CodeType, ModuleType
from typing import Any


def resolve_sdk_export(
    name: str,
    exports: Mapping[str, str | tuple[str, str]],
    namespace: dict[str, Any],
) -> Any:
    """Resolve a declared export to its original object and cache successful lookups."""
    try:
        route = exports[name]
    except KeyError as exc:
        module = namespace["__name__"]
        raise AttributeError(f"module {module!r} has no attribute {name!r}") from exc
    module, attribute = (route, name) if isinstance(route, str) else route
    value = getattr(import_module(module), attribute)
    namespace[name] = value
    return value


@dataclass(frozen=True, slots=True)
class SdkSurfaceSnapshot:
    export_names: tuple[str, ...]
    entry_signatures: Mapping[str, tuple[str, ...]]
    missing_exports: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.missing_exports

    def to_dict(self) -> dict[str, object]:
        return {
            "export_names": list(self.export_names),
            "entry_signatures": {
                name: list(parameters)
                for name, parameters in self.entry_signatures.items()
            },
            "missing_exports": list(self.missing_exports),
        }


@dataclass(frozen=True, slots=True)
class SdkSurfaceCompatibilityReport:
    missing_exports: tuple[str, ...] = ()
    missing_entries: tuple[str, ...] = ()
    signature_mismatches: Mapping[str, Mapping[str, tuple[str, ...]]] = field(
        default_factory=dict
    )
    broken_exports: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not (
            self.missing_exports
            or self.missing_entries
            or self.signature_mismatches
            or self.broken_exports
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "missing_exports": list(self.missing_exports),
            "missing_entries": list(self.missing_entries),
            "signature_mismatches": {
                name: {
                    "expected": list(values.get("expected", ())),
                    "actual": list(values.get("actual", ())),
                }
                for name, values in self.signature_mismatches.items()
            },
            "broken_exports": list(self.broken_exports),
        }


def get_sdk_surface_snapshot(
    module: ModuleType,
    *,
    entry_names: Sequence[str] = (),
) -> SdkSurfaceSnapshot:
    """Inspect one Product module without assuming its public entry names."""

    export_names = tuple(getattr(module, "__all__", ()))
    missing_exports = tuple(
        name for name in export_names if not hasattr(module, name)
    )
    entry_signatures: dict[str, tuple[str, ...]] = {}
    for name in entry_names:
        value = getattr(module, name, None)
        if callable(value):
            entry_signatures[name] = tuple(inspect.signature(value).parameters)
    return SdkSurfaceSnapshot(
        export_names=export_names,
        entry_signatures=entry_signatures,
        missing_exports=missing_exports,
    )


def check_sdk_surface_compatibility(
    module: ModuleType,
    *,
    entry_names: Sequence[str] = (),
    required_exports: Sequence[str] = (),
    required_entry_signatures: Mapping[str, Sequence[str]] | None = None,
) -> SdkSurfaceCompatibilityReport:
    """Compare a Product module against an injected public SDK contract."""

    entry_signatures = required_entry_signatures or {}
    compatibility_entry_names = (
        *entry_names,
        *(name for name in entry_signatures if name not in entry_names),
    )
    snapshot = get_sdk_surface_snapshot(
        module,
        entry_names=compatibility_entry_names,
    )
    export_names = set(snapshot.export_names)
    missing_exports = tuple(
        name
        for name in required_exports
        if name not in export_names or not hasattr(module, name)
    )
    missing_entries = tuple(
        name for name in entry_signatures if name not in snapshot.entry_signatures
    )
    signature_mismatches: dict[str, dict[str, tuple[str, ...]]] = {}
    for name, expected in entry_signatures.items():
        actual = snapshot.entry_signatures.get(name)
        if actual is None:
            continue
        expected_tuple = tuple(expected)
        if actual != expected_tuple:
            signature_mismatches[name] = {
                "expected": expected_tuple,
                "actual": actual,
            }
    return SdkSurfaceCompatibilityReport(
        missing_exports=missing_exports,
        missing_entries=missing_entries,
        signature_mismatches=signature_mismatches,
        broken_exports=snapshot.missing_exports,
    )


__all__ = [
    "SdkSurfaceCompatibilityReport",
    "SdkSurfaceSnapshot",
    "check_sdk_surface_compatibility",
    "get_sdk_surface_snapshot",
]


def _restore_identity(value: Any, canonical: str, legacy: str, seen: set[int]) -> None:
    if id(value) in seen:
        return
    seen.add(id(value))
    if isinstance(value, (classmethod, staticmethod)):
        _restore_identity(value.__func__, canonical, legacy, seen)
        return
    if isinstance(value, property):
        for accessor in (value.fget, value.fset, value.fdel):
            if accessor is not None:
                _restore_identity(accessor, canonical, legacy, seen)
        return
    if getattr(value, "__module__", None) != canonical:
        return
    if not isinstance(value, type) and type(value).__module__ == canonical:
        _restore_identity(type(value), canonical, legacy, seen)
        return
    wrapped = getattr(value, "__wrapped__", None)
    if wrapped is not None:
        _restore_identity(wrapped, canonical, legacy, seen)
    if isinstance(value, type):
        value.__module__ = legacy
        for member in tuple(vars(value).values()):
            _restore_identity(member, canonical, legacy, seen)
        for field in getattr(value, "__dataclass_fields__", {}).values():
            _restore_identity(field.default, canonical, legacy, seen)
            _restore_identity(field.default_factory, canonical, legacy, seen)
        return
    for default in getattr(value, "__defaults__", None) or ():
        _restore_identity(default, canonical, legacy, seen)
    for default in (getattr(value, "__kwdefaults__", None) or {}).values():
        _restore_identity(default, canonical, legacy, seen)
    # Read-only typing views derive their module from their original type.
    with suppress(AttributeError, TypeError):
        value.__module__ = legacy


def _restore_module_identities(
    namespace: Mapping[str, object], canonical: str, legacy: str,
) -> None:
    seen: set[int] = set()
    for value in tuple(namespace.values()):
        _restore_identity(value, canonical, legacy, seen)


class _ComponentLoader(Loader):
    def __init__(
        self, delegate: Any, canonical: str, legacy: str, aliases: Mapping[str, str]
    ) -> None:
        self._delegate = delegate
        self._canonical = canonical
        self._legacy = legacy
        self._aliases = aliases

    def create_module(self, spec: ModuleSpec) -> ModuleType | None:
        create = getattr(self._delegate, "create_module", None)
        return None if create is None else create(spec)

    def _source_name(self, fullname: str) -> str:
        if fullname != self._canonical and self._aliases.get(fullname) != self._canonical:
            raise ImportError(f"Loader cannot handle {fullname}")
        return self._canonical

    def get_code(self, fullname: str) -> Any:
        return self._delegate.get_code(self._source_name(fullname))

    def get_source(self, fullname: str) -> str | None:
        return self._delegate.get_source(self._source_name(fullname))

    def get_filename(self, fullname: str) -> str:
        return self._delegate.get_filename(self._source_name(fullname))

    def exec_module(self, module: ModuleType) -> None:
        # Definitions initially use the canonical name so dataclass decoration
        # observes the module protected by Python's ordinary import lock.
        module.__name__ = self._canonical
        self._delegate.exec_module(module)
        _restore_module_identities(vars(module), self._canonical, self._legacy)
        module.__name__ = self._legacy
        sys.modules[self._legacy] = module
        parent, _, name = self._legacy.rpartition(".")
        setattr(sys.modules[parent], name, module)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._delegate, name)


class _LegacyLoader(_ComponentLoader):
    def __init__(
        self, delegate: Any, canonical: str, legacy: str, aliases: Mapping[str, str]
    ) -> None:
        super().__init__(delegate, canonical, legacy, aliases)
        self._spec: ModuleSpec | None = None

    def create_module(self, spec: ModuleSpec) -> ModuleType:
        module = import_module(self._canonical)
        self._spec = module.__spec__
        return module

    def exec_module(self, module: ModuleType) -> None:
        # module_from_spec installs the requested legacy spec. Keep the actual
        # implementation spec for reload and source/resource inspection.
        module.__spec__ = self._spec
        # A flat alias can hold the module identity of fields imported through
        # its component alias. Bind both while their parent packages are loaded.
        for alias, canonical in self._aliases.items():
            if canonical != self._canonical or alias == self._legacy:
                continue
            parent, _, name = alias.rpartition(".")
            package = sys.modules.get(parent)
            if package is not None and sys.modules.setdefault(alias, module) is module:
                setattr(package, name, module)


_FacadeNames = tuple[str | tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class SdkModuleFacade:
    """An old module's imports and export order, with no implementation of its own."""

    docstring: str | None
    imports: tuple[tuple[str, tuple[str | tuple[str, str], ...]], ...]
    exports: tuple[str, ...] | None = None
    postponed_annotations: bool = False

    @classmethod
    def from_owner(
        cls, docstring: str, owner: str, names: _FacadeNames,
        *, compatibility_names: _FacadeNames = (),
        exports: tuple[str, ...] | None = None, postponed_annotations: bool = False,
    ) -> SdkModuleFacade:
        if compatibility_names and exports is None:
            return cls.with_compatibility_imports(
                docstring, ((owner, names, compatibility_names),),
                postponed_annotations=postponed_annotations,
            )
        return cls(docstring, ((owner, names + compatibility_names),), exports, postponed_annotations)

    @classmethod
    def with_compatibility_imports(
        cls,
        docstring: str | None,
        groups: tuple[tuple[str, _FacadeNames, _FacadeNames], ...],
        *,
        postponed_annotations: bool = False,
    ) -> SdkModuleFacade:
        """Bind each owner's public imports, then its compatibility-only names."""
        return cls(
            docstring,
            tuple((owner, public + compatibility) for owner, public, compatibility in groups),
            exports=tuple(
                name if isinstance(name, str) else name[1]
                for _, public, _ in groups for name in public
            ),
            postponed_annotations=postponed_annotations,
        )

    def source(self) -> str:
        lines = [] if self.docstring is None else [repr(self.docstring)]
        if self.postponed_annotations:
            lines.append("from __future__ import annotations")
        imported: list[str] = []
        for module, names in self.imports:
            lines.append(f"from {module} import (")
            for item in names:
                name, alias = (item, item) if isinstance(item, str) else item
                imported.append(alias)
                declaration = name if name == alias else f"{name} as {alias}"
                lines.append(f"    {declaration},")
            lines.append(")")
        exports = imported if self.exports is None else list(self.exports)
        lines.append(f"__all__ = {exports!r}")
        return "\n".join(lines) + "\n"


class _FacadeLoader(InspectLoader):
    def __init__(self, facade: SdkModuleFacade) -> None:
        self._facade = facade

    def get_filename(self, fullname: str) -> str:
        return f"sdk-facade://{fullname}"

    def get_source(self, fullname: str) -> str:
        return self._facade.source()

    def get_code(self, fullname: str) -> CodeType:
        return self.source_to_code(self.get_source(fullname), self.get_filename(fullname))


class SdkModuleImports(MetaPathFinder):
    """Resolve a Product's frozen names to its existing implementation modules."""

    def __init__(
        self,
        package: str,
        *,
        aliases: Mapping[str, str],
        legacy_identities: Mapping[str, str],
        bootstrap_marker: str,
        facades: Mapping[str, SdkModuleFacade] | None = None,
    ) -> None:
        self.package = package
        self._aliases = dict(aliases)
        self._legacy_identities = dict(legacy_identities)
        self._bootstrap_marker = bootstrap_marker
        self._facades = dict(facades or {})

    def _implementation_spec(
        self, fullname: str, path: Any, target: ModuleType | None = None
    ) -> ModuleSpec | None:
        facade = self._facades.get(fullname)
        if facade is not None:
            loader = _FacadeLoader(facade)
            spec = ModuleSpec(fullname, loader, origin=loader.get_filename(fullname))
            spec.has_location = True
            return spec
        # Respect the registered implementation owner, including frozen builds
        # and custom finders, rather than bypassing them with a filesystem lookup.
        for finder in sys.meta_path:
            if finder is self or getattr(finder, self._bootstrap_marker, False):
                continue
            find = getattr(finder, "find_spec", None)
            if find is not None:
                spec = find(fullname, path, target)
                if spec is not None:
                    return spec
        return None

    def find_spec(
        self,
        fullname: str,
        path: Any = None,
        target: ModuleType | None = None,
    ) -> ModuleSpec | None:
        if fullname in self._aliases:
            canonical = self._aliases[fullname]
            package = import_module(canonical.rpartition(".")[0])
            original = self._implementation_spec(canonical, package.__path__)
            if original is None or original.loader is None:
                return None
            legacy_spec = ModuleSpec(
                fullname,
                _LegacyLoader(original.loader, canonical, fullname, self._aliases),
                origin=original.origin,
            )
            legacy_spec.has_location = original.has_location
            return legacy_spec
        if fullname in self._legacy_identities or fullname in self._facades:
            spec = self._implementation_spec(fullname, path, target)
            legacy = self._legacy_identities.get(fullname)
            if spec is not None and spec.loader is not None and legacy is not None:
                spec.loader = _ComponentLoader(
                    spec.loader, fullname, legacy, self._aliases,
                )
            return spec
        return None


def install_sdk_module_imports(
    package: str,
    *,
    aliases: Mapping[str, str],
    legacy_identities: Mapping[str, str] | None = None,
    source_aliases: Mapping[str, str] | None = None,
    bootstrap_marker: str,
    facades: Mapping[str, SdkModuleFacade] | None = None,
) -> SdkModuleImports:
    """Install the finder, deriving legacy identities before applying source aliases.

    A source alias is a supported import spelling that must not change the
    canonical object's legacy module identity.
    """

    for finder in sys.meta_path:
        if isinstance(finder, SdkModuleImports) and finder.package == package:
            return finder
    finder = SdkModuleImports(
        package,
        aliases=aliases if source_aliases is None else {**aliases, **source_aliases},
        legacy_identities=(
            {canonical: legacy for legacy, canonical in aliases.items()}
            if legacy_identities is None else legacy_identities
        ),
        bootstrap_marker=bootstrap_marker,
        facades=facades,
    )
    sys.meta_path.insert(0, finder)
    return finder
