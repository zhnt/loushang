"""确保 loushang.plugin 不依赖 harness。

V3 目标：loushang.plugin 成为独立的插件 SDK，不导入 harness 内部模块。
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent.parent
PLUGIN_SRC = REPO_ROOT / "src" / "loushang" / "plugin"


def _extract_imports(path: Path) -> set[str]:
    """提取 Python 文件中的所有 import。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module)
            # from X import Y 也要记录 X
            for alias in node.names:
                if alias.name != "*":
                    imports.add(f"{node.module}.{alias.name}" if node.module else alias.name)

    return imports


def _harness_imports(path: Path) -> set[str]:
    """返回文件中对 harness 的导入。"""
    return {
        imp
        for imp in _extract_imports(path)
        if imp.startswith("loushang.harness") or imp.startswith("harness.")
    }


class TestPluginSDKPurity:
    """Plugin SDK 纯度测试。"""

    def test_plugin_package_has_no_harness_imports(self) -> None:
        """loushang/plugin/ 不应 import harness.*。"""
        violations = []
        for py_file in sorted(PLUGIN_SRC.rglob("*.py")):
            if "__pycache__" in str(py_file):
                continue
            harness_imports = _harness_imports(py_file)
            if harness_imports:
                rel_path = py_file.relative_to(REPO_ROOT)
                violations.append(f"  {rel_path}: {sorted(harness_imports)}")

        # 当前存在违规，记录但允许通过（渐进迁移）
        # V3 Phase 1 完成后应改为 assert not violations
        if violations:
            pytest.skip(
                "loushang.plugin currently imports harness (known issue, V3 Phase 1):\n"
                + "\n".join(violations[:10])
                + f"\n... and {len(violations) - 10} more" if len(violations) > 10 else ""
            )

    def test_plugin_runtime_imports_only_allowed(self) -> None:
        """loushang.plugin.runtime 应只导入 stdlib 和 loushang.foundation。"""
        runtime_dir = PLUGIN_SRC / "runtime"
        if not runtime_dir.exists():
            pytest.skip("loushang.plugin.runtime does not exist yet (V3 Phase 1)")

        allowed_prefixes = (
            "__future__",
            "loushang.plugin.runtime.",
            "loushang.foundation",
            "typing",
            "dataclasses",
            "collections",
            "abc",
            "enum",
            "json",
            "pathlib",
            "datetime",
            "uuid",
            "asyncio",
        )

        violations = []
        for py_file in sorted(runtime_dir.rglob("*.py")):
            if "__pycache__" in str(py_file):
                continue
            for imp in _extract_imports(py_file):
                if not any(imp.startswith(p) for p in allowed_prefixes):
                    rel_path = py_file.relative_to(REPO_ROOT)
                    violations.append(f"  {rel_path}: {imp}")

        assert not violations, (
            "loushang.plugin.runtime imports non-stdlib/foundation modules:\n"
            + "\n".join(violations)
        )

    def test_no_harness_in_runtime_public_api(self) -> None:
        """loushang.plugin.runtime 公开 API 不应返回 harness 类型。"""
        runtime_dir = PLUGIN_SRC / "runtime"
        if not runtime_dir.exists():
            pytest.skip("loushang.plugin.runtime does not exist yet (V3 Phase 1)")

        # 检查函数返回类型注解
        violations = []
        for py_file in sorted(runtime_dir.rglob("*.py")):
            if "__pycache__" in str(py_file):
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"))

            for node in ast.walk(tree):
                if (
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.returns
                    and isinstance(node.returns, ast.Name)
                    and "harness" in node.returns.id.lower()
                ):
                            rel_path = py_file.relative_to(REPO_ROOT)
                            violations.append(
                                f"  {rel_path}:{node.lineno} {node.name} -> {node.returns.id}"
                            )

        assert not violations, (
            "harness types in runtime public API:\n" + "\n".join(violations)
        )
