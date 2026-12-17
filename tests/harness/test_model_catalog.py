from __future__ import annotations

import json
from pathlib import Path

import pytest

from loushang.ai.model.domain import Model, Provider
from loushang.ai.model.registry import ModelRegistry as AiModelRegistry
from loushang.harness.model_catalog import ModelCatalog
from loushang.harness.runtime import RegistrationOwner, RegistrationScope


def _model_catalog_raw(
    *,
    provider: str = "custom",
    endpoint: str = "test-endpoint",
    model: str = "test-model",
    name: str,
    base_url: str,
    context_window: int,
    reasoning_effort: str,
) -> dict[str, object]:
    return {
        "providers": {
            provider: {
                "displayName": f"{name} provider",
                "endpoints": {
                    endpoint: {
                        "api": "openai-completions",
                        "baseUrl": base_url,
                        "adapter": {
                            "developerRole": False,
                            "maxOutputTokensField": "max_tokens",
                        },
                        "models": {
                            model: {
                                "displayName": name,
                                "capabilities": {
                                    "contextWindow": context_window,
                                    "reasoning": True,
                                    "reasoningEfforts": ["low", "high"],
                                },
                                "defaults": {
                                    "reasoningEffort": reasoning_effort,
                                    "maxOutputTokens": 4096,
                                },
                            }
                        },
                    }
                },
            }
        }
    }


def _write_model_catalog(
    directory: Path,
    raw: dict[str, object],
    *,
    filename: str = "model.json",
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / filename).write_text(json.dumps(raw), encoding="utf-8")


def test_model_catalog_reloads_only_when_project_layer_exists(
    tmp_path: Path,
    monkeypatch,
) -> None:
    catalog = ModelCatalog()
    calls: list[tuple[Path | None, Path | None]] = []
    monkeypatch.setattr(
        catalog,
        "reload",
        lambda *, user_dir=None, project_dir=None: calls.append(
            (user_dir, project_dir)
        ),
    )
    user_dir = tmp_path / "user-models"
    user_dir.mkdir()
    project_dir = tmp_path / "project-models"

    assert (
        catalog.reload_if_project_layer(
            user_dir=user_dir,
            project_dir=project_dir,
        )
        is False
    )
    assert calls == []

    project_dir.mkdir()

    assert (
        catalog.reload_if_project_layer(
            user_dir=user_dir,
            project_dir=project_dir,
        )
        is True
    )
    assert calls == [(user_dir, project_dir)]


def test_model_catalog_loads_same_user_and_project_directory_once(
    tmp_path: Path,
) -> None:
    catalog = ModelCatalog(AiModelRegistry())
    model_dir = tmp_path / "models"
    _write_model_catalog(
        model_dir,
        _model_catalog_raw(
            name="Shared directory model",
            base_url="http://localhost:8000/v1",
            context_window=131072,
            reasoning_effort="high",
        ),
    )

    catalog.reload(user_dir=model_dir, project_dir=model_dir)

    model = catalog.ai_registry.get_model("custom", "test-endpoint", "test-model")
    assert model.name == "Shared directory model"
    assert model.context_window == 131072


def test_model_catalog_loads_equivalent_directory_paths_once(
    tmp_path: Path,
) -> None:
    catalog = ModelCatalog(AiModelRegistry())
    model_dir = tmp_path / "models"
    _write_model_catalog(
        model_dir,
        _model_catalog_raw(
            name="Equivalent path model",
            base_url="http://localhost:8000/v1",
            context_window=131072,
            reasoning_effort="high",
        ),
    )

    catalog.reload(user_dir=model_dir, project_dir=model_dir / ".." / "models")

    assert (
        catalog.ai_registry.get_model("custom", "test-endpoint", "test-model").name
        == "Equivalent path model"
    )


