"""锁定 harness 子包间依赖，防止新增循环或未声明的边。

基线文件: tests/architecture/harness_dependency_baseline.json
生成工具: scripts/arch/analyze_import_graph.py
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
BASELINE_PATH = REPO_ROOT / "tests" / "architecture" / "harness_dependency_baseline.json"


def _run_analyzer(*args: str) -> dict:
    """运行 import graph 分析器并返回 JSON 结果。"""
    cmd = [
        str(REPO_ROOT / ".venv" / "bin" / "python"),
        "scripts/arch/analyze_import_graph.py",
        "src/loushang/harness",
        "--granularity",
        "subsystem",
        "--package-prefix",
        "loushang.harness",
        "--limit",
        "500",
        "--pretty",
        *args,
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert result.returncode == 0, f"Analyzer failed: {result.stderr}"
    return json.loads(result.stdout)


def _load_baseline() -> dict:
    """加载基线文件。"""
    with open(BASELINE_PATH) as f:
        return json.load(f)


def _current_edges() -> set[tuple[str, str]]:
    """获取当前 harness 子包间依赖边。"""
    data = _run_analyzer("--query", "edges")
    return {
        (e["source"].replace("loushang.harness.", ""), e["target"].replace("loushang.harness.", ""))
        for e in data["results"]
    }


def _has_cycle(edges: set[tuple[str, str]]) -> list[list[str]] | None:
    """检测依赖图中的循环。返回循环路径或 None。"""
    # 构建邻接表
    graph: dict[str, set[str]] = {}
    for src, tgt in edges:
        graph.setdefault(src, set()).add(tgt)
        graph.setdefault(tgt, set())

    # Kahn 算法检测拓扑排序
    in_degree = {node: 0 for node in graph}
    for src, tgts in graph.items():
        for tgt in tgts:
            in_degree[tgt] += 1

    queue = [n for n, d in in_degree.items() if d == 0]
    processed = 0

    while queue:
        node = queue.pop()
        processed += 1
        for tgt in graph.get(node, set()):
            in_degree[tgt] -= 1
            if in_degree[tgt] == 0:
                queue.append(tgt)

    # 如果有未处理的节点，说明有循环
    if processed < len(graph):
        # 找出循环中的节点
        remaining = {n for n, d in in_degree.items() if d > 0}
        return [sorted(remaining)]
    return None


class TestHarnessDependencyBaseline:
    """Harness 子包依赖基线测试。"""

    def test_baseline_file_exists(self) -> None:
        """基线文件必须存在。"""
        assert BASELINE_PATH.exists(), f"Baseline file not found: {BASELINE_PATH}"

    def test_no_new_edges_without_whitelist_update(self) -> None:
        """新增依赖边必须显式更新基线文件。"""
        baseline = _load_baseline()
        baseline_edges = {(e["source"], e["target"]) for e in baseline["edges"]}
        current_edges = _current_edges()

        new_edges = current_edges - baseline_edges
        assert not new_edges, (
            f"New harness dependency edges detected:\n"
            f"{sorted(new_edges)}\n"
            f"If intentional, update {BASELINE_PATH.name}"
        )

    def test_no_removed_critical_edges(self) -> None:
        """关键依赖边不允许删除。"""
        baseline = _load_baseline()
        baseline_critical = {tuple(e) for e in baseline["critical_edges"]}
        current_edges = _current_edges()

        removed = baseline_critical - current_edges
        assert not removed, (
            f"Critical harness dependency edges removed:\n"
            f"{sorted(removed)}\n"
            f"If intentional, update {BASELINE_PATH.name}"
        )

    def test_no_cycles(self) -> None:
        """不允许引入循环依赖。"""
        current_edges = _current_edges()
        cycles = _has_cycle(current_edges)
        assert cycles is None, f"Dependency cycles detected: {cycles}"

    def test_baseline_is_sorted(self) -> None:
        """基线文件中的边必须按字母序排列，便于审查。"""
        baseline = _load_baseline()
        edges = [(e["source"], e["target"]) for e in baseline["edges"]]
        assert edges == sorted(edges), "Baseline edges are not sorted"

    def test_subpackage_count_matches(self) -> None:
        """子包数量必须与基线一致。"""
        baseline = _load_baseline()
        current_edges = _current_edges()

        current_subpackages = set()
        for src, tgt in current_edges:
            current_subpackages.add(src)
            current_subpackages.add(tgt)

        baseline_subpackages = set()
        for e in baseline["edges"]:
            baseline_subpackages.add(e["source"])
            baseline_subpackages.add(e["target"])

        assert current_subpackages == baseline_subpackages, (
            f"Subpackage mismatch:\n"
            f"  New: {sorted(current_subpackages - baseline_subpackages)}\n"
            f"  Removed: {sorted(baseline_subpackages - current_subpackages)}"
        )
