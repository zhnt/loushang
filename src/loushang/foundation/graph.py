"""Deterministic traversal of directed graphs."""

from __future__ import annotations

from collections.abc import Hashable, Iterator, Mapping, Sequence
from typing import TypeVar

_Node = TypeVar("_Node", bound=Hashable)


def strongly_connected_components(
    nodes: Sequence[_Node], adjacency: Mapping[_Node, Sequence[_Node]]
) -> tuple[tuple[_Node, ...], ...]:
    """Partition a closed graph without recursion, respecting neighbor order."""
    reverse: dict[_Node, list[_Node]] = {node: [] for node in nodes}
    for source, targets in adjacency.items():
        for target in targets:
            reverse[target].append(source)

    visited: set[_Node] = set()
    finish_order: list[_Node] = []
    stack: list[tuple[_Node, Iterator[_Node]]] = []
    for start in nodes:
        if start in visited:
            continue
        visited.add(start)
        stack.append((start, iter(adjacency[start])))
        while stack:
            node, neighbors = stack[-1]
            for neighbor in neighbors:
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append((neighbor, iter(adjacency[neighbor])))
                    break
            else:
                finish_order.append(node)
                stack.pop()

    components: list[tuple[_Node, ...]] = []
    visited.clear()
    for start in reversed(finish_order):
        if start in visited:
            continue
        component = [start]
        visited.add(start)
        stack.append((start, iter(reverse[start])))
        while stack:
            _, neighbors = stack[-1]
            for neighbor in neighbors:
                if neighbor not in visited:
                    visited.add(neighbor)
                    component.append(neighbor)
                    stack.append((neighbor, iter(reverse[neighbor])))
                    break
            else:
                stack.pop()
        components.append(tuple(component))
    return tuple(components)