def test_model_catalog_replaces_whole_models_in_priority_order(
    tmp_path: Path,
    monkeypatch,
) -> None:
    import loushang.harness.model_catalog as model_catalog_module

    builtin_dir = tmp_path / "builtin"
    user_dir = tmp_path / "user"
    project_dir = tmp_path / "project"
    for directory, name, context_window, effort in (
        (builtin_dir, "Built-in", 1000, "low"),
        (user_dir, "User", 2000, "low"),
        (project_dir, "Project", 3000, "high"),
    ):
        _write_model_catalog(
            directory,
            _model_catalog_raw(
                name=name,
                base_url=f"http://{name.lower()}.test/v1",
                context_window=context_window,
                reasoning_effort=effort,
            ),
        )
    builtin = ModelCatalog(AiModelRegistry())
    builtin.reload(user_dir=builtin_dir)
    monkeypatch.setattr(
        model_catalog_module,
        "load_builtin_model_registry",
        lambda: builtin.ai_registry,
    )
    catalog = ModelCatalog(AiModelRegistry())

    catalog.reload(user_dir=user_dir, project_dir=project_dir)
    project_model = catalog.ai_registry.get_model(
        "custom", "test-endpoint", "test-model"
    )

    assert project_model.name == "Project"
    assert project_model.base_url == "http://project.test/v1"
    assert project_model.context_window == 3000
    assert dict(project_model.defaults) == {
        "reasoningEffort": "high",
        "maxOutputTokens": 4096,
    }
    provider = catalog.ai_registry.get_provider("custom")
    assert provider is not None
    assert provider.name == "Project provider"
    endpoint = catalog.ai_registry.get_endpoint("custom", "test-endpoint")
    assert endpoint is not None
    assert endpoint.base_url == "http://project.test/v1"

    catalog.reload(user_dir=user_dir)
    user_model = catalog.ai_registry.get_model("custom", "test-endpoint", "test-model")

    assert user_model.name == "User"
    assert user_model.base_url == "http://user.test/v1"
    assert user_model.context_window == 2000
    assert user_model.defaults["reasoningEffort"] == "low"


def test_model_catalog_keeps_unmatched_models_when_overriding(
    tmp_path: Path,
    monkeypatch,
) -> None:
    import loushang.harness.model_catalog as model_catalog_module

    builtin_dir = tmp_path / "builtin"
    _write_model_catalog(
        builtin_dir,
        _model_catalog_raw(
            model="builtin-only",
            name="Built-in only",
            base_url="http://builtin.test/v1",
            context_window=1000,
            reasoning_effort="low",
        ),
    )
    builtin = ModelCatalog(AiModelRegistry())
    builtin.reload(user_dir=builtin_dir)
    monkeypatch.setattr(
        model_catalog_module,
        "load_builtin_model_registry",
        lambda: builtin.ai_registry,
    )
    user_dir = tmp_path / "user"
    _write_model_catalog(
        user_dir,
        _model_catalog_raw(
            model="user-only",
            name="User only",
            base_url="http://builtin.test/v1",
            context_window=2000,
            reasoning_effort="high",
        ),
    )
    catalog = ModelCatalog(AiModelRegistry())

    catalog.reload(user_dir=user_dir)

    assert (
        catalog.ai_registry.get_model(
            "custom", "test-endpoint", "builtin-only"
        ).base_url
        == "http://builtin.test/v1"
    )
    assert (
        catalog.ai_registry.get_model("custom", "test-endpoint", "user-only").base_url
        == "http://builtin.test/v1"
    )


def test_model_catalog_preserves_unmatched_model_endpoint_context(
    tmp_path: Path,
    monkeypatch,
) -> None:
    import loushang.harness.model_catalog as model_catalog_module

    builtin_dir = tmp_path / "builtin"
    _write_model_catalog(
        builtin_dir,
        _model_catalog_raw(
            model="builtin-only",
            name="Built-in only",
            base_url="http://builtin.test/v1",
            context_window=1000,
            reasoning_effort="low",
        ),
    )
    builtin = ModelCatalog(AiModelRegistry())
    builtin.reload(user_dir=builtin_dir)
    monkeypatch.setattr(
        model_catalog_module,
        "load_builtin_model_registry",
        lambda: builtin.ai_registry,
    )
    user_dir = tmp_path / "user"
    _write_model_catalog(
        user_dir,
        _model_catalog_raw(
            model="user-only",
            name="User only",
            base_url="http://user.test/v1",
            context_window=2000,
            reasoning_effort="high",
        ),
    )
    catalog = ModelCatalog(AiModelRegistry())

    catalog.reload(user_dir=user_dir)

    assert (
        catalog.ai_registry.get_model(
            "custom", "test-endpoint", "builtin-only"
        ).base_url
        == "http://builtin.test/v1"
    )
    assert (
        catalog.ai_registry.get_model("custom", "test-endpoint", "user-only").base_url
        == "http://user.test/v1"
    )


def test_model_catalog_still_rejects_duplicates_within_one_directory(
    tmp_path: Path,
) -> None:
    model_dir = tmp_path / "models"
    raw = _model_catalog_raw(
        name="Duplicate",
        base_url="http://localhost:8000/v1",
        context_window=131072,
        reasoning_effort="high",
    )
    _write_model_catalog(model_dir, raw, filename="a.json")
    _write_model_catalog(model_dir, raw, filename="z.json")
    catalog = ModelCatalog(AiModelRegistry())

    with pytest.raises(ValueError, match="duplicate model id") as exc_info:
        catalog.reload(user_dir=model_dir)

    assert "custom:test-endpoint:test-model" in str(exc_info.value)
    assert str(model_dir / "a.json") in str(exc_info.value)
    assert str(model_dir / "z.json") in str(exc_info.value)


def test_model_catalog_registration_compatibility_baseline() -> None:
    catalog = ModelCatalog(AiModelRegistry())
    first_model = Model(
        id="shared",
        provider="vendor",
        endpoint="default",
        api="custom",
        name="First model",
    )
    replacement_model = Model(
        id="shared",
        provider="vendor",
        endpoint="default",
        api="custom",
        name="Replacement model",
    )

    assert catalog.register_model(first_model) is None
    assert catalog.register_model(replacement_model) is None
    assert len(catalog.ai_registry.list_models()) == 1
    assert catalog.ai_registry.get_model("vendor", "default", "shared").name == (
        "Replacement model"
    )

    first_provider = Provider(id="provider", name="First provider")
    replacement_provider = Provider(id="provider", name="Replacement provider")
    assert catalog.register_provider(first_provider) is None
    assert catalog.register_provider(replacement_provider) is None
    registered_provider = catalog.ai_registry.get_provider("provider")
    assert registered_provider is not None
    assert registered_provider.name == "Replacement provider"

    assert catalog.unregister_provider("missing") is None
    assert catalog.unregister_provider("provider") is None
    assert catalog.ai_registry.get_provider("provider") is None


def test_model_catalog_bound_provider_removal_preserves_the_current_winner() -> None:
    import asyncio

    baseline = Provider(id="shared", name="Baseline")
    catalog = ModelCatalog(AiModelRegistry.from_providers({"shared": baseline}))
    old_owner = RegistrationOwner(
        owner_kind="extension",
        owner_id="models",
        runtime_id="session-1",
        generation=1,
    )
    new_owner = RegistrationOwner(
        owner_kind="extension",
        owner_id="models",
        runtime_id="session-1",
        generation=2,
    )
    old_lease = catalog.bind_provider(
        Provider(id="shared", name="Old generation"),
        owner=old_owner,
    )
    assert old_lease.state == "active"
    new_lease = catalog.stage_provider(
        Provider(id="shared", name="New generation"),
        owner=new_owner,
    )

    current = catalog.ai_registry.get_provider("shared")
    assert current is not None
    assert current.name == "Old generation"
    scope = RegistrationScope(new_owner)
    scope.add(new_lease)
    scope.commit()
    current = catalog.ai_registry.get_provider("shared")
    assert current is not None
    assert current.name == "New generation"
    assert asyncio.run(old_lease.dispose()).state == "removed"
    current = catalog.ai_registry.get_provider("shared")
    assert current is not None
    assert current.name == "New generation"
    assert asyncio.run(new_lease.dispose()).state == "removed"
    assert catalog.ai_registry.get_provider("shared") == baseline


def test_model_catalog_staged_provider_removal_is_owner_scoped_and_reversible() -> None:
    import asyncio

    old = Provider(id="shared", name="Old generation")
    catalog = ModelCatalog(AiModelRegistry())
    old_owner = RegistrationOwner(
        owner_kind="extension",
        owner_id="models",
        runtime_id="session-1",
        generation=1,
    )
    new_owner = RegistrationOwner(
        owner_kind="extension",
        owner_id="models",
        runtime_id="session-1",
        generation=2,
    )
    old_lease = catalog.bind_provider(old, owner=old_owner)
    removal = catalog.stage_provider_removal("shared", owner=new_owner)

    assert catalog.ai_registry.get_provider("shared") == old
    scope = RegistrationScope(new_owner)
    scope.add(removal)
    scope.commit()
    assert catalog.ai_registry.get_provider("shared") is None

    scope.rollback_commit()
    assert catalog.ai_registry.get_provider("shared") == old
    assert asyncio.run(removal.dispose()).state == "removed"
    assert catalog.ai_registry.get_provider("shared") == old
    assert asyncio.run(old_lease.dispose()).state == "removed"
